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
Tests the message handling of the server manager: client names, the system channel, lobby, game loading,
turn orders and disconnects.
"""

import os
import uuid
import zipfile

import pytest
from PySide6 import QtNetwork

from imperialism_remake.base import constants
from imperialism_remake.base.network import NetworkClient
from imperialism_remake.client.client.client_network_connection import ClientNetworkConnection
from imperialism_remake.server import messages
from imperialism_remake.server.models import scenario_archive
from imperialism_remake.server.models.workforce_action import WorkforceAction
from imperialism_remake.server.models.workforce_type import WorkforceType
from imperialism_remake.server.server_manager import ServerManager
from imperialism_remake.server.server_network_client import ServerNetworkClient


class _RecordingClient(ServerNetworkClient):
    """
    A server client without a connection that records what is sent to it.
    """

    def __init__(self) -> None:
        super().__init__()
        self.client_id = uuid.uuid4()
        self.sent = []

    def send(self, channel, action, content=None) -> None:
        self.sent.append((action, content))


class _Socket(QtNetwork.QTcpSocket):
    """
    An unconnected socket that reports a given peer address.
    """

    def __init__(self, address: str) -> None:
        super().__init__()
        self._address = QtNetwork.QHostAddress(address)

    def peerAddress(self) -> QtNetwork.QHostAddress:
        return self._address


@pytest.fixture
def manager(qapp) -> ServerManager:
    """
    A server manager that is not listening on the network.
    """
    return ServerManager()


@pytest.fixture
def client(qapp) -> _RecordingClient:
    """
    A server client without a connection.
    """
    return _RecordingClient()


def _send_name(manager: ServerManager, client: ServerNetworkClient, name: str) -> None:
    """
    Deliver a GENERAL_NAME message from the client to the manager.
    """
    manager._general_messages(client, constants.C.GENERAL, constants.M.GENERAL_NAME, messages.ClientName(name=name))


def test_first_name_is_accepted(manager, client) -> None:
    """
    The first valid name is stored, without surrounding whitespace.
    """
    _send_name(manager, client, '  Bob ')
    assert client.name == 'Bob'


def test_name_cannot_be_changed(manager, client) -> None:
    """
    A later name does not replace the first one.
    """
    _send_name(manager, client, 'Bob')
    _send_name(manager, client, 'Mallory')
    assert client.name == 'Bob'


@pytest.mark.parametrize('name', ['', '   '])
def test_empty_name_is_ignored(manager, client, name) -> None:
    """
    Empty names are ignored and a valid name can still follow.
    """
    _send_name(manager, client, name)
    assert client.name == ''
    _send_name(manager, client, 'Bob')
    assert client.name == 'Bob'


@pytest.mark.parametrize('address, has_system_channel', [('127.0.0.1', True), ('::1', True),
                                                          ('192.0.2.1', False)])
def test_system_channel_only_for_local_clients(manager, address, has_system_channel) -> None:
    """
    Only a client on the same computer may shut down the server or save and load games.
    """
    manager._new_client(_Socket(address))

    assert (constants.C.SYSTEM in manager.server_clients[0].channels) == has_system_channel
    assert constants.C.LOBBY in manager.server_clients[0].channels


def test_lobby_lists_scenarios_by_id(manager, client) -> None:
    """
    The lobby offers the core scenario by title and id, not by path.
    """
    manager._lobby_messages(client, constants.C.LOBBY, constants.M.LOBBY_SCENARIO_CORE_LIST, messages.Empty())

    assert client.sent == [(constants.M.LOBBY_SCENARIO_CORE_LIST, messages.ScenarioList(
        scenarios=[messages.ScenarioEntry(title='Europe 1814', scenario='Europe1814.scenario')]))]


def test_lobby_preview_of_unknown_scenario_is_refused(manager, client) -> None:
    """
    A preview request for a scenario the lobby does not offer, for example a path, is refused.
    """
    request = messages.ScenarioPreviewRequest(scenario='../../secret.scenario')
    manager._lobby_messages(client, constants.C.LOBBY, constants.M.LOBBY_SCENARIO_PREVIEW, request)

    assert client.sent == [(constants.M.LOBBY_SCENARIO_PREVIEW_REFUSED,
                            messages.ScenarioPreviewRefused(scenario='../../secret.scenario'))]


def test_game_load_of_core_scenario(manager, client) -> None:
    """
    Starting a core scenario answers with the scenario for the chosen nation.
    """
    request = messages.GameLoadRequest(scenario='Europe1814.scenario', nation=3)
    manager._system_messages(client, constants.C.SYSTEM, constants.M.GAME_LOAD_REQUEST, request)

    [(action, response)] = client.sent
    assert action == constants.M.GAME_LOAD_RESPONSE
    assert response.nation == 3
    assert response.scenario.archive.properties.title == 'Europe 1814'


def test_game_load_over_the_network(qtbot, manager) -> None:
    """
    A client starts a core scenario through a real connection and receives the scenario (a large message).
    """
    manager.server.start(0)
    network_client = NetworkClient(messages.TO_CLIENT)
    network_client.connect_to_host(manager.server.tcp_server.serverPort())
    received = []
    network_client.connect_to_channel(constants.C.SYSTEM, lambda *letter: received.append(letter))

    ClientNetworkConnection(network_client).send_game_to_load(scenario='Europe1814.scenario', nation=0)

    qtbot.waitUntil(lambda: len(received) == 1, timeout=10000)
    _, channel, action, content = received[0]
    assert action == constants.M.GAME_LOAD_RESPONSE
    base = content.scenario.to_scenario_base()
    assert len(base.provinces) == 213
    assert base.rules['terrain_settings'][0]['name'] == 'Sea'

    network_client.disconnect_from_host()
    manager.server.stop()


def _load_game(manager: ServerManager, client: ServerNetworkClient, nation: int = 3) -> None:
    """
    The client starts the core scenario with a nation.
    """
    request = messages.GameLoadRequest(scenario='Europe1814.scenario', nation=nation)
    manager._system_messages(client, constants.C.SYSTEM, constants.M.GAME_LOAD_REQUEST, request)


def _turn_request(nation: int, workforce_id: uuid.UUID) -> messages.TurnPlannedContent:
    """
    Orders naming a nation, with a new engineer standing at a tile.
    """
    return messages.TurnPlannedContent(nation=nation, workforces=[scenario_archive.WorkforceRecord(
        id=workforce_id, type=WorkforceType.ENGINEER, action=WorkforceAction.STAND,
        row=5, column=5, new_row=5, new_column=5)])


def test_game_load_makes_client_the_player(manager, client) -> None:
    """
    The client that loads a game plays the chosen nation.
    """
    _load_game(manager, client, 3)

    assert manager._server_turn_processor.get_nation(client) == 3


def test_turn_orders_apply_to_the_assigned_nation(manager, client) -> None:
    """
    The nation named in a turn request is ignored, the orders are for the nation of the client.
    """
    _load_game(manager, client, 3)
    workforce_id = uuid.uuid4()

    manager._game_message_received(client, constants.C.GAME, constants.M.GAME_TURN_PROCESS_REQUEST,
                                   _turn_request(5, workforce_id))

    scenario = manager._server_turn_processor.get_scenario()
    assert workforce_id in scenario.get_nation_asset(3).get_workforces()
    assert workforce_id not in scenario.get_nation_asset(5).get_workforces()
    assert client.sent[-1][0] == constants.M.GAME_TURN_PROCESS_RESPONSE


def test_turn_request_without_game_is_ignored(manager, client) -> None:
    """
    A client that does not play a nation cannot give orders.
    """
    manager._game_message_received(client, constants.C.GAME, constants.M.GAME_TURN_PROCESS_REQUEST,
                                   _turn_request(3, uuid.uuid4()))

    assert client.sent == []


def test_disconnected_client_is_forgotten(manager) -> None:
    """
    A client that disconnects is removed from the clients and the players.
    """
    manager._new_client(_Socket('127.0.0.1'))
    client = manager.server_clients[0]
    manager._server_turn_processor.set_player(client, 3)

    client.disconnected.emit()

    assert manager.server_clients == []
    assert manager._server_turn_processor.get_nation(client) is None


def test_preview_does_not_replace_the_running_game(manager, client) -> None:
    """
    Looking at a scenario in the lobby leaves the running game and its players alone.
    """
    _load_game(manager, client, 3)
    game = manager._server_turn_processor.get_scenario()

    manager._lobby_messages(_RecordingClient(), constants.C.LOBBY, constants.M.LOBBY_SCENARIO_PREVIEW,
                            messages.ScenarioPreviewRequest(scenario='Europe1814.scenario'))

    assert manager._server_turn_processor.get_scenario() is game
    assert manager._server_turn_processor.get_nation(client) == 3


SAVED_GAME = os.path.join(constants.SCENARIO_FOLDER, 'test01.scenario')


def _preview(manager: ServerManager, client: ServerNetworkClient, **source) -> None:
    """
    The client asks for the preview of a scenario or saved game.
    """
    manager._lobby_messages(client, constants.C.LOBBY, constants.M.LOBBY_SCENARIO_PREVIEW,
                            messages.ScenarioPreviewRequest(**source))


def test_local_client_previews_saved_game(manager, client) -> None:
    """
    The client on the hosting computer gets the preview of a saved game by file name.
    """
    client.is_local = True
    _preview(manager, client, file_name=SAVED_GAME)

    [(action, preview)] = client.sent
    assert action == constants.M.LOBBY_SCENARIO_PREVIEW
    assert preview.file_name == SAVED_GAME
    assert preview.scenario is None
    assert preview.title == 'Europe 1814'


def test_remote_client_cannot_preview_files(manager, client) -> None:
    """
    Other clients cannot make the server open files.
    """
    _preview(manager, client, file_name=SAVED_GAME)

    assert client.sent == [(constants.M.LOBBY_SCENARIO_PREVIEW_REFUSED,
                            messages.ScenarioPreviewRefused(file_name=SAVED_GAME))]


@pytest.mark.parametrize('file_name', ['does_not_exist.scenario', __file__])
def test_preview_of_broken_file_is_refused(manager, client, file_name) -> None:
    """
    A missing file or a file that is no scenario archive is refused and raises nothing.
    """
    client.is_local = True
    _preview(manager, client, file_name=file_name)

    assert client.sent == [(constants.M.LOBBY_SCENARIO_PREVIEW_REFUSED,
                            messages.ScenarioPreviewRefused(file_name=file_name))]


def _corrupt_data(file_name: str) -> None:
    """
    Write a zip archive whose scenario properties cannot be decompressed.
    """
    with zipfile.ZipFile(file_name, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(constants.SCENARIO_FILE_PROPERTIES, 'x' * 100)
    with open(file_name, 'r+b') as file:
        # the data follows the local file header of 30 bytes and the member name, 0xff is no valid deflate block
        file.seek(30 + len(constants.SCENARIO_FILE_PROPERTIES))
        file.write(b'\xff')


def _tiles_outside_map(file_name: str) -> None:
    """
    Write a scenario with a province tile outside the map.
    """
    archive = scenario_archive.ScenarioArchive.read(SAVED_GAME)
    province = next(province for province in archive.provinces if province.id == archive.nations[0].provinces[0])
    province.tiles.append((0, archive.properties.map_rows))
    archive.write(file_name)


def _no_nations(file_name: str) -> None:
    """
    Write a scenario without nations.
    """
    archive = scenario_archive.ScenarioArchive.read(SAVED_GAME)
    archive.nations.clear()
    archive.write(file_name)


@pytest.mark.parametrize('write_file', [_corrupt_data, _tiles_outside_map, _no_nations])
def test_preview_of_damaged_scenario_is_refused(manager, client, tmp_path, write_file) -> None:
    """
    An archive with damaged data or a scenario that cannot be shown is refused and raises nothing.
    """
    file_name = str(tmp_path / 'damaged.scenario')
    write_file(file_name)
    client.is_local = True
    _preview(manager, client, file_name=file_name)

    assert client.sent == [(constants.M.LOBBY_SCENARIO_PREVIEW_REFUSED,
                            messages.ScenarioPreviewRefused(file_name=file_name))]


def test_new_client_on_hosting_computer_is_local(manager) -> None:
    """
    The server remembers which clients run on the hosting computer.
    """
    manager._new_client(_Socket('127.0.0.1'))
    manager._new_client(_Socket('192.0.2.1'))

    assert [client.is_local for client in manager.server_clients] == [True, False]


def test_saved_game_started_by_file_name(manager, client) -> None:
    """
    Continuing a saved game by file name starts it for the chosen nation.
    """
    request = messages.GameLoadRequest(file_name=SAVED_GAME, nation=2)
    manager._system_messages(client, constants.C.SYSTEM, constants.M.GAME_LOAD_REQUEST, request)

    [(action, response)] = client.sent
    assert action == constants.M.GAME_LOAD_RESPONSE
    assert response.nation == 2
    assert manager._server_turn_processor.get_nation(client) == 2


def _no_player_nation(file_name: str) -> None:
    """
    Write a scenario that does not name the nation of the player.
    """
    archive = scenario_archive.ScenarioArchive.read(SAVED_GAME)
    archive.properties.player_nation = None
    archive.write(file_name)


def _assert_load_refused(manager, client, **request) -> None:
    """
    A load request is refused and leaves the running game, and its players alone.
    """
    other = _RecordingClient()
    _load_game(manager, client, 3)
    manager._server_turn_processor.set_player(other, 5)
    game = manager._server_turn_processor.get_scenario()
    client.sent.clear()

    manager._system_messages(client, constants.C.SYSTEM, constants.M.GAME_LOAD_REQUEST,
                             messages.GameLoadRequest(**request))

    refused = messages.GameLoadRefused(scenario=request.get('scenario'), file_name=request.get('file_name'))
    assert client.sent == [(constants.M.GAME_LOAD_REFUSED, refused)]
    assert manager._server_turn_processor.get_scenario() is game
    assert manager._server_turn_processor.get_nation(client) == 3
    assert manager._server_turn_processor.get_nation(other) == 5


@pytest.mark.parametrize('request_values', [
    {'scenario': '../../secret.scenario', 'nation': 2},
    {'scenario': 'Europe1814.scenario', 'nation': 999},
    {'file_name': 'does_not_exist.scenario', 'nation': 2},
    {'file_name': __file__, 'nation': 2},
])
def test_game_load_is_refused(manager, client, request_values) -> None:
    """
    An unknown scenario, an unknown nation, a missing file and a file that is no scenario are refused.
    """
    _assert_load_refused(manager, client, **request_values)


@pytest.mark.parametrize('write_file, nation', [(_corrupt_data, 2), (_no_nations, 2), (_no_player_nation, None)])
def test_load_of_damaged_game_is_refused(manager, client, tmp_path, write_file, nation) -> None:
    """
    A damaged saved game, one without nations and one without a nation for the player are refused.
    """
    file_name = str(tmp_path / 'damaged.scenario')
    write_file(file_name)

    _assert_load_refused(manager, client, file_name=file_name, nation=nation)


def _save(manager, client, file_name: str) -> None:
    """
    The client asks to save the running game.
    """
    client.sent.clear()
    manager._system_messages(client, constants.C.SYSTEM, constants.M.GAME_SAVE_REQUEST,
                             messages.GameSaveRequest(file_name=file_name))


def test_game_save_is_confirmed(manager, client, tmp_path) -> None:
    """
    A saved game is confirmed with its file name and can be loaded again.
    """
    file_name = str(tmp_path / 'saved.scenario')
    _load_game(manager, client, 3)
    _save(manager, client, file_name)

    assert client.sent == [(constants.M.GAME_SAVE_RESPONSE, messages.GameSaveResponse(file_name=file_name))]
    assert scenario_archive.ScenarioArchive.read(file_name).properties.player_nation == 3


def test_failed_game_save_is_refused(manager, client, tmp_path) -> None:
    """
    Saving into a missing folder or over a folder is refused and raises nothing.
    """
    _load_game(manager, client, 3)
    for file_name in [str(tmp_path / 'missing' / 'saved.scenario'), str(tmp_path)]:
        _save(manager, client, file_name)
        assert client.sent == [(constants.M.GAME_SAVE_REFUSED, messages.GameSaveRefused(file_name=file_name))]


def test_game_save_without_game_is_refused(manager, client, tmp_path) -> None:
    """
    Without a running game there is nothing to save.
    """
    file_name = tmp_path / 'saved.scenario'
    _save(manager, client, str(file_name))

    assert client.sent == [(constants.M.GAME_SAVE_REFUSED, messages.GameSaveRefused(file_name=str(file_name)))]
    assert not file_name.exists()
