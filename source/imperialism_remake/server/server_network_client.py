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
Provide server network client functionality.
"""

from PySide6 import QtNetwork

from imperialism_remake.base import network as base_network
from imperialism_remake.server import messages


class ServerNetworkClient(base_network.NetworkClient):
    """
    Server side of a connection to a client. Accepts the messages clients send to the server.
    """

    def __init__(self, socket: QtNetwork.QTcpSocket | None = None) -> None:
        """
        Initialize the instance.

        Args:
            socket: The socket of the connection, None to create one.
        """
        super().__init__(messages.TO_SERVER, socket)

        #: whether the client runs on the hosting computer, set by the server manager
        self.is_local = False

        # important properties
        self.subscribed_to_chat = False
        self.name = ''
