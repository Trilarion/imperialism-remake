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
The chat on the server: distributes the messages of clients and keeps the chat log.
"""

import collections
import logging
from datetime import datetime

from imperialism_remake.base import constants
from imperialism_remake.server import messages
from imperialism_remake.server.server_network_client import ServerNetworkClient

logger: logging.Logger = logging.getLogger(__name__)

#: number of messages kept in the chat log
MAX_LOG_MESSAGES = 100
#: longer chat messages (including time and name) are cut, so the chat log always fits into a network message
MAX_MESSAGE_LENGTH = 1000


class ChatReceiver:
    """
    Receives the chat messages of clients and distributes them to the subscribed clients.
    """

    def __init__(self, clients: list[ServerNetworkClient]) -> None:
        """
        Start with an empty chat log.

        Args:
            clients: The connected clients, kept up to date by the server manager.
        """
        self._clients = clients
        self._chat_log = collections.deque(maxlen=MAX_LOG_MESSAGES)

    def connect(self, client: ServerNetworkClient) -> None:
        """
        Receive the chat messages of a client.

        Args:
            client: The client.
        """
        client.connect_to_channel(constants.C.CHAT, self._chat_messages)

    def _chat_messages(self, client: ServerNetworkClient, channel: constants.C, action: constants.M, content) -> None:
        """
        Handles subscriptions, requests for the chat log and new chat messages.

        Args:
            client: The client.
            channel: The channel to answer on.
            action: The action.
            content: The chat message, if it is one.
        """
        logger.debug('_chat_messages action: %s', action)

        if action == constants.M.CHAT_SUBSCRIBE:
            # this client is notified of new chat messages
            client.subscribed_to_chat = True

        elif action == constants.M.CHAT_UNSUBSCRIBE:
            # this client is not notified of new chat messages anymore
            client.subscribed_to_chat = False

        elif action == constants.M.CHAT_LOG:
            # send the last chat messages
            client.send(channel, action, messages.ChatLog(messages=list(self._chat_log)))

        elif action == constants.M.CHAT_MESSAGE:
            # new chat message from this client, log and distribute
            now = datetime.now().strftime('%H:%M:%S')
            chat_message = '{}: {} - {}'.format(now, client.name, content.text)[:MAX_MESSAGE_LENGTH]
            self._chat_log.append(chat_message)

            for receiver in self._clients:
                if receiver.subscribed_to_chat:
                    receiver.send(constants.C.CHAT, constants.M.CHAT_MESSAGE, messages.ChatText(text=chat_message))
