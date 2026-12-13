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

import types

import pytest
from PySide6 import QtWidgets

from imperialism_remake.base import constants
from imperialism_remake.client.client.client import Client
from imperialism_remake.client.common.generic_screen import GenericScreen
from imperialism_remake.client.editor.editor_screen import EditorScreen
from imperialism_remake.client.game import game_scenario
from imperialism_remake.server import messages


@pytest.fixture
def client(qtbot) -> types.SimpleNamespace:
    """
    The parts of the client needed for its messages to the player; a real client needs the configuration, the sound
    system and the start screen. Notifications and switched screens are recorded.
    """
    main_window = QtWidgets.QWidget()
    qtbot.addWidget(main_window)
    main_window.show()
    client = types.SimpleNamespace(main_window=main_window, notifications=[], switched=[])
    client.widget_switcher = types.SimpleNamespace(switch=client.switched.append)
    client.schedule_notification = client.notifications.append
    client.show_warning = types.MethodType(Client.show_warning, client)
    return client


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
    screen._save_scenario('C:/saves/a.scenario')
    assert client.notifications == ['Saved to a.scenario']

    def fail(file_name) -> None:
        raise PermissionError('denied')

    monkeypatch.setattr(screen.scenario, 'save', fail)
    screen._save_scenario('C:/saves/b.scenario')
    assert client.notifications == ['Saved to a.scenario']
    box = client.main_window.findChild(QtWidgets.QMessageBox)
    assert box.text().startswith('The scenario could not be saved to b.scenario.')
