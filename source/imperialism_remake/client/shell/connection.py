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
Manage network connections between the client and server.
"""

import logging

from imperialism_remake.client.shell import options
from imperialism_remake.domain.orders import TurnPlanned
from imperialism_remake.protocol import identifiers, messages
from imperialism_remake.protocol.network_client import NetworkClient

logger: logging.Logger = logging.getLogger(__name__)


class ClientNetworkConnection:
    """
    Represent client network connection.
    """
    def __init__(self, network_client) -> None:
        """
        Initialize the instance.

        Args:
            network_client: Value used for network client.
        """
        self._network_client = network_client

    def connect_to_system(self, callback) -> None:
        """
        Connect to system.

        Args:
            callback: Value used for callback.
        """
        logger.debug('connect_to_system')
        self._network_client.connect_to_channel(identifiers.C.SYSTEM, callback)

    def request_monitor_update_from_system(self) -> None:
        """
        Sends a request for an update of the system monitor.
        """
        logger.debug('request_monitor_update_from_system')
        self._network_client.send(identifiers.C.SYSTEM, identifiers.M.SYSTEM_MONITOR_UPDATE)

    def disconnect_from_system(self, callback) -> None:
        """
        Perform the disconnect from system operation.

        Args:
            callback: Value used for callback.
        """
        logger.debug('disconnect_from_system')
        self._network_client.disconnect_from_channel(identifiers.C.SYSTEM, callback)

    def stop(self) -> None:
        """
        Perform the stop operation.
        """
        logger.debug('stop')
        if not self._network_client.is_connected():
            logger.warning('stop: not connected, cannot send shutdown to server')
            return
        self._network_client.send(identifiers.C.SYSTEM, identifiers.M.SYSTEM_SHUTDOWN)
        # the application exits right after this, so make sure the message is actually written
        self._network_client.flush()

    def start(self) -> None:
        """
        Perform the start operation.
        """
        logger.debug('start')
        # retries internally and raises RuntimeError if the server cannot be reached
        self._network_client.connect_to_host(identifiers.NETWORK_PORT)

    def connect_to_lobby(self, callback) -> None:
        """
        Connect to lobby.

        Args:
            callback: Value used for callback.
        """
        logger.debug('connect_to_lobby')
        self._network_client.connect_to_channel(identifiers.C.LOBBY, callback)

    def request_scenario_list_from_lobby(self) -> None:
        """
        Perform the request scenario list from lobby operation.
        """
        logger.debug('request_scenario_list_from_lobby')
        self._network_client.send(identifiers.C.LOBBY, identifiers.M.LOBBY_SCENARIO_CORE_LIST)

    def request_scenario_preview_from_lobby(self, request: messages.ScenarioPreviewRequest) -> None:
        """
        Request the preview of a scenario offered by the lobby or of a saved game.

        Args:
            request: The scenario or saved game.
        """
        logger.debug('request_scenario_preview_from_lobby')
        self._network_client.send(identifiers.C.LOBBY, identifiers.M.LOBBY_SCENARIO_PREVIEW, request)

    def disconnect_from_lobby(self, callback) -> None:
        """
        Perform the disconnect from lobby operation.

        Args:
            callback: Value used for callback.
        """
        logger.debug('disconnect_from_lobby')
        self._network_client.disconnect_from_channel(identifiers.C.LOBBY, callback)

    def connect_to_game(self, callback) -> None:
        """
        Connect to game.

        Args:
            callback: Value used for callback.
        """
        logger.debug('connect_to_game')
        self._network_client.connect_to_channel(identifiers.C.GAME, callback)

    def request_turn_process_for_game(self, turn_planned: TurnPlanned) -> None:
        """
        Send the orders of the player for this turn.

        Args:
            turn_planned: The planned turn.
        """
        logger.debug('request_turn_process_for_game')
        self._network_client.send(identifiers.C.GAME, identifiers.M.GAME_TURN_PROCESS_REQUEST,
                                  messages.TurnPlannedContent.from_runtime(turn_planned))

    def request_game_to_save(self, file_name) -> None:
        """
        Perform the request game to save operation.

        Args:
            file_name: Value used for file name.
        """
        logger.debug('request_game_to_save:%s', file_name)
        self._network_client.send(identifiers.C.SYSTEM, identifiers.M.GAME_SAVE_REQUEST,
                                  messages.GameSaveRequest(file_name=file_name))

    def send_game_to_load(self, scenario: str | None = None, file_name: str | None = None,
                          nation: int | None = None) -> None:
        """
        Request to start a scenario offered by the lobby or to load a saved game.

        Args:
            scenario: Id of a scenario offered by the lobby, or None.
            file_name: File of a saved game, or None.
            nation: Nation of the player, None for the nation stored in the file.
        """
        self.send_game_load_request(messages.GameLoadRequest(scenario=scenario, file_name=file_name, nation=nation))

    def send_game_load_request(self, request: messages.GameLoadRequest) -> None:
        """
        Request to start a scenario offered by the lobby or to load a saved game.

        Args:
            request: The scenario or saved game and the nation of the player.
        """
        logger.debug('send_game_load_request')
        self._network_client.send(identifiers.C.SYSTEM, identifiers.M.GAME_LOAD_REQUEST, request)

    def disconnect_from_game(self, callback) -> None:
        """
        Perform the disconnect from game operation.

        Args:
            callback: Value used for callback.
        """
        logger.debug('disconnect_from_game')
        self._network_client.disconnect_from_channel(identifiers.C.GAME, callback)

    def connect_to_chat(self, callback) -> None:
        """
        Connect to chat.

        Args:
            callback: Value used for callback.
        """
        logger.debug('connect_to_chat')
        self._network_client.connect_to_channel(identifiers.C.CHAT, callback)
        self._network_client.send(identifiers.C.CHAT, identifiers.M.CHAT_SUBSCRIBE)

    def request_chat_log(self) -> None:
        """
        Sends a request for the last chat messages.
        """
        logger.debug('request_chat_log')
        self._network_client.send(identifiers.C.CHAT, identifiers.M.CHAT_LOG)

    def send_message_to_chat(self, chat_message) -> None:
        """
        Perform the send message to chat operation.

        Args:
            chat_message: Value used for chat message.
        """
        logger.debug('send_message_to_chat:%s', chat_message)
        self._network_client.send(identifiers.C.CHAT, identifiers.M.CHAT_MESSAGE, messages.ChatText(text=chat_message))

    def request_client_list_for_chat(self) -> None:
        """
        Sends a request to get an updated connected client list.
        """
        logger.debug('request_client_list_for_chat')
        self._network_client.send(identifiers.C.LOBBY, identifiers.M.LOBBY_CONNECTED_CLIENTS)

    def disconnect_from_chat(self, callback) -> None:
        """
        Perform the disconnect from chat operation.

        Args:
            callback: Value used for callback.
        """
        logger.debug('disconnect_from_chat')
        # without a connection there is no subscription left to end
        if self._network_client.is_connected():
            self._network_client.send(identifiers.C.CHAT, identifiers.M.CHAT_UNSUBSCRIBE)
        self._network_client.disconnect_from_channel(identifiers.C.CHAT, callback)

    def is_connected(self):
        """
        Return whether connected.

        Returns:
            Result produced by this operation.
        """
        return self._network_client.is_connected()

    def get_peer_address(self):
        """
        Return peer address.

        Returns:
            Result produced by this operation.
        """
        return self._network_client.peer_address()

    def send_client_name(self) -> None:
        """
        Send the name of the player. The server ignores a blank name and does not let a client without a name use the
        lobby or start a game, therefore the default name replaces a blank one.
        """
        logger.debug('send_client_name')
        name = options.get_option(options.Option.LOCALCLIENT_NAME)
        if not name.strip():
            name = options.Option.LOCALCLIENT_NAME.default
        self._network_client.send(identifiers.C.GENERAL, identifiers.M.GENERAL_NAME, messages.ClientName(name=name))


network_connection = ClientNetworkConnection(NetworkClient(messages.TO_CLIENT))
