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
import uuid
from functools import partial

from PySide6 import QtCore, QtNetwork

from imperialism_remake.base import constants
from imperialism_remake.lib import network as lib_network
from imperialism_remake.server import messages
from imperialism_remake.server.server_chat import ChatReceiver
from imperialism_remake.server.server_game import GameReceiver
from imperialism_remake.server.server_lobby import LobbyReceiver
from imperialism_remake.server.server_network_client import ServerNetworkClient

logger: logging.Logger = logging.getLogger(__name__)


class ServerManager(QtCore.QObject):
    """
    Manages the server, the clients on the server and the general services on the server. In particular creates new
    clients (NetworkClient) on the server (named server clients). The messages about games, the lobby and the chat are
    handled by their own receivers.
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
        #: the connected clients, shared with the receivers, therefore only changed in place
        self.server_clients = []

        self._game_receiver = GameReceiver()
        self._lobby_receiver = LobbyReceiver(self.server_clients)
        self._chat_receiver = ChatReceiver(self.server_clients)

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
        The receivers for the game, the lobby and the chat follow once the client has a name. Not intended for outside
        use.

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

        # only a client on the same computer (the hosting player) may shut down the server or save and load games,
        # system messages of other clients are dropped; shutting down must work even if the client never gets a name
        client.is_local = socket.peerAddress().isLoopback()
        if client.is_local:
            client.connect_to_channel(constants.C.SYSTEM, self._system_messages)
        else:
            logger.info('client %s is not local, no system channel', new_id)

        client.connect_to_channel(constants.C.GENERAL, self._general_messages)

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
        self._game_receiver.remove_client(client)

    def _system_messages(self, client: ServerNetworkClient, channel: constants.C, action: constants.M, content) -> None:
        """
        Handles system messages of a local client to its local server, except for saving and loading games, which the
        game receiver handles. Not intended for outside use.

        Args:
            client: Value used for client.
            channel: Value used for channel.
            action: Value used for action.
            content: Value used for content.
        """
        logger.debug('_system_messages action: %s', action)

        if action == constants.M.SYSTEM_SHUTDOWN:
            self._shut_down()

        elif action == constants.M.SYSTEM_MONITOR_UPDATE:

            update = messages.MonitorUpdate(number_connected_clients=len(self.server_clients))
            client.send(constants.C.SYSTEM, constants.M.SYSTEM_MONITOR_UPDATE, update)

    def _shut_down(self) -> None:
        """
        Stop the server: accept no new clients, end the game and disconnect all clients.
        """
        logger.info('server manager shuts down')
        self.server.stop()
        # before disconnecting, otherwise the turn is processed when the players the others wait for are gone
        self._game_receiver.stop()
        # a copy, because clients may be removed from the list as soon as they are disconnected
        for client in list(self.server_clients):
            client.flush()
            client.disconnect_from_host()
        self.shutdown.emit()

    def _general_messages(self, client: ServerNetworkClient, channel: constants.C, action: constants.M, content) -> None:
        """
        Handles the name of a client. Once it has one, the client can use the game, the lobby and the chat; until then
        its messages on these channels are dropped.

        Args:
            client: Value used for client.
            channel: Value used for channel.
            action: Value used for action.
            content: Value used for content.
        """
        logger.debug('_general_messages action: %s', action)
        if action == constants.M.GENERAL_NAME:
            # a client names itself only once per session; later or invalid names are ignored
            name = content.name.strip()
            if client.name:
                logger.warning('client %s already named %r, ignoring new name %r', client.client_id, client.name,
                               name)
            elif not name:
                logger.warning('client %s sent an empty name, ignoring it', client.client_id)
            else:
                client.name = name
                self._game_receiver.connect(client)
                self._lobby_receiver.connect(client)
                self._chat_receiver.connect(client)
