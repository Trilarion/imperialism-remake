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
Tests that the help opens the section of the manual that describes what the user is looking at.
"""

import types
from unittest import mock

import pytest
import server_helpers
from PySide6 import QtGui, QtWidgets

from imperialism_remake.client.app.application import Client
from imperialism_remake.client.editor.editor_screen import EditorScreen
from imperialism_remake.client.game.game_main_screen import GameMainScreen
from imperialism_remake.client.shell.dialogs import GameDialog
from imperialism_remake.config import paths
from imperialism_remake.domain import scenario_files
from imperialism_remake.lib.gui import widgets
from imperialism_remake.server.turn_processing import nation_view


@pytest.fixture
def client(qtbot, monkeypatch) -> types.SimpleNamespace:
    """
    The parts of the client the screens need. Requests for help are recorded in client.help as (path, section).
    """
    # the editor asks about unsaved changes when the window closes at the end of a test
    monkeypatch.setattr(QtWidgets.QMessageBox, 'question', lambda *args: QtWidgets.QMessageBox.StandardButton.Discard)
    main_window = QtWidgets.QWidget()
    qtbot.addWidget(main_window)
    client = types.SimpleNamespace(main_window=main_window, help=[], schedule_notification=lambda text: None,
                                   connection=mock.Mock())

    # the signature of Client.show_help_browser, signals must not fill its arguments
    def show_help_browser(path=None, section=None) -> None:
        client.help.append((path, section))

    client.show_help_browser = show_help_browser
    return client


def _trigger(widget: QtWidgets.QWidget, text: str) -> None:
    """
    Trigger the action of a widget with this text.
    """
    {action.text(): action for action in widget.findChildren(QtGui.QAction)}[text].trigger()


def test_local_url_with_section() -> None:
    """
    A section becomes the fragment of the URL and is not escaped into the path.
    """
    url = widgets.local_url(paths.DOCUMENTATION_TUTORIAL_FILE, 'using-the-editor')
    assert url.isLocalFile()
    assert url.fragment() == 'using-the-editor'
    assert url.toLocalFile().endswith('tutorial.html')
    assert not widgets.local_url(paths.DOCUMENTATION_TUTORIAL_FILE).hasFragment()


def test_show_help_browser_opens_section(monkeypatch) -> None:
    """
    The client opens the page at the section.
    """
    opened = []
    monkeypatch.setattr(QtGui.QDesktopServices, 'openUrl', opened.append)

    Client.show_help_browser(None, path=paths.DOCUMENTATION_TUTORIAL_FILE, section='nations')

    assert opened[0].fragment() == 'nations'
    assert opened[0].toLocalFile().endswith('tutorial.html')


def test_editor_help(client, qtbot) -> None:
    """
    The toolbar help shows the editor section, the help of a dialog the section of the dialog.
    """
    screen = EditorScreen(client)
    qtbot.addWidget(screen)

    _trigger(screen, 'Show help')
    assert client.help == [(paths.DOCUMENTATION_TUTORIAL_FILE, 'using-the-editor')]

    screen._load_scenario(server_helpers.SAVED_GAME)
    screen.nations_dialog()
    dialog = client.main_window.findChild(GameDialog)
    _trigger(dialog, 'Help')
    assert client.help[-1] == (paths.DOCUMENTATION_TUTORIAL_FILE, 'nations')
    dialog.close()


def test_game_help(client, qtbot) -> None:
    """
    The toolbar help shows the section about playing a game.
    """
    scenario = scenario_files.load_scenario(server_helpers.CORE_SCENARIO, paths.SCENARIO_RULESET_FOLDER)
    scenario.set_player_nation(6)
    screen = GameMainScreen(client, nation_view.get_scenario_base_for_nation(scenario, 6), 6)
    qtbot.addWidget(screen)

    _trigger(screen, 'Show help')

    assert client.help == [(paths.DOCUMENTATION_TUTORIAL_FILE, 'playing-a-game')]
