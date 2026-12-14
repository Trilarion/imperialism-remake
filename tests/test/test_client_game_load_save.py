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
import types
from unittest import mock

import pytest
import server_helpers
from PySide6 import QtWidgets

from imperialism_remake.base import constants
from imperialism_remake.client.client.client import Client
from imperialism_remake.client.common.generic_screen import GenericScreen
from imperialism_remake.client.editor.editor_screen import EditorScreen
from imperialism_remake.client.game import game_scenario
from imperialism_remake.client.game.game_main_screen import GameMainScreen
from imperialism_remake.server import messages
from imperialism_remake.server.server_scenario import ServerScenario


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
    client = types.SimpleNamespace(main_window=main_window, notifications=[], switched=[], game_widget=mock.Mock())
    client.widget_switcher = types.SimpleNamespace(switch=client.switched.append)
    client.schedule_notification = client.notifications.append
    client.show_warning = types.MethodType(Client.show_warning, client)
    yield client
    # an open warning would become the parent of the warnings in later tests
    for box in main_window.findChildren(QtWidgets.QMessageBox):
        box.close()


def _receive(client, action: constants.M, content: messages.Content) -> None:
    """
    Deliver a message on the system channel to the client.
    """
    Client._system_messages(client, None, constants.C.SYSTEM, action, content)


@pytest.mark.parametrize('action, content, text', [
    (constants.M.GAME_LOAD_REFUSED, messages.GameLoadRefused(scenario='a.scenario'),
     'This scenario could not be started.'),
    (constants.M.GAME_LOAD_REFUSED, messages.GameLoadRefused(file_name='C:/saves/a.scenario'),
     'This saved game could not be loaded.'),
    (constants.M.GAME_SAVE_REFUSED, messages.GameSaveRefused(file_name='C:/saves/a.scenario'),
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


def test_game_save_is_reported_when_confirmed(client, monkeypatch) -> None:
    """
    Choosing a file only sends the request, success is reported when the server confirms it.
    """
    requests = []
    monkeypatch.setattr(game_scenario.network_connection, 'request_game_to_save', requests.append)
    monkeypatch.setattr(QtWidgets.QFileDialog, 'getSaveFileName', lambda *args: ('C:/saves/a.scenario', ''))
    screen = types.SimpleNamespace(_client=client, scenario=game_scenario.GameScenario())
    screen._save_scenario = types.MethodType(GenericScreen._save_scenario, screen)

    GenericScreen.save_scenario_dialog(screen)
    assert requests == ['C:/saves/a.scenario']
    assert client.notifications == []

    _receive(client, constants.M.GAME_SAVE_RESPONSE, messages.GameSaveResponse(file_name='C:/saves/a.scenario'))
    assert client.notifications == ['Saved to a.scenario']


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

    monkeypatch.setattr(screen.scenario, 'save', lambda file_name: None)
    screen.scenario.server_scenario = ServerScenario.from_file(server_helpers.SAVED_GAME)
    screen._save_scenario('C:/saves/a.scenario')
    assert client.notifications == ['Saved to a.scenario']
    assert client.main_window.findChild(QtWidgets.QMessageBox) is None

    def fail(file_name) -> None:
        raise PermissionError('denied')

    monkeypatch.setattr(screen.scenario, 'save', fail)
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
    scenario = ServerScenario.from_file(server_helpers.SAVED_GAME)
    scenario.set_nation_property(scenario.add_nation(), constants.NationProperty.NAME, 'Atlantis')
    capital = scenario.nation_property(0, constants.NationProperty.CAPITAL_PROVINCE)
    scenario.remove_province_map_tile(capital, scenario.town_location(capital))
    screen.scenario.server_scenario = scenario
    monkeypatch.setattr(QtWidgets.QFileDialog, 'getSaveFileName', lambda *args: pytest.fail('asked for a file'))

    screen.save_scenario_dialog()

    box = client.main_window.findChild(QtWidgets.QMessageBox)
    lines = box.text().split('\n')
    assert lines[0] == 'The scenario cannot be saved yet.'
    assert 'Atlantis: no capital' in lines
    assert '{}: no town in the capital {}'.format(
        scenario.nation_property(0, constants.NationProperty.NAME),
        scenario.province_property(capital, constants.ProvinceProperty.NAME)) in lines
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
    edited = screen.scenario.server_scenario
    assert edited is not None
    assert client.main_window.findChild(QtWidgets.QMessageBox) is None

    choose(file_name)
    box = client.main_window.findChild(QtWidgets.QMessageBox)
    assert box.isVisible()
    assert box.text().startswith('The scenario could not be loaded from refused.scenario.')
    assert screen.scenario.server_scenario is edited


@pytest.fixture
def game(client, qtbot, monkeypatch) -> GameMainScreen:
    """
    The screen of a running game. Save requests are recorded in client.requests, leaving in client.left.
    """
    client.requests, client.left = [], []
    client.show_help_browser = lambda: None
    client.switch_to_start_screen = lambda: client.left.append(True)
    monkeypatch.setattr(game_scenario.network_connection, 'request_game_to_save', client.requests.append)
    monkeypatch.setattr(QtWidgets.QFileDialog, 'getSaveFileName', lambda *args: ('C:/saves/a.scenario', ''))
    scenario_base = ServerScenario.from_file(server_helpers.SAVED_GAME).get_scenario_base()
    client.game_widget = GameMainScreen(client, scenario_base, 6)
    qtbot.addWidget(client.game_widget)
    return client.game_widget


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

    _receive(client, constants.M.GAME_SAVE_RESPONSE, messages.GameSaveResponse(file_name='C:/saves/a.scenario'))
    assert client.left == [True]
    assert client.notifications == ['Saved to a.scenario']


def test_stay_in_game_if_not_saved(client, game, monkeypatch) -> None:
    """
    If the game cannot be saved or no file is chosen, the player stays. Saving later does not leave the game.
    """
    _leave(game, monkeypatch, QtWidgets.QMessageBox.StandardButton.Save)
    _receive(client, constants.M.GAME_SAVE_REFUSED, messages.GameSaveRefused(file_name='C:/saves/a.scenario'))
    assert client.main_window.findChild(QtWidgets.QMessageBox).text().startswith('The game could not be saved')

    game.save_scenario_dialog()
    _receive(client, constants.M.GAME_SAVE_RESPONSE, messages.GameSaveResponse(file_name='C:/saves/a.scenario'))
    assert client.requests == ['C:/saves/a.scenario'] * 2

    monkeypatch.setattr(QtWidgets.QFileDialog, 'getSaveFileName', lambda *args: ('', ''))
    _leave(game, monkeypatch, QtWidgets.QMessageBox.StandardButton.Save)
    assert len(client.requests) == 2
    assert client.left == []
