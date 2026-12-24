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
The network client with the channels, actions and the protocol version of the game.
"""

from PySide6 import QtNetwork

from imperialism_remake.base import constants
from imperialism_remake.lib.net import messaging

#: version of the message protocol, increase it when messages change incompatibly
PROTOCOL_VERSION = 2


class NetworkClient(messaging.MessageClient):
    """
    A message client for the messages of the game.
    """

    def __init__(self, incoming_contents: messaging.ContentModels, socket: QtNetwork.QTcpSocket | None = None) -> None:
        """
        We start with an empty channels list.

        Args:
            incoming_contents: Content model for each action this client accepts.
            socket: A socket if there is one existing already.
        """
        super().__init__(PROTOCOL_VERSION, constants.C, constants.M, incoming_contents, socket)
