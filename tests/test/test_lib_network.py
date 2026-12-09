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
Tests the TCP socket wrapper and the client network connection shutdown.
"""

import pytest

from imperialism_remake.base.network import NetworkClient
from imperialism_remake.client.client.client_network_connection import ClientNetworkConnection
from imperialism_remake.lib import network as lib_network


@pytest.fixture
def server(qapp):
    """
    Start a local server on a free port and collect the sockets of accepted clients.
    """
    tcp_server = lib_network.ExtendedTcpServer()
    tcp_server.start(0)
    tcp_server.accepted = []
    tcp_server.new_client.connect(lambda socket: tcp_server.accepted.append(lib_network.ExtendedTcpSocket(socket)))
    yield tcp_server
    for accepted in tcp_server.accepted:
        accepted.disconnect_from_host()
    tcp_server.stop()


def _port(server) -> int:
    return server.tcp_server.serverPort()


def test_flush_delivers_pending_message(qtbot, server) -> None:
    """
    A message sent and flushed arrives completely on the server side.
    """
    client = lib_network.ExtendedTcpSocket()
    client.connect_to_host(_port(server))
    qtbot.waitUntil(lambda: len(server.accepted) == 1)
    messages = []
    server.accepted[0].received.connect(messages.append)

    client.send({'key': 'value'})

    assert client.flush() is True
    qtbot.waitUntil(lambda: messages == [{'key': 'value'}])
    client.disconnect_from_host()


def test_flush_without_pending_data_returns_true(qapp) -> None:
    """
    Flushing an unconnected socket with nothing to write succeeds immediately.
    """
    assert lib_network.ExtendedTcpSocket().flush() is True


def test_stop_when_not_connected_does_not_raise(qapp) -> None:
    """
    Quitting without a server connection must not fail because of the shutdown message.
    """
    ClientNetworkConnection(NetworkClient()).stop()


def test_stop_sends_shutdown_when_connected(qtbot, server) -> None:
    """
    Stopping a connected client delivers the shutdown message to the server.
    """
    network_client = NetworkClient()
    network_client.connect_to_host(_port(server))
    qtbot.waitUntil(lambda: len(server.accepted) == 1)
    messages = []
    server.accepted[0].received.connect(messages.append)

    ClientNetworkConnection(network_client).stop()

    qtbot.waitUntil(lambda: len(messages) == 1)
    network_client.disconnect_from_host()


def test_local_network_connect_reports_failure(qapp, monkeypatch) -> None:
    """
    A failing connection is reported to the user and the application quits instead of raising.
    """
    from PySide6 import QtWidgets

    from imperialism_remake.client.client import client

    shown = []
    quit_calls = []

    def fail() -> None:
        raise RuntimeError('Failed to connect to server: host=x port=1')

    monkeypatch.setattr(client.network_connection, 'start', fail)
    monkeypatch.setattr(QtWidgets.QMessageBox, 'critical', lambda *args: shown.append(args))
    monkeypatch.setattr(QtWidgets.QApplication, 'quit', lambda: quit_calls.append(True))

    client.local_network_connect()

    assert len(shown) == 1
    assert 'Failed to connect to server' in shown[0][2]
    assert quit_calls == [True]
