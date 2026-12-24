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
Game lobby. Place for starting/loading games.
"""

import logging

from PySide6 import QtCore, QtGui, QtWidgets

from imperialism_remake.client.lobby.server_lobby import ServerLobby
from imperialism_remake.client.lobby.single_player_scenario_preview import SinglePlayerScenarioPreview
from imperialism_remake.client.lobby.single_player_scenario_title_selection import SinglePlayerScenarioTitleSelection
from imperialism_remake.client.shell import icons
from imperialism_remake.client.shell.connection import ClientNetworkConnection
from imperialism_remake.config import paths
from imperialism_remake.lib.gui import widgets
from imperialism_remake.protocol import identifiers, messages

logger: logging.Logger = logging.getLogger(__name__)


class GameLobbyWidget(QtWidgets.QWidget):
    """
    Content widget for the game lobby.

    Requests the scenario list and scenario previews from the server and shows the single player pages once the
    replies arrive.

    Signals of the pages are connected to methods, not to lambdas or partials holding the lobby: PySide crashes if such
    a connection holds the last reference to the lobby when the page is deleted (see
    docs/design/pyside6_bugs.md).
    """

    #: signal, emitted with a messages.GameLoadRequest when a single player game shall start
    single_player_start = QtCore.Signal(object)

    def __init__(self, connection: ClientNetworkConnection, *args, **kwargs) -> None:
        """
        Create toolbar.

        Args:
            connection: The connection to the server.
            *args: Value used for args.
            **kwargs: Value used for kwargs.
        """
        super().__init__(*args, **kwargs)

        self._connection = connection

        self.layout = QtWidgets.QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)

        # create tool bar
        toolbar = QtWidgets.QToolBar()
        action_group = QtGui.QActionGroup(toolbar)

        # actions single player new/load
        a = widgets.create_action(icons.load_ui_icon('icon.lobby.single.new.svg'),
                                  'Start new single player scenario', action_group,
                                  toggle_connection=self.toggled_single_player_scenario_selection, checkable=True)
        toolbar.addAction(a)
        a = widgets.create_action(icons.load_ui_icon('icon.lobby.single.load.svg'),
                                  'Continue saved single player scenario', action_group,
                                  toggle_connection=self.toggled_single_player_load_scenario, checkable=True)
        toolbar.addAction(a)

        toolbar.addSeparator()

        # actions multi player
        a = widgets.create_action(icons.load_ui_icon('icon.lobby.network.svg'),
                                  'Show server lobby', action_group,
                                  toggle_connection=self.toggled_server_lobby, checkable=True)
        toolbar.addAction(a)
        a = widgets.create_action(icons.load_ui_icon('icon.lobby.multiplayer-game.svg'),
                                  'Start or continue multiplayer scenario', action_group,
                                  toggle_connection=self.toggled_multiplayer_scenario_selection, checkable=True)
        toolbar.addAction(a)

        self.layout.addWidget(toolbar, alignment=QtCore.Qt.AlignmentFlag.AlignTop)

        self.content = None

        # the replies the current page waits for (empty if it does not wait) and the request if it is a preview
        self._awaited_actions = ()
        self._preview_request = None

        self._connection.connect_to_lobby(self._receive_lobby_messages)

    def change_content_widget(self, widget, alignment=None) -> None:
        """
        Another screen shall be displayed. Exchange the content widget with a new one. A reply the
        previous screen still waited for is not shown anymore.

        Args:
            widget: Value used for widget.
            alignment: Value used for alignment.
        """
        self._awaited_actions = ()
        self._preview_request = None

        if self.content:
            self._stop_content()
            self.layout.removeWidget(self.content)
            self.content.deleteLater()

        self.content = widget

        if self.content:
            if alignment:
                self.layout.addWidget(widget, stretch=1, alignment=alignment)
            else:
                self.layout.addWidget(widget, stretch=1)

    def toggled_single_player_scenario_selection(self, checked) -> None:
        """
        Toolbar action switch to single player scenario selection.

        Args:
            checked: Value used for checked.
        """

        if checked:
            self._request_scenario_list()

    def toggled_single_player_load_scenario(self, checked) -> None:
        """
        Toolbar action switch to single player load a scenario.

        Args:
            checked: Value used for checked.
        """

        if checked:
            self._choose_saved_game()

    def toggled_server_lobby(self, checked) -> None:
        """
        Toolbar action switch to server lobby.

        Args:
            checked: Value used for checked.
        """
        if checked:
            # create new widget
            widget = ServerLobby(self._connection)

            # change content widget
            self.change_content_widget(widget)

    def toggled_multiplayer_scenario_selection(self, checked) -> None:
        """
        Toolbar action switch to multiplayer scenario selection.

        Args:
            checked: Value used for checked.
        """
        if checked:
            pass

    def single_player_scenario_selection_preview(self, request: messages.ScenarioPreviewRequest) -> None:
        """
        A scenario title or a saved game was selected, request its preview.

        Args:
            request: The scenario or saved game.
        """
        self._show_loading()
        self._awaited_actions = (identifiers.M.LOBBY_SCENARIO_PREVIEW, identifiers.M.LOBBY_SCENARIO_PREVIEW_REFUSED)
        self._preview_request = request
        self._connection.request_scenario_preview_from_lobby(request)

    def cleanup(self, parent_widget) -> bool:
        """
        The lobby dialog closes: the lobby and its current content stop their network communication.

        Args:
            parent_widget: The closing dialog.

        Returns:
            True, the dialog may close.
        """
        if self.content:
            self._stop_content()
        self._connection.disconnect_from_lobby(self._receive_lobby_messages)
        return True

    def _receive_lobby_messages(self, client, channel: identifiers.C, action: identifiers.M, content) -> None:
        """
        Show the page the lobby waits for. Other messages on the lobby channel are ignored, they are meant for
        the server lobby or belong to a page that was left already.

        Args:
            client: The network client that received the message.
            channel: The lobby channel.
            action: Action of the message.
            content: Content model of the action.
        """
        if action not in self._awaited_actions:
            return
        if action == identifiers.M.LOBBY_SCENARIO_CORE_LIST:
            self._show_title_selection(content)
            return

        # a preview or its refusal, only for the scenario or saved game that was requested last
        request = self._preview_request
        if (content.scenario, content.file_name) != (request.scenario, request.file_name):
            return
        if action == identifiers.M.LOBBY_SCENARIO_PREVIEW:
            self._show_preview(content)
        else:
            self._show_preview_refused(request)

    def _request_scenario_list(self) -> None:
        """
        Request the scenarios the server offers.
        """
        self._show_loading()
        self._awaited_actions = (identifiers.M.LOBBY_SCENARIO_CORE_LIST,)
        self._connection.request_scenario_list_from_lobby()

    def _choose_saved_game(self) -> None:
        """
        Let the user choose a saved game and request its preview. The current page stays if the user cancels.
        """
        # noinspection PyCallByClass
        file_name = QtWidgets.QFileDialog.getOpenFileName(
            self, 'Continue Single Player Scenario', paths.SCENARIO_FOLDER, 'Scenario Files (*.scenario)')[0]
        if file_name:
            self.single_player_scenario_selection_preview(messages.ScenarioPreviewRequest(file_name=file_name))

    def _scenario_selected(self, scenario: str) -> None:
        """
        A title was selected in the scenario list, request the preview of the scenario.

        Args:
            scenario: Id of the scenario.
        """
        self.single_player_scenario_selection_preview(messages.ScenarioPreviewRequest(scenario=scenario))

    def _show_loading(self) -> None:
        """
        Show a placeholder until the server replies.
        """
        self.change_content_widget(QtWidgets.QLabel('Loading…'), QtCore.Qt.AlignmentFlag.AlignCenter)

    def _show_title_selection(self, scenario_list: messages.ScenarioList) -> None:
        """
        Show the titles of the available scenarios.

        Args:
            scenario_list: The available scenarios.
        """
        widget = SinglePlayerScenarioTitleSelection(scenario_list)
        widget.title_selected.connect(self._scenario_selected)
        self.change_content_widget(widget, QtCore.Qt.AlignmentFlag.AlignVCenter)

    def _show_preview(self, preview: messages.ScenarioPreview) -> None:
        """
        Show the preview of a scenario or saved game.

        Args:
            preview: The preview.
        """
        widget = SinglePlayerScenarioPreview(preview)
        widget.nation_selected.connect(self._start_single_player)
        self.change_content_widget(widget)

    def _show_preview_refused(self, request: messages.ScenarioPreviewRequest) -> None:
        """
        Tell that there is no preview and offer to choose something else. The toolbar cannot be used for that, its
        action is still checked and does not react to another click.

        Args:
            request: The scenario or saved game.
        """
        if request.file_name is not None:
            text = 'This saved game could not be opened.'
            button = QtWidgets.QPushButton('Choose another file')
            button.clicked.connect(self._choose_saved_game)
        else:
            text = 'This scenario is not available.'
            button = QtWidgets.QPushButton('Back to scenario list')
            button.clicked.connect(self._request_scenario_list)

        widget = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(widget)
        layout.addWidget(QtWidgets.QLabel(text), alignment=QtCore.Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(button, alignment=QtCore.Qt.AlignmentFlag.AlignHCenter)
        self.change_content_widget(widget, QtCore.Qt.AlignmentFlag.AlignCenter)

    def _stop_content(self) -> None:
        """
        Let the content widget stop its network communication, if it has any.
        """
        stop = getattr(self.content, 'stop', None)
        if stop is not None:
            stop()

    def _start_single_player(self, nation: int) -> None:
        """
        A nation was selected in the preview, start the previewed scenario or saved game with it.

        Args:
            nation: The selected nation.
        """
        preview = self.content.preview
        self.single_player_start.emit(
            messages.GameLoadRequest(scenario=preview.scenario, file_name=preview.file_name, nation=nation))
