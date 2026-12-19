# Imperialism remake
# Copyright (c) 2026 The Imperialism Remake team
#
# this program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# this program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>

"""
Tests the size of the mini map and how clicks in it move the visible part of the main map.
"""

import types

import pytest
from PySide6 import QtCore

from imperialism_remake.base import constants
from imperialism_remake.client.common.mini_map import MAXIMAL_HEIGHT, MiniMap
from imperialism_remake.server.models.server_scenario_base import ServerScenarioBase
from imperialism_remake.server.server_scenario import ServerScenario


def _mini_map(qtbot, columns: int, rows: int) -> MiniMap:
    """
    A shown mini map of an empty map.
    """
    server_scenario = ServerScenario(ServerScenarioBase())
    server_scenario.create_empty_map(columns, rows)
    mini_map = MiniMap(types.SimpleNamespace(server_scenario=server_scenario))
    qtbot.addWidget(mini_map)
    mini_map.show()
    qtbot.waitExposed(mini_map)
    mini_map.redraw()
    return mini_map


def _click(qtbot, mini_map: MiniMap, x: float, y: float) -> None:
    """
    Click at a position of the scene.
    """
    position = mini_map.view.mapFromScene(QtCore.QPointF(x, y))
    qtbot.mouseClick(mini_map.view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=position)


def test_map_includes_shifted_half_tiles(qtbot) -> None:
    """
    The map is half a tile wider than it has columns, because every second row is shifted, as in the main map.
    """
    mini_map = _mini_map(qtbot, 100, 60)
    rect = mini_map.scene.sceneRect()

    assert rect.width() / rect.height() == pytest.approx(100.5 / 60)
    assert rect.width() == pytest.approx(constants.PANEL_VIEW_WIDTH)
    assert mini_map.view.height() == int(constants.PANEL_VIEW_WIDTH / 100.5 * 60)


@pytest.mark.parametrize('columns, rows', [(60, 200), (1, 1000), (20, 20)])
def test_height_is_capped(qtbot, columns: int, rows: int) -> None:
    """
    The mini map is at most as high as wide, a tall map gets narrower instead.
    """
    mini_map = _mini_map(qtbot, columns, rows)
    rect = mini_map.scene.sceneRect()

    assert mini_map.view.height() <= MAXIMAL_HEIGHT
    assert rect.width() <= constants.PANEL_VIEW_WIDTH
    assert rect.width() / rect.height() == pytest.approx((columns + 0.5) / rows)


@pytest.mark.parametrize('columns, rows', [(100, 60), (20, 100)])
def test_click_moves_tracker(qtbot, columns: int, rows: int) -> None:
    """
    A click centers the tracker there and sends the normalized position of its upper left corner, also when a tall
    map is centered in the view. A click next to the map keeps the tracker inside.
    """
    mini_map = _mini_map(qtbot, columns, rows)
    mini_map.activate_tracker(QtCore.QRectF(0.1, 0.1, 0.2, 0.2))
    rect = mini_map.scene.sceneRect()
    sent = []
    mini_map.roi_changed.connect(lambda x, y: sent.append((x, y)))
    # clicks are at whole pixels and the view scales the scene slightly
    tolerance = 2.5 / min(rect.width(), rect.height())

    _click(qtbot, mini_map, 0.5 * rect.width(), 0.5 * rect.height())

    assert sent[-1] == pytest.approx((0.4, 0.4), abs=tolerance)
    center = mini_map.tracker.rect().center()
    assert (center.x(), center.y()) == pytest.approx((0.5 * rect.width(), 0.5 * rect.height()), abs=2.5)

    _click(qtbot, mini_map, -10, 0.5 * rect.height())

    assert sent[-1] == pytest.approx((0, 0.4), abs=tolerance)
