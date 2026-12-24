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
from PySide6 import QtCore, QtGui, QtWidgets

from imperialism_remake.client.map.mini_map import MAXIMAL_HEIGHT, MiniMap
from imperialism_remake.client.shell import display
from imperialism_remake.config import paths
from imperialism_remake.domain import enums, scenario_files
from imperialism_remake.domain.scenario import Scenario
from imperialism_remake.domain.scenario_data import ScenarioData


def _mini_map(qtbot, columns: int, rows: int) -> MiniMap:
    """
    A shown mini map of an empty map.
    """
    server_scenario = Scenario(ScenarioData())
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
    assert rect.width() == pytest.approx(display.PANEL_VIEW_WIDTH)
    assert mini_map.view.height() == int(display.PANEL_VIEW_WIDTH / 100.5 * 60)


@pytest.mark.parametrize('columns, rows', [(60, 200), (1, 1000), (20, 20)])
def test_height_is_capped(qtbot, columns: int, rows: int) -> None:
    """
    The mini map is at most as high as wide, a tall map gets narrower instead.
    """
    mini_map = _mini_map(qtbot, columns, rows)
    rect = mini_map.scene.sceneRect()

    assert mini_map.view.height() <= MAXIMAL_HEIGHT
    assert rect.width() <= display.PANEL_VIEW_WIDTH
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


@pytest.mark.parametrize('geographical', [False, True])
def test_outlines_only_run_along_borders(qtbot, geographical: bool) -> None:
    """
    Every horizontal outline edge of a nation (political view) or terrain (geographical view) has it on one side only.

    Merging tile rectangles in scaled coordinates left rounding slits inside the shapes, which the pen drew as lines.
    """
    server_scenario = scenario_files.load_scenario(paths.extend(paths.CORE_SCENARIO_FOLDER, 'Europe1814.scenario'),
                                                   paths.SCENARIO_RULESET_FOLDER)
    mini_map = MiniMap(types.SimpleNamespace(server_scenario=server_scenario))
    qtbot.addWidget(mini_map)
    mini_map.show()
    qtbot.waitExposed(mini_map)
    if geographical:
        mini_map.switch_to_geographical_view(True)
    else:
        mini_map.redraw()
    tile_size = mini_map.scene.sceneRect().height() / server_scenario[enums.ScenarioProperty.MAP_ROWS]
    to_tiles = QtGui.QTransform.fromScale(1 / tile_size, 1 / tile_size)

    outlines = [item for item in mini_map.scene_items
                if isinstance(item, QtWidgets.QGraphicsPathItem) and item.zValue() == 1]
    shapes = len(server_scenario.rules.terrain_settings) - 1 if geographical else len(list(server_scenario.nations()))
    assert len(outlines) == shapes
    for item in outlines:
        outline = to_tiles.map(item.path())
        filled = QtGui.QPainterPath(outline)
        filled.setFillRule(QtCore.Qt.FillRule.WindingFill)
        for polygon in outline.toSubpathPolygons():
            points = list(polygon)
            for start, end in zip(points, points[1:]):
                if abs(start.y() - end.y()) < 1e-6 and abs(start.x() - end.x()) > 1e-6:
                    middle = (start.x() + end.x()) / 2
                    above = filled.contains(QtCore.QPointF(middle, start.y() - 0.25))
                    below = filled.contains(QtCore.QPointF(middle, start.y() + 0.25))
                    assert above != below, f'outline edge inside a shape at row {start.y():.3f}'
