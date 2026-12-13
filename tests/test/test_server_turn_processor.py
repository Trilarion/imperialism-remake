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
Tests the turn bookkeeping of the server: players, orders per turn and disconnects.
"""

import os
import uuid

import pytest

from imperialism_remake.base import constants
from imperialism_remake.server.models.turn_planned import TurnPlanned
from imperialism_remake.server.models.workforce import Workforce
from imperialism_remake.server.models.workforce_type import WorkforceType
from imperialism_remake.server.server_scenario import ServerScenario
from imperialism_remake.server.turn_processing.server_turn_processor import ServerTurnProcessor

SAVED_GAME = os.path.join(constants.SCENARIO_FOLDER, 'test01.scenario')


class _Client:
    """
    A client, only its id matters.
    """

    def __init__(self, name: str) -> None:
        self.client_id = name


@pytest.fixture
def processor():
    """
    A turn processor with a saved game, recording which clients get a turn result.
    """
    processor = ServerTurnProcessor()
    processor.set_scenario(ServerScenario.from_file(SAVED_GAME))
    processor.results = []
    processor.set_turn_processing_finished_event_handler(
        lambda client, turn_result: processor.results.append(client.client_id))
    return processor


def _orders(nation, *workforce_ids) -> TurnPlanned:
    """
    Orders that keep new engineers standing at a tile.
    """
    turn_planned = TurnPlanned(nation)
    for workforce_id in workforce_ids:
        turn_planned.add_workforce(Workforce(workforce_id, 5, 5, nation, WorkforceType.ENGINEER))
    return turn_planned


def test_turn_waits_for_all_players_every_turn(processor) -> None:
    """
    A turn is processed when every player has sent orders, and the next turn waits for every player again.
    """
    alice, bob = _Client('alice'), _Client('bob')
    processor.set_player(alice, 0)
    processor.set_player(bob, 1)

    processor.client_turn_ended(alice, _orders(0))
    assert processor.results == []
    processor.client_turn_ended(bob, _orders(1))
    assert sorted(processor.results) == ['alice', 'bob']

    processor.results.clear()
    processor.client_turn_ended(alice, _orders(0))
    assert processor.results == []


def test_orders_of_non_players_are_ignored(processor) -> None:
    """
    Clients without a nation neither give orders nor hold up a turn.
    """
    player, spectator = _Client('player'), _Client('spectator')
    processor.set_player(player, 0)

    processor.client_turn_ended(spectator, _orders(1))
    assert processor.results == []
    processor.client_turn_ended(player, _orders(0))
    assert processor.results == ['player']


def test_new_orders_replace_earlier_ones_of_the_same_turn(processor) -> None:
    """
    Only the last orders of a player in a turn count.
    """
    alice, bob = _Client('alice'), _Client('bob')
    processor.set_player(alice, 0)
    processor.set_player(bob, 1)
    first, second = uuid.uuid4(), uuid.uuid4()

    processor.client_turn_ended(alice, _orders(0, first))
    processor.client_turn_ended(alice, _orders(0, second))
    processor.client_turn_ended(bob, _orders(1))

    workforces = processor.get_scenario().get_nation_asset(0).get_workforces()
    assert second in workforces
    assert first not in workforces


def test_disconnect_of_waited_for_player_processes_the_turn(processor) -> None:
    """
    When the last missing player leaves, the turn is processed for the others.
    """
    alice, bob = _Client('alice'), _Client('bob')
    processor.set_player(alice, 0)
    processor.set_player(bob, 1)

    processor.client_turn_ended(alice, _orders(0))
    processor.remove_client(bob)

    assert processor.results == ['alice']
    assert processor.get_nation(bob) is None


def test_nation_taken_over_by_another_client(processor) -> None:
    """
    A nation has one player; assigning it to another client removes the previous player.
    """
    alice, bob = _Client('alice'), _Client('bob')
    processor.set_player(alice, 0)
    processor.set_player(bob, 0)

    assert processor.get_nation(alice) is None
    assert processor.get_nation(bob) == 0


def test_new_scenario_has_no_players(processor) -> None:
    """
    Loading another game forgets the players and orders of the previous one.
    """
    alice = _Client('alice')
    processor.set_player(alice, 0)

    processor.set_scenario(ServerScenario.from_file(SAVED_GAME))

    assert processor.get_nation(alice) is None
    processor.client_turn_ended(alice, _orders(0))
    assert processor.results == []
