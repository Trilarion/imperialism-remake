# Imperialism remake
# Copyright (C) The remake team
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

Examples for usages of ExtendedTcpSocket and ExtendedTcpServer from lib.network

Copyright (c) 2026 The Imperialism Remake team
"""

import datetime
import os
import sys

from PySide6 import QtCore

PORT = 37846


def now() -> str:
    """
    Return current time, including fractions of seconds.

    Returns:
        Result produced by this operation.
    """
    return datetime.datetime.now().strftime('%H:%M:%S,%f')


def log(message) -> None:
    """
    Print a log message including the current time.

    Args:
        message: Value used for message.
    """
    print('{}  {}'.format(now(), message))


def client_connected() -> None:
    """
    Client has connected.
    """
    log('client connected')


def client_disconnected() -> None:
    """
    Client has been disconnected.
    """
    log('client disconnected')


def client_connect() -> None:
    """
    Action, client tries to connect.
    """
    log('client tries to connect')
    client.connect_to_host(PORT)


def client_sends_something() -> None:
    """
    Action, client tries to send something.
    """
    log('client tries to send something')
    client.send({'cat': [1, 2, 3]})


def client_received(message) -> None:
    """
    Client received a message

    Args:
        message: Value used for message.
    """
    log('client received message: {}'.format(message))


def server_start() -> None:
    """
    Action, server tries to start.
    """
    log('server tries to start')
    server.start(PORT)


def server_stop() -> None:
    """
    Action, server tries to stop.
    """
    log('server tries to stop')
    server.stop()


server_client = None  # server client


def server_new_client(client) -> None:
    """
    New client connected to server.

    Args:
        client: Value used for client.
    """
    global server_client
    server_client = network.ExtendedTcpSocket(client)
    server_client.received.connect(server_client_received)
    server_client.error.connect(print)
    log('server has new connection')


def server_client_received(message) -> None:
    """
    Connected server client received something.

    Args:
        message: Value used for message.
    """
    log('server-client received message: {}'.format(message))


def server_client_sends_something() -> None:
    """
    Action, server client tries to send something
    """
    log('server-client tries to send something')
    server_client.send([1, 2, 'Three'])


if __name__ == '__main__':

    # add source directory to path if needed
    source_directory = os.path.realpath(
        os.path.join(os.path.abspath(os.path.dirname(__file__)), os.path.pardir, os.path.pardir, 'source'))
    if source_directory not in sys.path:
        sys.path.insert(0, source_directory)

    from imperialism_remake.lib import network

    app = QtCore.QCoreApplication([])

    # create client
    client = network.ExtendedTcpSocket()
    client.connected.connect(client_connected)
    client.disconnected.connect(client_disconnected)
    client.received.connect(client_received)
    client.error.connect(print)

    server = network.ExtendedTcpServer()
    server.new_client.connect(server_new_client)

    # actions
    # server stars and client connected
    QtCore.QTimer.singleShot(100, server_start)
    QtCore.QTimer.singleShot(200, client_connect)
    # they exchange messages
    QtCore.QTimer.singleShot(1000, client_sends_something)
    QtCore.QTimer.singleShot(1100, server_client_sends_something)
    # server stops, should disconnect the client
    QtCore.QTimer.singleShot(4500, server_stop)
    # quit the app
    QtCore.QTimer.singleShot(5000, app.quit)

    app.exec()
