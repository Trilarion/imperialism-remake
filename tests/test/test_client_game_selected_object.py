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
Tests the orders for a selected worker and how workers with an order are shown.
"""

import gc
import types
import uuid

import pytest
from PySide6 import QtCore, QtGui, QtWidgets

from imperialism_remake.client.game.game_selected_object import GameSelectedObject
from imperialism_remake.client.game.game_info_panel import GameInfoPanel
from imperialism_remake.client.map.pixmaps.workforce_to_pixmap_mapper import WorkforceToTextureMapper
from imperialism_remake.client.map.workforce_animated_widget import WorkforceAnimatedWidget
from imperialism_remake.config import paths
from imperialism_remake.domain import enums
from imperialism_remake.domain.enums import TerrainResourceType, TerrainType, WorkforceAction, WorkforceType
from imperialism_remake.domain.orders import TurnPlanned
from imperialism_remake.domain.rules import ScenarioRules
from imperialism_remake.domain.scenario import ServerScenario
from imperialism_remake.domain.scenario_data import ServerScenarioBase
from imperialism_remake.domain.workers.workforce_factory import WorkforceFactory
from imperialism_remake.domain.workforce import Workforce
from imperialism_remake.lib.gui.blinking_animated_widget import BlinkingAnimatedWidget

NATION = 1


@pytest.fixture
def game(qtbot) -> types.SimpleNamespace:
    """
    A selection with two standing workers of one nation on a 3 x 1 map of plains.
    """
    scenario_base = ServerScenarioBase()
    scenario_base.rules = ScenarioRules.from_file(paths.SCENARIO_RULESET_STANDARD_FILE)
    scenario_base.nations[NATION] = {enums.NationProperty.PROVINCES: []}
    server_scenario = ServerScenario(scenario_base)
    server_scenario.create_empty_map(3, 1)
    for column in range(3):
        server_scenario.set_terrain_at(column, 0, TerrainType.PLAIN.value)

    texture_mapper = WorkforceToTextureMapper(server_scenario)
    scenario = types.SimpleNamespace(server_scenario=server_scenario,
                                     get_workforce_to_texture_mapper=lambda: texture_mapper)
    main_map = types.SimpleNamespace(scenario=scenario, scene=QtWidgets.QGraphicsScene())
    info_panel = GameInfoPanel(scenario)
    qtbot.addWidget(info_panel)
    selection = GameSelectedObject(info_panel)

    turn_planned = TurnPlanned(NATION)
    widgets = {}
    for column, workforce_type in enumerate((WorkforceType.FARMER, WorkforceType.MINER)):
        workforce = WorkforceFactory.create_new_workforce(
            server_scenario, turn_planned, Workforce(uuid.uuid4(), 0, column, NATION, workforce_type))
        widget = WorkforceAnimatedWidget(main_map, workforce)
        widget.hovered.connect(info_panel.update_workforce_info)
        widget.plan_action(0, column, WorkforceAction.STAND)
        widget.event_widget_selected.connect(selection.select_widget_object)
        widgets[workforce.get_id()] = widget
    selection.set_workforce_widgets_getter(lambda: widgets)

    return types.SimpleNamespace(main_map=main_map, buttons=info_panel.get_unit_buttons_widget(),
                                 info_panel=info_panel,
                                 selection=selection, workers=list(widgets.values()))


def test_workers_can_be_collected_with_their_scene(game) -> None:
    """
    Workers must not hold the scene that owns them. The process crashes here if they do.
    """
    workforces = [worker.get_workforce() for worker in game.workers]
    for _ in range(20):
        scene = QtWidgets.QGraphicsScene()
        main_map = types.SimpleNamespace(scenario=game.main_map.scenario, scene=scene)
        workers = [WorkforceAnimatedWidget(main_map, workforce) for workforce in workforces]
        assert len(scene.items()) == len(workers)
        del main_map, workers
        gc.collect()
        del scene
        gc.collect()


def test_name_of_hovered_worker_is_shown(game) -> None:
    """
    The panel names the worker under the mouse until the mouse leaves it.
    """
    farmer = game.workers[0]

    QtWidgets.QApplication.sendEvent(farmer, QtGui.QEnterEvent(QtCore.QPointF(), QtCore.QPointF(), QtCore.QPointF()))
    assert game.info_panel.workforce_label.text() == '<br>Worker: Farmer'
    QtWidgets.QApplication.sendEvent(farmer, QtCore.QEvent(QtCore.QEvent.Type.Leave))
    assert game.info_panel.workforce_label.text() == ''


def test_still_pixmap_can_be_drawn_gray_and_faded(qapp) -> None:
    """
    Gray keeps the transparency of a pixmap, faded makes it semi-transparent, and both can be undone.
    """
    image = QtGui.QImage(2, 1, QtGui.QImage.Format.Format_ARGB32)
    image.setPixelColor(0, 0, QtGui.QColor(255, 0, 0, 255))
    image.setPixelColor(1, 0, QtGui.QColor(0, 0, 0, 0))
    widget = BlinkingAnimatedWidget(QtGui.QPixmap.fromImage(image))

    def pixel(x: int) -> QtGui.QColor:
        return widget.pixmap().toImage().pixelColor(x, 0)

    widget.start_gray()
    assert widget.is_gray()
    assert pixel(0).red() == pixel(0).green() == pixel(0).blue()
    assert pixel(0).red() > 0
    assert pixel(0).alpha() == 255
    assert pixel(1).alpha() == 0

    widget.set_faded(True)
    assert widget.is_faded()
    assert 0 < pixel(0).alpha() < 255

    widget.start_blinking()
    widget.stop_blinking()
    assert not widget.is_gray()
    assert not widget.is_faded()
    assert pixel(0) == QtGui.QColor(255, 0, 0, 255)


def test_disbanded_worker_is_faded_until_selected_again(game) -> None:
    """
    Disband fades the worker and selects the next one; selecting the worker again cancels the disband.
    """
    worker, other = game.workers
    worker.event_widget_selected.emit(worker)

    game.buttons.event_unit_disband_clicked.emit()

    assert worker.get_workforce().get_action() == WorkforceAction.DISBAND
    assert worker.is_faded()
    assert game.selection._selected_widget_object is other

    worker.event_widget_selected.emit(worker)

    assert worker.get_workforce().get_action() == WorkforceAction.STAND
    assert not worker.is_faded()


def test_sleeping_worker_is_gray_until_selected_again(game) -> None:
    """
    Sleep turns the worker gray and selects the next one; selecting the worker again wakes it.
    """
    worker, other = game.workers
    worker.event_widget_selected.emit(worker)

    game.buttons.event_unit_sleep_clicked.emit()

    assert worker.get_workforce().get_action() == WorkforceAction.SLEEP
    assert worker.is_gray()
    assert game.selection._selected_widget_object is other

    worker.event_widget_selected.emit(worker)

    assert worker.get_workforce().get_action() == WorkforceAction.STAND
    assert not worker.is_gray()


def test_next_worker_skips_disbanded_workers(game) -> None:
    """
    Next only selects workers without an order, so a disbanded worker is not selected again.
    """
    worker, other = game.workers
    worker.event_widget_selected.emit(worker)
    game.buttons.event_unit_disband_clicked.emit()

    game.buttons.event_unit_next_clicked.emit()

    assert game.selection._selected_widget_object is other
    assert worker.get_workforce().get_action() == WorkforceAction.DISBAND


def test_worker_sleeping_from_an_earlier_turn_is_gray(game) -> None:
    """
    A worker that still sleeps when the widgets are created at the start of a turn is shown gray.
    """
    worker = game.workers[0]

    worker.plan_action(0, 0, WorkforceAction.SLEEP)

    assert worker.is_gray()
    assert not worker.is_faded()


def test_cursor_shows_what_the_selected_worker_can_do(game) -> None:
    """
    The cursor for a tile depends on whether the selected worker can work there, only move there or do neither.
    """
    worker = game.workers[0]
    server_scenario = game.main_map.scenario.server_scenario
    province = server_scenario.add_province()
    server_scenario.set_province_property(province, enums.ProvinceProperty.TILES, [[0, 0], [1, 0], [2, 0]])
    server_scenario.transfer_province_to_nation(province, NATION)
    worker.event_widget_selected.emit(worker)
    cursors = worker._workforce_to_action_icon_mapper
    farmer = WorkforceType.FARMER.value

    # the other worker is on this tile
    assert game.selection.get_workforce_to_action_cursor(0, 1) is cursors.get_cursor_not_allowed_of_type(farmer)

    assert game.selection.get_workforce_to_action_cursor(0, 2) is cursors.get_cursor_of_type(
        farmer, WorkforceAction.MOVE)

    server_scenario.set_terrain_resource_at(2, 0, TerrainResourceType.ORCHARD.value)
    assert game.selection.get_workforce_to_action_cursor(0, 2) is cursors.get_cursor_of_type(
        farmer, WorkforceAction.DUTY_ACTION)
