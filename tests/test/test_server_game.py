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
Tests the game messages on the server: loading, saving and turns.
"""

import uuid

import pytest
import server_helpers

from imperialism_remake.base import constants
from imperialism_remake.server import messages
from imperialism_remake.server.models import scenario_archive
from imperialism_remake.server.models.workforce_action import WorkforceAction
from imperialism_remake.server.models.workforce_type import WorkforceType
from imperialism_remake.server.server_game import GameReceiver
from imperialism_remake.server.server_network_client import ServerNetworkClient


@pytest.fixture
def receiver(qapp) -> GameReceiver:
    """
    A game receiver without a running game.
    """
    return GameReceiver()


@pytest.fixture
def client(receiver) -> server_helpers.RecordingClient:
    """
    A client on the hosting computer, connected to the game receiver.
    """
    client = server_helpers.RecordingClient(is_local=True)
    receiver.connect(client)
    return client


def test_game_load_of_core_scenario(client) -> None:
    """
    Starting a core scenario answers with the scenario for the chosen nation.
    """
    request = messages.GameLoadRequest(scenario='Europe1814.scenario', nation=3)
    server_helpers.deliver(client, constants.C.SYSTEM, constants.M.GAME_LOAD_REQUEST, request)

    [(action, response)] = client.sent
    assert action == constants.M.GAME_LOAD_RESPONSE
    assert response.nation == 3
    assert response.scenario.archive.properties.title == 'Europe 1814'


def _load_game(client: ServerNetworkClient, nation: int = 3) -> None:
    """
    The client starts the core scenario with a nation.
    """
    request = messages.GameLoadRequest(scenario='Europe1814.scenario', nation=nation)
    server_helpers.deliver(client, constants.C.SYSTEM, constants.M.GAME_LOAD_REQUEST, request)


def _turn_request(nation: int, workforce_id: uuid.UUID) -> messages.TurnPlannedContent:
    """
    Orders naming a nation, with a new engineer standing at a tile.
    """
    return messages.TurnPlannedContent(nation=nation, workforces=[scenario_archive.WorkforceRecord(
        id=workforce_id, type=WorkforceType.ENGINEER, action=WorkforceAction.STAND,
        row=13, column=29, new_row=13, new_column=29)])


def test_game_load_makes_client_the_player(receiver, client) -> None:
    """
    The client that loads a game plays the chosen nation.
    """
    _load_game(client, 3)

    assert receiver._server_turn_processor.get_nation(client) == 3


def test_turn_orders_apply_to_the_assigned_nation(receiver, client) -> None:
    """
    The nation named in a turn request is ignored, the orders are for the nation of the client.
    """
    _load_game(client, 3)
    workforce_id = uuid.uuid4()

    server_helpers.deliver(client, constants.C.GAME, constants.M.GAME_TURN_PROCESS_REQUEST,
                           _turn_request(5, workforce_id))

    scenario = receiver._server_turn_processor.get_scenario()
    assert workforce_id in scenario.get_nation_asset(3).get_workforces()
    assert workforce_id not in scenario.get_nation_asset(5).get_workforces()
    assert client.sent[-1][0] == constants.M.GAME_TURN_PROCESS_RESPONSE


def test_turn_request_without_game_is_ignored(client) -> None:
    """
    A client that does not play a nation cannot give orders.
    """
    server_helpers.deliver(client, constants.C.GAME, constants.M.GAME_TURN_PROCESS_REQUEST,
                           _turn_request(3, uuid.uuid4()))

    assert client.sent == []


def test_saved_game_started_by_file_name(receiver, client) -> None:
    """
    Continuing a saved game by file name starts it for the chosen nation.
    """
    request = messages.GameLoadRequest(file_name=server_helpers.SAVED_GAME, nation=2)
    server_helpers.deliver(client, constants.C.SYSTEM, constants.M.GAME_LOAD_REQUEST, request)

    [(action, response)] = client.sent
    assert action == constants.M.GAME_LOAD_RESPONSE
    assert response.nation == 2
    assert receiver._server_turn_processor.get_nation(client) == 2


def _no_player_nation(file_name: str) -> None:
    """
    Write a scenario that does not name the nation of the player.
    """
    archive = scenario_archive.ScenarioArchive.read(server_helpers.SAVED_GAME)
    archive.properties.player_nation = None
    archive.write(file_name)


def _assert_load_refused(receiver, client, **request) -> None:
    """
    A load request is refused and leaves the running game, and its players alone.
    """
    other = server_helpers.RecordingClient()
    _load_game(client, 3)
    receiver._server_turn_processor.set_player(other, 5)
    game = receiver._server_turn_processor.get_scenario()
    client.sent.clear()

    server_helpers.deliver(client, constants.C.SYSTEM, constants.M.GAME_LOAD_REQUEST,
                           messages.GameLoadRequest(**request))

    refused = messages.GameLoadRefused(scenario=request.get('scenario'), file_name=request.get('file_name'))
    assert client.sent == [(constants.M.GAME_LOAD_REFUSED, refused)]
    assert receiver._server_turn_processor.get_scenario() is game
    assert receiver._server_turn_processor.get_nation(client) == 3
    assert receiver._server_turn_processor.get_nation(other) == 5


@pytest.mark.parametrize('request_values', [
    {'scenario': '../../secret.scenario', 'nation': 2},
    {'scenario': 'Europe1814.scenario', 'nation': 999},
    {'file_name': 'does_not_exist.scenario', 'nation': 2},
    {'file_name': __file__, 'nation': 2},
])
def test_game_load_is_refused(receiver, client, request_values) -> None:
    """
    An unknown scenario, an unknown nation, a missing file and a file that is no scenario are refused.
    """
    _assert_load_refused(receiver, client, **request_values)


@pytest.mark.parametrize('write_file, nation', [(server_helpers.corrupt_data, 2), (server_helpers.no_nations, 2),
                                                 (server_helpers.no_rules, 2), (_no_player_nation, None),
                                                 (server_helpers.no_capital, 2), (server_helpers.no_capital, 0),
                                                 (server_helpers.no_capital_town, 2)])
def test_load_of_damaged_game_is_refused(receiver, client, tmp_path, write_file, nation) -> None:
    """
    A damaged saved game and one without nations, without rules or without a nation for the player are refused, also if
    any nation (here 0), not only that of the player, has no capital with a town.
    """
    file_name = str(tmp_path / 'damaged.scenario')
    write_file(file_name)

    _assert_load_refused(receiver, client, file_name=file_name, nation=nation)


def _save(client, file_name: str) -> None:
    """
    The client asks to save the running game.
    """
    client.sent.clear()
    server_helpers.deliver(client, constants.C.SYSTEM, constants.M.GAME_SAVE_REQUEST,
                           messages.GameSaveRequest(file_name=file_name))


def test_game_save_is_confirmed(client, tmp_path) -> None:
    """
    A saved game is confirmed with its file name and can be loaded again.
    """
    file_name = str(tmp_path / 'saved.scenario')
    _load_game(client, 3)
    _save(client, file_name)

    assert client.sent == [(constants.M.GAME_SAVE_RESPONSE, messages.GameSaveResponse(file_name=file_name))]
    assert scenario_archive.ScenarioArchive.read(file_name).properties.player_nation == 3


def test_failed_game_save_is_refused(client, tmp_path) -> None:
    """
    Saving into a missing folder or over a folder is refused and raises nothing.
    """
    _load_game(client, 3)
    for file_name in [str(tmp_path / 'missing' / 'saved.scenario'), str(tmp_path)]:
        _save(client, file_name)
        assert client.sent == [(constants.M.GAME_SAVE_REFUSED, messages.GameSaveRefused(file_name=file_name))]


def test_game_save_without_game_is_refused(client, tmp_path) -> None:
    """
    Without a running game there is nothing to save.
    """
    file_name = tmp_path / 'saved.scenario'
    _save(client, str(file_name))

    assert client.sent == [(constants.M.GAME_SAVE_REFUSED, messages.GameSaveRefused(file_name=str(file_name)))]
    assert not file_name.exists()
