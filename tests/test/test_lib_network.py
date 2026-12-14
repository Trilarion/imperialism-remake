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
Tests the TCP socket wrapper (framing, limits) and the client network connection shutdown.
"""

import gc
import json
import zlib

import pytest
from PySide6 import QtNetwork

from imperialism_remake.base.network import NetworkClient
from imperialism_remake.client.client.client_network_connection import ClientNetworkConnection
from imperialism_remake.lib import network as lib_network
from imperialism_remake.server import messages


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


def test_connecting_while_connected_raises(qtbot, server) -> None:
    """
    Connecting again is refused and leaves the existing connection usable; after disconnecting it is possible.
    """
    client = lib_network.ExtendedTcpSocket()
    client.connect_to_host(_port(server))
    qtbot.waitUntil(lambda: len(server.accepted) == 1)
    received = []
    server.accepted[0].received.connect(received.append)

    with pytest.raises(RuntimeError, match='Already connected'):
        client.connect_to_host(_port(server))

    client.send([1])
    qtbot.waitUntil(lambda: received == [[1]])

    client.disconnect_from_host()
    qtbot.waitUntil(lambda: not client.is_connected())
    client.connect_to_host(_port(server))
    assert client.is_connected()
    client.disconnect_from_host()


def test_flush_delivers_pending_message(qtbot, server) -> None:
    """
    A message sent and flushed arrives completely on the server side.
    """
    client = lib_network.ExtendedTcpSocket()
    client.connect_to_host(_port(server))
    qtbot.waitUntil(lambda: len(server.accepted) == 1)
    received = []
    server.accepted[0].received.connect(received.append)

    client.send({'key': 'value'})

    assert client.flush() is True
    qtbot.waitUntil(lambda: received == [{'key': 'value'}])
    client.disconnect_from_host()


def test_flush_without_pending_data_returns_true(qapp) -> None:
    """
    Flushing an unconnected socket with nothing to write succeeds immediately.
    """
    assert lib_network.ExtendedTcpSocket().flush() is True


def test_connected_sockets_can_be_discarded(qtbot, server) -> None:
    """
    Both ends of a connection can be deleted without disconnecting first; this used to crash the interpreter.
    """
    client = lib_network.ExtendedTcpSocket()
    client.connect_to_host(_port(server))
    qtbot.waitUntil(lambda: len(server.accepted) == 1)
    disconnected = []
    server.accepted[0].disconnected.connect(lambda: disconnected.append(True))

    del client
    gc.collect()

    qtbot.waitUntil(lambda: disconnected == [True])
    server.accepted.clear()
    gc.collect()


def test_stop_when_not_connected_does_not_raise(qapp) -> None:
    """
    Quitting without a server connection must not fail because of the shutdown message.
    """
    ClientNetworkConnection(NetworkClient(messages.TO_CLIENT)).stop()


def test_stop_sends_shutdown_when_connected(qtbot, server) -> None:
    """
    Stopping a connected client delivers the shutdown message to the server.
    """
    network_client = NetworkClient(messages.TO_CLIENT)
    network_client.connect_to_host(_port(server))
    qtbot.waitUntil(lambda: len(server.accepted) == 1)
    received = []
    server.accepted[0].received.connect(received.append)

    ClientNetworkConnection(network_client).stop()

    qtbot.waitUntil(lambda: len(received) == 1)
    network_client.disconnect_from_host()


def _frame(payload: bytes) -> bytes:
    """
    A frame as ExtendedTcpSocket sends it: length header and payload.
    """
    return len(payload).to_bytes(4, 'big') + payload


def _connected_raw_client(qtbot, server) -> lib_network.ExtendedTcpSocket:
    """
    A client connected to the server fixture, whose socket is used to write raw bytes.
    """
    client = lib_network.ExtendedTcpSocket()
    client.connect_to_host(_port(server))
    qtbot.waitUntil(lambda: len(server.accepted) == 1)
    return client


def _write(client: lib_network.ExtendedTcpSocket, data: bytes) -> None:
    """
    Write raw bytes and wait until they are sent.
    """
    client.socket.write(data)
    client.flush()


def test_message_split_over_several_deliveries_is_received_once(qtbot, server) -> None:
    """
    A frame that arrives in parts is processed once it is complete, two frames in one delivery are both processed.
    """
    client = _connected_raw_client(qtbot, server)
    received = []
    server.accepted[0].received.connect(received.append)
    frame = _frame(zlib.compress(json.dumps({'part': 'one'}).encode('utf-8')))

    _write(client, frame[:3])
    qtbot.wait(100)
    _write(client, frame[3:10])
    qtbot.wait(100)
    assert received == []

    _write(client, frame[10:] + _frame(zlib.compress(b'[2]')))
    qtbot.waitUntil(lambda: len(received) == 2)
    assert received == [{'part': 'one'}, [2]]
    client.disconnect_from_host()


@pytest.mark.parametrize('data', [
    (lib_network.MAX_MESSAGE_SIZE + 1).to_bytes(4, 'big'),
    _frame(zlib.compress(b' ' * (lib_network.MAX_UNCOMPRESSED_SIZE + 1))),
    _frame(b'not compressed'),
    _frame(zlib.compress(b'{not json')),
    _frame(zlib.compress(b'[1]') + b'trailing'),
], ids=['too large', 'decompresses too large', 'not compressed', 'not json', 'trailing data'])
def test_invalid_message_closes_connection(qtbot, server, data) -> None:
    """
    Oversized, undecodable or invalid messages close the connection without being processed.
    """
    client = _connected_raw_client(qtbot, server)
    received = []
    server.accepted[0].received.connect(received.append)

    _write(client, data)

    qtbot.waitUntil(lambda: client.socket.state() == QtNetwork.QAbstractSocket.SocketState.UnconnectedState)
    assert received == []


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
