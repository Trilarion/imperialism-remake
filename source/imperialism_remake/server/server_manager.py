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
Provide server manager functionality.
"""

import logging
import os
import time
import uuid
import zipfile
import zlib
from datetime import datetime
from functools import partial

from PySide6 import QtCore, QtNetwork

from imperialism_remake.base import constants
from imperialism_remake.lib import network as lib_network
from imperialism_remake.server import messages, server_lobby
from imperialism_remake.server.server_network_client import ServerNetworkClient
from imperialism_remake.server.server_scenario import ServerScenario
from imperialism_remake.server.turn_processing.server_turn_processor import ServerTurnProcessor

logger: logging.Logger = logging.getLogger(__name__)

#: errors of an unknown scenario id, a file that cannot be read or written or is not a valid scenario archive
SCENARIO_ERRORS = (ValueError, KeyError, IndexError, OSError, zipfile.BadZipFile, zlib.error)


class ServerManager(QtCore.QObject):
    """
    Manages the server, the clients on the server and the general services on the server. In particular creates new
    clients (NetworkClient) on the server (named server clients).
    """

    #: signal
    shutdown = QtCore.Signal()

    def __init__(self) -> None:
        """
        We start with a server (ExtendedTcpServer) and an empty list of server clients (NetworkClient).
        """
        super().__init__()
        logger.info("ServerManager started")
        self.server = lib_network.ExtendedTcpServer()
        self.server.new_client.connect(self._new_client)
        self.server_clients = []
        self.chat_log = []

        self._server_turn_processor = ServerTurnProcessor()
        self._server_turn_processor.set_turn_processing_finished_event_handler(
            self._turn_processing_finished_event_handler)

    def _turn_processing_finished_event_handler(self, client, turn_result) -> None:
        """
        Perform the turn processing finished event handler operation.

        Args:
            client: Value used for client.
            turn_result: Value used for turn result.
        """
        logger.debug('_turn_processing_finished_event_handler client_id:%s turn_result:%s', client.client_id,
                     turn_result)
        content = messages.TurnResultContent(
            scenario=messages.ScenarioState.from_scenario_base(turn_result.get_server_scenario_base()))
        client.send(constants.C.GAME, constants.M.GAME_TURN_PROCESS_RESPONSE, content)

    def start(self) -> None:
        """
        Start the extended TCP server with a local scope.
        """
        logger.info('server starts (pid=%d)', os.getpid())
        self.server.start(constants.NETWORK_PORT)

    def _new_client(self, socket: QtNetwork.QTcpSocket) -> None:
        """
        A new connection (QTCPPSocket) to the server occurred. Give it an id and add some general receivers to the new
        server client (wrap the socket into a NetworkClient). Add the new server client to the internal client list.
        Not intended for outside use.

        Args:
            socket: The socket for the new connection
        """
        # wrap into a NetworkClient
        client = ServerNetworkClient(socket)

        # give it a new id
        while True:
            new_id = uuid.uuid4()
            if not any([new_id == client.client_id for client in self.server_clients]):
                # not any == none
                break
        # noinspection PyUnboundLocalVariable
        client.client_id = new_id
        logger.info('new client with id {}'.format(new_id))

        # add some general channels and receivers
        # TODO the receivers should be in another module eventually
        client.connect_to_channel(constants.C.LOBBY, self._lobby_messages)
        client.connect_to_channel(constants.C.GENERAL, self._general_messages)

        # only a client on the same computer (the hosting player) may shut down the server or save and load games,
        # system messages of other clients are dropped
        client.is_local = socket.peerAddress().isLoopback()
        if client.is_local:
            client.connect_to_channel(constants.C.SYSTEM, self._system_messages)
        else:
            logger.info('client %s is not local, no system channel', new_id)

        # chat message system, handled by a single central routine
        client.connect_to_channel(constants.C.CHAT, self._chat_system)

        client.connect_to_channel(constants.C.GAME, self._game_message_received)

        client.disconnected.connect(partial(self._client_disconnected, client))

        # finally add to list of clients
        self.server_clients.append(client)

        logger.info('server server_clients len: %d', len(self.server_clients))

    def _client_disconnected(self, client: ServerNetworkClient) -> None:
        """
        A client disconnected: forget it, also as a player.

        Args:
            client: The client.
        """
        logger.info('client %s disconnected', client.client_id)
        if client in self.server_clients:
            self.server_clients.remove(client)
        self._server_turn_processor.remove_client(client)

    def _game_message_received(self, client: ServerNetworkClient, channel: constants.C, action: constants.M, content) -> None:
        """
        Perform the game message received operation.

        Args:
            client: Value used for client.
            channel: Value used for channel.
            action: Value used for action.
            content: Value used for content.
        """
        logger.debug('_game_message_received action: %s, content:%s', action, content)
        if action == constants.M.GAME_TURN_PROCESS_REQUEST:
            nation = self._server_turn_processor.get_nation(client)
            if nation is None:
                logger.warning('client %s does not play a nation, ignoring its orders', client.client_id)
                return
            if content.nation != nation:
                logger.warning('client %s plays nation %s but sent orders for nation %s, using %s', client.client_id,
                               nation, content.nation, nation)
            self._server_turn_processor.client_turn_ended(client, content.to_runtime(nation))

    def _chat_system(self, client: ServerNetworkClient, channel: constants.C, action: constants.M, content) -> None:
        """
        Args:
            client: Value used for client.
            channel: Value used for channel.
            action: Value used for action.
            content: Value used for content.
        """

        logger.debug('_chat_system action: %s', action)
        if action == constants.M.CHAT_SUBSCRIBE:
            # add this client to list of clients to be notified of new chat messages
            client.subscribed_to_chat = True

        elif action == constants.M.CHAT_UNSUBSCRIBE:
            # remove this client from list of clients to be notified of new chat messages
            client.subscribed_to_chat = False

        elif action == constants.M.CHAT_LOG:
            # send history/log of last chat messages
            pass

        elif action == constants.M.CHAT_MESSAGE:
            # new chat message from this client, log and distribute

            # format message
            now = datetime.now().strftime('%H:%M:%S')
            chat_message = '{}: {} - {}'.format(now, client.name, content.text)

            # append to chat log
            self.chat_log.append(chat_message)

            # distribute chat message
            for receiver in self.server_clients:
                if receiver.subscribed_to_chat:
                    receiver.send(constants.C.CHAT, constants.M.CHAT_MESSAGE, messages.ChatText(text=chat_message))

    def _system_messages(self, client: ServerNetworkClient, channel: constants.C, action: constants.M, content) -> None:
        """
        Handles system messages of a local client to its local server. Not intended for outside use.

        Args:
            client: Value used for client.
            channel: Value used for channel.
            action: Value used for action.
            content: Value used for content.
        """
        logger.debug('_system_messages action: %s', action)

        if action == constants.M.SYSTEM_SHUTDOWN:
            # shuts down

            logger.info('server manager shuts down')
            # TODO disconnect all server clients, clean up, ...
            self.server.stop()
            self.shutdown.emit()

        elif action == constants.M.SYSTEM_MONITOR_UPDATE:

            update = messages.MonitorUpdate(number_connected_clients=len(self.server_clients))
            client.send(constants.C.SYSTEM, constants.M.SYSTEM_MONITOR_UPDATE, update)

        elif action == constants.M.GAME_SAVE_REQUEST:
            self._save_game(client, channel, content.file_name)

        elif action == constants.M.GAME_LOAD_REQUEST:
            self._load_game(client, channel, content)

    def _save_game(self, client: ServerNetworkClient, channel: constants.C, file_name: str) -> None:
        """
        Save the running game and tell the client whether that worked.

        Args:
            client: The requesting client.
            channel: The channel to answer on.
            file_name: The file to save to.
        """
        try:
            scenario = self._server_turn_processor.get_scenario()
            if scenario is None:
                raise ValueError('No game is running.')
            scenario.save(file_name)
        except SCENARIO_ERRORS as error:
            logger.warning('client %s: game not saved to %r, %r', client.client_id, file_name, error)
            client.send(channel, constants.M.GAME_SAVE_REFUSED, messages.GameSaveRefused(file_name=file_name))
            return
        client.send(channel, constants.M.GAME_SAVE_RESPONSE, messages.GameSaveResponse(file_name=file_name))

    def _load_game(self, client: ServerNetworkClient, channel: constants.C, request: messages.GameLoadRequest) -> None:
        """
        Start a scenario or saved game with the client as its player. The running game is only replaced once the new
        one is completely prepared; if that fails, the request is refused and the running game goes on.

        Args:
            client: The requesting client.
            channel: The channel to answer on.
            request: The scenario or saved game and the nation of the player.
        """
        try:
            server_scenario, response = self._prepare_game(request)
        except SCENARIO_ERRORS as error:
            logger.warning('client %s: game not loaded, %r', client.client_id, error)
            client.send(channel, constants.M.GAME_LOAD_REFUSED,
                        messages.GameLoadRefused(scenario=request.scenario, file_name=request.file_name))
            return

        self._server_turn_processor.set_scenario(server_scenario)
        self._server_turn_processor.set_player(client, response.nation)
        client.send(channel, constants.M.GAME_LOAD_RESPONSE, response)

    @staticmethod
    def _prepare_game(request: messages.GameLoadRequest) -> tuple[ServerScenario, messages.GameLoadResponse]:
        """
        Read a scenario or saved game and assemble the answer for its player.

        Args:
            request: The scenario or saved game and the nation of the player.

        Returns:
            The scenario and the answer.

        Raises:
            SCENARIO_ERRORS: If the scenario cannot be read or does not have the nation of the player.
        """
        if request.scenario is not None:
            file_name = server_lobby.core_scenario_file(request.scenario)
        else:
            file_name = request.file_name
        server_scenario = ServerScenario.from_file(file_name)

        nation = request.nation
        if nation is None:
            nation = server_scenario.get_player_nation()
            logger.info('use player nation %s from the file', nation)
        if nation not in server_scenario.nations():
            raise ValueError('The scenario has no nation {!r}.'.format(nation))
        server_scenario.set_player_nation(nation)

        scenario_base = server_scenario.get_scenario_base_for_nation(nation)
        return server_scenario, messages.GameLoadResponse(
            nation=nation, scenario=messages.ScenarioState.from_scenario_base(scenario_base))

    def _lobby_messages(self, client: ServerNetworkClient, channel: constants.C, action: constants.M, content) -> None:
        """
        Args:
            client: Value used for client.
            channel: Value used for channel.
            action: Value used for action.
            content: Value used for content.
        """
        logger.debug('_lobby_messages action: %s', action)

        if action == constants.M.LOBBY_SCENARIO_CORE_LIST:
            # get list of scenarios and send it back
            scenarios = [messages.ScenarioEntry(title=title, scenario=scenario_id)
                         for title, scenario_id in server_lobby.scenario_core_titles()]
            client.send(channel, action, messages.ScenarioList(scenarios=scenarios))

        elif action == constants.M.LOBBY_SCENARIO_PREVIEW:
            # get preview and send it back, saved games only for the client on the hosting computer
            refused = messages.ScenarioPreviewRefused(scenario=content.scenario, file_name=content.file_name)
            if content.file_name is not None and not client.is_local:
                logger.warning('client %s is not local, no preview of file %r', client.client_id, content.file_name)
                client.send(channel, constants.M.LOBBY_SCENARIO_PREVIEW_REFUSED, refused)
                return
            try:
                preview = self.scenario_preview(scenario=content.scenario, file_name=content.file_name)
            except SCENARIO_ERRORS as error:
                logger.warning('client %s: no preview, %r', client.client_id, error)
                client.send(channel, constants.M.LOBBY_SCENARIO_PREVIEW_REFUSED, refused)
                return
            client.send(channel, action, preview)

        elif action == constants.M.LOBBY_CONNECTED_CLIENTS:
            # get list of connected clients and send it back
            connected_clients = [c.name for c in self.server_clients]
            client.send(channel, action, messages.ClientNames(names=connected_clients))

    def _general_messages(self, client: ServerNetworkClient, channel: constants.C, action: constants.M, content) -> None:
        """
        Args:
            client: Value used for client.
            channel: Value used for channel.
            action: Value used for action.
            content: Value used for content.
        """
        logger.debug('_general_messages action: %s', action)
        if action == constants.M.GENERAL_NAME:
            # a client names itself only once per session; later or invalid names are ignored
            # TODO wait for a name before handling the other channels of a client
            name = content.name.strip()
            if client.name:
                logger.warning('client %s already named %r, ignoring new name %r', client.client_id, client.name,
                               name)
            elif not name:
                logger.warning('client %s sent an empty name, ignoring it', client.client_id)
            else:
                client.name = name

    def scenario_preview(self, scenario: str | None = None, file_name: str | None = None) -> messages.ScenarioPreview:
        """
        Assemble the preview of a scenario offered by the lobby or of a saved game. Exactly one of scenario and file
        name is given.

        Args:
            scenario: Id of a scenario offered by the lobby.
            file_name: File of a saved game.

        Returns:
            The preview.

        Raises:
            ValueError: If the lobby does not offer a scenario with this id or the file is not a valid scenario.
            IndexError: If a province has tiles outside the map.
            OSError, KeyError, zipfile.BadZipFile, zlib.error: If the file cannot be read as a scenario archive.
        """
        t0 = time.perf_counter()

        file_path = server_lobby.core_scenario_file(scenario) if scenario is not None else file_name
        server_scenario = ServerScenario.from_file(file_path)
        logger.info('reading of the file took {}s'.format(time.perf_counter() - t0))

        preview = server_lobby.scenario_preview(server_scenario, scenario=scenario, file_name=file_name)
        logger.info('generating preview took {}s'.format(time.perf_counter() - t0))

        return preview
