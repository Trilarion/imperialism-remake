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
Examples for base.network and server.network using ServerProcess
"""

import os
import sys

from PySide6 import QtCore


def client_connect() -> None:
    """
    Client tries to connect.
    """
    client.connect_to_host(constants.NETWORK_PORT)


def send() -> None:
    """
    Client sends a message.
    """
    client.connect_to_channel(constants.C.LOBBY, receive)
    client.send(constants.C.LOBBY, constants.M.LOBBY_SCENARIO_CORE_LIST)


def receive(client, channel, action, content) -> None:
    """
    Receives the answer.

    Args:
        client: Value used for client.
        channel: Value used for channel.
        action: Value used for action.
        content: Value used for content.
    """
    client.disconnect_from_channel(channel, receive)
    print('received on channel {} with action {} and content {}'.format(channel, action, content))


def send_shutdown() -> None:
    """
    Send shutdown message.
    """
    client.send(constants.C.SYSTEM, constants.M.SYSTEM_SHUTDOWN)


if __name__ == '__main__':

    # add source directory to path if needed
    source_directory = os.path.realpath(
        os.path.join(os.path.abspath(os.path.dirname(__file__)), os.path.pardir, os.path.pardir, 'source'))
    if source_directory not in sys.path:
        sys.path.insert(0, source_directory)

    from imperialism_remake.base import constants, network as base_network
    from imperialism_remake.server import messages
    from imperialism_remake.server import server_process

    # create server process and start it, in debug mode so that its log is printed on the console
    server_process = server_process.ServerProcess(debug=True)
    server_process.start()

    # create app in this process
    app = QtCore.QCoreApplication([])

    client = base_network.NetworkClient(messages.TO_CLIENT)

    # actions
    QtCore.QTimer.singleShot(100, client_connect)
    QtCore.QTimer.singleShot(1000, send)
    QtCore.QTimer.singleShot(2000, send_shutdown)
    QtCore.QTimer.singleShot(3000, app.quit)

    app.exec()
    print('client app has quit')

    # wait for server
    server_process.join()
