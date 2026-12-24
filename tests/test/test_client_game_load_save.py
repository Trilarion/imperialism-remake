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
Tests that the player is told whether loading and saving worked.
"""

import collections.abc
import os
import types
from unittest import mock

import pytest
import server_helpers
from PySide6 import QtCore, QtWidgets

from imperialism_remake.client.app.application import Client
from imperialism_remake.client.editor.editor_screen import EditorScreen
from imperialism_remake.client.game.game_main_screen import GameMainScreen
from imperialism_remake.client.game.order_buttons_widget import OrderButtonsWidget
from imperialism_remake.client.game.order_screens.game_generic_order_screen import GameGenericOrderScreen
from imperialism_remake.client.game.order_screens.game_left_info_panel_order_screen import GameLeftInfoPanel
from imperialism_remake.client.shell import display
from imperialism_remake.config import paths
from imperialism_remake.domain import enums, scenario_files
from imperialism_remake.lib.common import staggered_grid
from imperialism_remake.lib.gui import widgets
from imperialism_remake.protocol import identifiers, messages
from imperialism_remake.server import starting_workers
from imperialism_remake.server.turn_processing import nation_view


@pytest.fixture
def client(qtbot, monkeypatch) -> collections.abc.Iterator[types.SimpleNamespace]:
    """
    The parts of the client needed for its messages to the player; a real client needs the configuration, the sound
    system and the start screen. Notifications and switched screens are recorded.
    """
    # the editor asks about unsaved changes when the window closes at the end of a test
    monkeypatch.setattr(QtWidgets.QMessageBox, 'question', lambda *args: QtWidgets.QMessageBox.StandardButton.Discard)
    main_window = QtWidgets.QWidget()
    qtbot.addWidget(main_window)
    main_window.show()
    client = types.SimpleNamespace(main_window=main_window, notifications=[], switched=[], game_widget=mock.Mock(),
                                   loading_file_name=None, connection=mock.Mock())
    client.widget_switcher = types.SimpleNamespace(switch=client.switched.append)
    client.schedule_notification = client.notifications.append
    client.show_warning = types.MethodType(Client.show_warning, client)
    client.load_saved_game = types.MethodType(Client.load_saved_game, client)
    yield client
    # an open warning would become the parent of the warnings in later tests
    for box in main_window.findChildren(QtWidgets.QMessageBox):
        box.close()


def _receive(client, action: identifiers.M, content: messages.Content) -> None:
    """
    Deliver a message on the system channel to the client.
    """
    Client._system_messages(client, None, identifiers.C.SYSTEM, action, content)


@pytest.mark.parametrize('action, content, text', [
    (identifiers.M.GAME_LOAD_REFUSED, messages.GameLoadRefused(scenario='a.scenario'),
     'This scenario could not be started.'),
    (identifiers.M.GAME_LOAD_REFUSED, messages.GameLoadRefused(file_name='C:/saves/a.scenario'),
     'This saved game could not be loaded.'),
    (identifiers.M.GAME_SAVE_REFUSED, messages.GameSaveRefused(file_name='C:/saves/a.scenario'),
     'The game could not be saved to a.scenario.\nAn existing file with this name was not changed.'),
])
def test_refusal_shows_warning(qtbot, client, action, content, text) -> None:
    """
    A warning is shown without blocking, the screen is not switched and no success is reported.
    """
    _receive(client, action, content)

    box = client.main_window.findChild(QtWidgets.QMessageBox)
    assert box.isVisible()
    assert box.text() == text
    assert client.switched == []
    assert client.notifications == []
    box.button(QtWidgets.QMessageBox.StandardButton.Ok).click()
    qtbot.waitUntil(lambda: client.main_window.findChild(QtWidgets.QMessageBox) is None)


def test_editor_reports_result_of_saving(client, qtbot, monkeypatch) -> None:
    """
    The editor saves without the server and reports success or failure itself.
    """
    client.show_help_browser = client.switch_to_start_screen = lambda: None
    screen = EditorScreen(client)
    qtbot.addWidget(screen)

    # nothing to save yet
    screen._save_scenario('C:/saves/empty.scenario')
    box = client.main_window.findChild(QtWidgets.QMessageBox)
    assert box.text().startswith('The scenario could not be saved to empty.scenario.')
    box.button(QtWidgets.QMessageBox.StandardButton.Ok).click()
    qtbot.waitUntil(lambda: client.main_window.findChild(QtWidgets.QMessageBox) is None)

    monkeypatch.setattr(screen.editor_scenario, 'save', lambda file_name: None)
    screen.editor_scenario.scenario = scenario_files.load_scenario(server_helpers.SAVED_GAME,
                                                                   paths.SCENARIO_RULESET_FOLDER)
    screen._save_scenario('C:/saves/a.scenario')
    assert client.notifications == ['Saved to a.scenario']
    assert client.main_window.findChild(QtWidgets.QMessageBox) is None

    def fail(file_name) -> None:
        raise PermissionError('denied')

    monkeypatch.setattr(screen.editor_scenario, 'save', fail)
    screen._save_scenario('C:/saves/b.scenario')
    assert client.notifications == ['Saved to a.scenario']
    box = client.main_window.findChild(QtWidgets.QMessageBox)
    assert box.text().startswith('The scenario could not be saved to b.scenario.')


def test_editor_does_not_save_without_capitals(client, qtbot, monkeypatch) -> None:
    """
    If nations have no capital with a town, the user is told what is missing and not asked for a file.
    """
    client.show_help_browser = client.switch_to_start_screen = lambda: None
    screen = EditorScreen(client)
    qtbot.addWidget(screen)
    scenario = scenario_files.load_scenario(server_helpers.SAVED_GAME, paths.SCENARIO_RULESET_FOLDER)
    scenario.set_nation_property(scenario.add_nation(), enums.NationProperty.NAME, 'Atlantis')
    capital = scenario.nation_property(0, enums.NationProperty.CAPITAL_PROVINCE)
    scenario.remove_province_map_tile(capital, scenario.town_location(capital))
    screen.editor_scenario.scenario = scenario
    monkeypatch.setattr(QtWidgets.QFileDialog, 'getSaveFileName', lambda *args: pytest.fail('asked for a file'))

    screen.save_scenario_dialog()

    box = client.main_window.findChild(QtWidgets.QMessageBox)
    lines = box.text().split('\n')
    assert lines[0] == 'The scenario cannot be saved yet.'
    assert 'Atlantis: no capital' in lines
    assert '{}: no town in the capital {}'.format(
        scenario.nation_property(0, enums.NationProperty.NAME),
        scenario.province_property(capital, enums.ProvinceProperty.NAME)) in lines
    assert len(lines) == 4
    assert client.notifications == []


@pytest.mark.parametrize('write_file', [server_helpers.corrupt_data, server_helpers.tiles_outside_map,
                                        server_helpers.no_rules, None])
def test_editor_reports_refused_file(client, qtbot, monkeypatch, tmp_path, write_file) -> None:
    """
    A file that is damaged, inconsistent or missing is reported and the edited scenario is kept.
    """
    client.show_help_browser = client.switch_to_start_screen = lambda: None
    screen = EditorScreen(client)
    qtbot.addWidget(screen)
    file_name = str(tmp_path / 'refused.scenario')
    if write_file is not None:
        write_file(file_name)

    def choose(name: str) -> None:
        monkeypatch.setattr(QtWidgets.QFileDialog, 'getOpenFileName', lambda *args: (name, ''))
        screen.load_scenario_dialog()

    choose(server_helpers.SAVED_GAME)
    edited = screen.editor_scenario.scenario
    assert edited is not None
    assert client.main_window.findChild(QtWidgets.QMessageBox) is None
    loaded = ['Loaded {}'.format(os.path.basename(server_helpers.SAVED_GAME))]
    assert client.notifications == loaded

    choose(file_name)
    box = client.main_window.findChild(QtWidgets.QMessageBox)
    assert box.isVisible()
    assert box.text().startswith('The scenario could not be loaded from refused.scenario.')
    assert screen.editor_scenario.scenario is edited
    assert client.notifications == loaded


@pytest.fixture
def game(client, qtbot, monkeypatch) -> GameMainScreen:
    """
    The screen of a running game. Save requests are recorded in client.requests, leaving in client.left.
    """
    client.requests, client.left = [], []
    client.show_help_browser = lambda: None
    client.switch_to_start_screen = lambda: client.left.append(True)
    client.connection.request_game_to_save = client.requests.append
    monkeypatch.setattr(QtWidgets.QFileDialog, 'getSaveFileName', lambda *args: ('C:/saves/a.scenario', ''))
    scenario = scenario_files.load_scenario(server_helpers.CORE_SCENARIO, paths.SCENARIO_RULESET_FOLDER)
    scenario.set_player_nation(6)
    starting_workers.place_starting_workforces(scenario)
    client.game_widget = GameMainScreen(client, nation_view.get_scenario_base_for_nation(scenario, 6), 6)
    qtbot.addWidget(client.game_widget)
    return client.game_widget


def test_game_save_is_reported_when_confirmed(client, game) -> None:
    """
    Choosing a file only sends the request, success is reported when the server confirms it.
    """
    game.save_scenario_dialog()
    assert client.requests == ['C:/saves/a.scenario']
    assert client.notifications == []

    _receive(client, identifiers.M.GAME_SAVE_RESPONSE, messages.GameSaveResponse(file_name='C:/saves/a.scenario'))
    assert client.notifications == ['Saved to a.scenario']


def test_order_screen_returns_to_the_game(client, game) -> None:
    """
    A button opens the screen for orders, closing it shows the game again.
    """
    shown = []
    client.widget_switcher.show = shown.append

    game.findChild(OrderButtonsWidget)._market_clicked()
    assert isinstance(shown[0], GameGenericOrderScreen)
    assert client.switched == []

    shown[0].findChild(GameLeftInfoPanel).findChild(QtWidgets.QPushButton).click()
    assert client.switched == [game]


def _leave(game, monkeypatch, answer: QtWidgets.QMessageBox.StandardButton) -> None:
    """
    Choose to exit to the main menu and answer the question.
    """
    question = mock.Mock(return_value=answer)
    monkeypatch.setattr(QtWidgets.QMessageBox, 'question', question)
    {action.text(): action for action in game._toolbar.actions()}['Exit to main menu'].trigger()
    question.assert_called_once()


@pytest.mark.parametrize('answer, leaves', [(QtWidgets.QMessageBox.StandardButton.Discard, True),
                                            (QtWidgets.QMessageBox.StandardButton.Cancel, False)])
def test_leave_game_without_saving(client, game, monkeypatch, answer, leaves) -> None:
    """
    The player is asked before leaving and can leave without saving or stay.
    """
    _leave(game, monkeypatch, answer)

    assert bool(client.left) == leaves
    assert client.requests == []


def test_leave_game_after_saving(client, game, monkeypatch) -> None:
    """
    The game is left when the server confirms that it was saved, not before.
    """
    _leave(game, monkeypatch, QtWidgets.QMessageBox.StandardButton.Save)
    assert client.requests == ['C:/saves/a.scenario']
    assert client.left == []

    _receive(client, identifiers.M.GAME_SAVE_RESPONSE, messages.GameSaveResponse(file_name='C:/saves/a.scenario'))
    assert client.left == [True]
    assert client.notifications == ['Saved to a.scenario']


def test_stay_in_game_if_not_saved(client, game, monkeypatch) -> None:
    """
    If the game cannot be saved or no file is chosen, the player stays. Saving later does not leave the game.
    """
    _leave(game, monkeypatch, QtWidgets.QMessageBox.StandardButton.Save)
    _receive(client, identifiers.M.GAME_SAVE_REFUSED, messages.GameSaveRefused(file_name='C:/saves/a.scenario'))
    assert client.main_window.findChild(QtWidgets.QMessageBox).text().startswith('The game could not be saved')

    game.save_scenario_dialog()
    _receive(client, identifiers.M.GAME_SAVE_RESPONSE, messages.GameSaveResponse(file_name='C:/saves/a.scenario'))
    assert client.requests == ['C:/saves/a.scenario'] * 2

    monkeypatch.setattr(QtWidgets.QFileDialog, 'getSaveFileName', lambda *args: ('', ''))
    _leave(game, monkeypatch, QtWidgets.QMessageBox.StandardButton.Save)
    assert len(client.requests) == 2
    assert client.left == []


def _load_response(client, qtbot) -> None:
    """
    The server answers that it has loaded a game. The new game screen is closed at the end of the test.
    """
    scenario = scenario_files.load_scenario(server_helpers.SAVED_GAME, paths.SCENARIO_RULESET_FOLDER)
    nation = scenario[enums.ScenarioProperty.PLAYER_NATION]
    state = messages.ScenarioState.from_scenario_base(nation_view.get_scenario_base_for_nation(scenario, nation))
    _receive(client, identifiers.M.GAME_LOAD_RESPONSE, messages.GameLoadResponse(nation=nation, scenario=state))
    qtbot.addWidget(client.switched[-1])


def test_game_load_is_reported_when_confirmed(client, game, qtbot, monkeypatch) -> None:
    """
    Loading a saved game while playing is confirmed when the server has loaded it, not when the request is sent. A
    refused load or a start from the lobby is not reported as loaded.
    """
    requests = []
    client.connection.send_game_to_load = lambda file_name: requests.append(file_name)
    monkeypatch.setattr(QtWidgets.QFileDialog, 'getOpenFileName', lambda *args: (server_helpers.SAVED_GAME, ''))
    loaded = 'Loaded {}'.format(os.path.basename(server_helpers.SAVED_GAME))

    game.load_scenario_dialog()
    assert requests == [server_helpers.SAVED_GAME]
    assert client.notifications == []
    _load_response(client, qtbot)
    assert client.notifications == [loaded]

    # a later answer, for example to a start from the lobby, does not repeat it
    _load_response(client, qtbot)
    assert client.notifications == [loaded]

    game.load_scenario_dialog()
    _receive(client, identifiers.M.GAME_LOAD_REFUSED, messages.GameLoadRefused(file_name=server_helpers.SAVED_GAME))
    client.main_window.findChild(QtWidgets.QMessageBox).close()
    _load_response(client, qtbot)
    assert client.notifications == [loaded]

    game.load_scenario_dialog()
    Client.single_player_start(client, messages.GameLoadRequest(scenario='a.scenario'))
    _load_response(client, qtbot)
    assert client.notifications == [loaded]


def test_game_starts_at_the_capital(client, game, qtbot) -> None:
    """
    When the screen is shown, the map is centered on the capital of the player and the mini map shows this part. The
    player can then move the map, showing the screen again does not move it back.
    """
    main_map = game.main_map
    switcher = widgets.WidgetSwitcher(client.main_window)
    client.main_window.resize(1200, 800)
    switcher.switch(game)

    column, row = game.game_scenario.scenario.get_capital_position(6)
    x, y = staggered_grid.scene_position(column, row)
    capital = QtCore.QPointF(x + 0.5, y + 0.5) * display.TILE_SIZE

    def is_centered() -> bool:
        offset = main_map.mapToScene(main_map.viewport().rect()).boundingRect().center() - capital
        return offset.manhattanLength() < 5

    qtbot.waitUntil(is_centered)
    assert main_map.width() > 600
    visible = main_map.visible_rect()
    tracker = game._mini_map.tracker.rect()
    assert tracker.x() == pytest.approx(visible.x() * game._mini_map.scene.width())
    assert tracker.width() == pytest.approx(visible.width() * game._mini_map.scene.width())

    main_map.set_center_position(0, 0)
    game.hide()
    game.show()
    qtbot.wait(50)
    assert not is_centered()


def test_mini_map_shows_the_whole_map(client, game, qtbot) -> None:
    """
    The mini map shows the whole map without distortion, and a click on it centers the map there, as far as the edges
    allow.
    """
    switcher = widgets.WidgetSwitcher(client.main_window)
    client.main_window.resize(1200, 800)
    switcher.switch(game)
    mini_map = game._mini_map
    qtbot.waitUntil(lambda: game._centered and mini_map.tracker.isVisible() and game.main_map.width() > 600)
    qtbot.wait(50)

    transform = mini_map.view.transform()
    assert transform.m11() == transform.m22() == pytest.approx(1, abs=0.05)
    viewport = mini_map.view.viewport().rect()
    shown = mini_map.view.mapFromScene(mini_map.scene.sceneRect()).boundingRect()
    assert viewport.contains(shown.adjusted(1, 1, -1, -1))

    middle = mini_map.view.mapFromScene(mini_map.scene.sceneRect().center())
    qtbot.mouseClick(mini_map.view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=middle)
    center = game.main_map.visible_rect().center()
    assert (center.x(), center.y()) == pytest.approx((0.5, 0.5), abs=0.03)

    # the frame stays inside the mini map
    corner = mini_map.view.viewport().rect().bottomRight() - QtCore.QPoint(3, 3)
    qtbot.mouseClick(mini_map.view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=corner)
    assert mini_map.tracker.rect().bottom() == pytest.approx(mini_map.scene.height())
    assert mini_map.tracker.rect().right() == pytest.approx(mini_map.scene.width())


def test_game_shows_the_workers_of_the_server(game) -> None:
    """
    The game screen shows the workers of the player and creates none itself.
    """
    workforces = game.game_scenario.scenario.get_nation_asset(6).get_workforces()

    assert len(workforces) == 6
    assert set(game._workforce_widgets) == set(workforces)
    assert set(game._turn_manager.get_turn_planned().get_workforces()) == set(workforces)
