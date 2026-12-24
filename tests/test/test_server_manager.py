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
Tests the server manager: client names, which channels a client gets, the system channel, disconnects and shutdown.
"""

import pytest
import server_helpers

from imperialism_remake.client.client.client_network_connection import ClientNetworkConnection
from imperialism_remake.client.shell import options
from imperialism_remake.domain.enums import TerrainType
from imperialism_remake.protocol import identifiers, messages
from imperialism_remake.protocol.network_client import NetworkClient
from imperialism_remake.server.server_manager import ServerManager
from imperialism_remake.server.server_network_client import ServerNetworkClient


@pytest.fixture
def manager(qapp) -> ServerManager:
    """
    A server manager that is not listening on the network.
    """
    return ServerManager()


def _connect(manager: ServerManager, address: str = '127.0.0.1', name: str | None = None) -> ServerNetworkClient:
    """
    Connect a client that records what is sent to it and optionally names itself.
    """
    manager._new_client(server_helpers.FakeSocket(address))
    client = manager.server_clients[-1]
    client.sent = []
    client.send = lambda channel, action, content=None: client.sent.append((action, content))
    if name is not None:
        _send_name(client, name)
    return client


def _send_name(client: ServerNetworkClient, name: str) -> None:
    """
    Deliver a GENERAL_NAME message from the client to the manager.
    """
    server_helpers.deliver(client, identifiers.C.GENERAL, identifiers.M.GENERAL_NAME, messages.ClientName(name=name))


def _load_game(client: ServerNetworkClient, nation: int) -> None:
    """
    The client starts the core scenario with a nation.
    """
    server_helpers.deliver(client, identifiers.C.SYSTEM, identifiers.M.GAME_LOAD_REQUEST,
                           messages.GameLoadRequest(scenario='Europe1814.scenario', nation=nation))


def test_first_name_is_accepted(manager) -> None:
    """
    The first valid name is stored, without surrounding whitespace.
    """
    assert _connect(manager, name='  Bob ').name == 'Bob'


def test_name_cannot_be_changed(manager) -> None:
    """
    A later name does not replace the first one and does not connect the receivers again.
    """
    client = _connect(manager, name='Bob')
    _send_name(client, 'Mallory')

    assert client.name == 'Bob'
    assert len(client.channels[identifiers.C.LOBBY].callbacks) == 1


@pytest.mark.parametrize('name', ['', '   '])
def test_empty_name_is_ignored(manager, name) -> None:
    """
    Empty names are ignored and a valid name can still follow.
    """
    client = _connect(manager, name=name)
    assert client.name == ''
    assert identifiers.C.LOBBY not in client.channels
    _send_name(client, 'Bob')
    assert client.name == 'Bob'
    assert identifiers.C.LOBBY in client.channels


def test_channels_wait_for_the_name(manager) -> None:
    """
    Before a client has a name it cannot use the chat, the lobby and the game, nor load or save.
    """
    client = _connect(manager)
    assert set(client.channels) == {identifiers.C.GENERAL, identifiers.C.SYSTEM}
    _load_game(client, 3)
    assert client.sent == []

    _send_name(client, 'Bob')

    assert set(client.channels) == set(identifiers.C)
    _load_game(client, 3)
    assert [action for action, _ in client.sent] == [identifiers.M.GAME_LOAD_RESPONSE]


@pytest.mark.parametrize('address, has_system_channel', [('127.0.0.1', True), ('::1', True),
                                                          ('192.0.2.1', False)])
def test_system_channel_only_for_local_clients(manager, address, has_system_channel) -> None:
    """
    Only a client on the same computer may shut down the server or save and load games, also after it has a name.
    """
    client = _connect(manager, address)
    assert (identifiers.C.SYSTEM in client.channels) == has_system_channel

    _send_name(client, 'Bob')

    assert client.is_local == has_system_channel
    assert (identifiers.C.SYSTEM in client.channels) == has_system_channel
    assert identifiers.C.LOBBY in client.channels


def test_monitor_counts_all_clients(manager) -> None:
    """
    The server monitor also counts clients without a name.
    """
    client = _connect(manager, name='Bob')
    _connect(manager)

    server_helpers.deliver(client, identifiers.C.SYSTEM, identifiers.M.SYSTEM_MONITOR_UPDATE, messages.Empty())

    assert client.sent == [(identifiers.M.SYSTEM_MONITOR_UPDATE, messages.MonitorUpdate(number_connected_clients=2))]


def test_game_load_over_the_network(qtbot, manager, monkeypatch) -> None:
    """
    A client starts a core scenario through a real connection and receives the scenario (a large message).
    """
    monkeypatch.setattr(options, 'get_option', lambda option: 'Bob')
    manager.server.start(0)
    network_client = NetworkClient(messages.TO_CLIENT)
    network_client.connect_to_host(manager.server.tcp_server.serverPort())
    received = []
    network_client.connect_to_channel(identifiers.C.SYSTEM, lambda *letter: received.append(letter))

    connection = ClientNetworkConnection(network_client)
    connection.send_client_name()
    connection.send_game_to_load(scenario='Europe1814.scenario', nation=0)

    qtbot.waitUntil(lambda: len(received) == 1, timeout=10000)
    _, channel, action, content = received[0]
    assert action == identifiers.M.GAME_LOAD_RESPONSE
    base = content.scenario.to_scenario_base()
    assert len(base.provinces) == 213
    assert base.rules.terrain(TerrainType.SEA).name == 'Sea'

    network_client.disconnect_from_host()
    manager.server.stop()


def test_disconnected_client_is_forgotten(manager) -> None:
    """
    A client that disconnects is removed from the clients and the players.
    """
    client = _connect(manager, name='Bob')
    _load_game(client, 3)
    turn_processor = manager._game_receiver._server_turn_processor
    assert turn_processor.get_nation(client) == 3

    client.disconnected.emit()

    assert manager.server_clients == []
    assert turn_processor.get_nation(client) is None


def test_preview_does_not_replace_the_running_game(manager) -> None:
    """
    Looking at a scenario in the lobby leaves the running game and its players alone.
    """
    client = _connect(manager, name='Bob')
    _load_game(client, 3)
    turn_processor = manager._game_receiver._server_turn_processor
    game = turn_processor.get_scenario()

    server_helpers.deliver(_connect(manager, name='Alice'), identifiers.C.LOBBY, identifiers.M.LOBBY_SCENARIO_PREVIEW,
                           messages.ScenarioPreviewRequest(scenario='Europe1814.scenario'))

    assert turn_processor.get_scenario() is game
    assert turn_processor.get_nation(client) == 3


def test_shutdown_disconnects_all_clients(qtbot, manager) -> None:
    """
    A client without a name shuts the server down; all clients are disconnected before the shutdown signal.
    """
    manager.server.start(0)
    network_clients = [NetworkClient(messages.TO_CLIENT) for _ in range(3)]
    for network_client in network_clients:
        network_client.connect_to_host(manager.server.tcp_server.serverPort())
    qtbot.waitUntil(lambda: len(manager.server_clients) == 3)

    clients_at_shutdown = []
    manager.shutdown.connect(lambda: clients_at_shutdown.append(len(manager.server_clients)))
    ClientNetworkConnection(network_clients[0]).stop()

    qtbot.waitUntil(lambda: not any(network_client.is_connected() for network_client in network_clients))
    assert clients_at_shutdown == [0]
    assert not manager.server.is_listening()


def test_shutdown_processes_no_turn(manager, monkeypatch) -> None:
    """
    Disconnecting the player the others wait for normally processes the turn, but not when the server shuts down.
    """
    clients = [_connect(manager, name=name) for name in ('Alice', 'Bob')]
    _load_game(clients[0], 3)
    manager._game_receiver._server_turn_processor.set_player(clients[1], 5)
    server_helpers.deliver(clients[1], identifiers.C.GAME, identifiers.M.GAME_TURN_PROCESS_REQUEST,
                           messages.TurnPlannedContent(nation=5, workforces=[]))
    for client in clients:
        client.sent.clear()
        # the fake sockets have no connection that could end
        monkeypatch.setattr(client, 'disconnect_from_host', client.disconnected.emit)

    server_helpers.deliver(clients[0], identifiers.C.SYSTEM, identifiers.M.SYSTEM_SHUTDOWN, messages.Empty())

    assert manager.server_clients == []
    assert [client.sent for client in clients] == [[], []]
