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

import copy
import os
import uuid

import pytest

from imperialism_remake.base import constants
from imperialism_remake.server.models.raw_resource_type import RawResourceType
from imperialism_remake.server.models.structure_type import StructureType
from imperialism_remake.server.models.technology_type import TechnologyType
from imperialism_remake.server.models.terrain_resource_type import TerrainResourceType
from imperialism_remake.server.models.terrain_type import TerrainType
from imperialism_remake.server.models.turn_planned import TurnPlanned
from imperialism_remake.server.models.workforce import Workforce
from imperialism_remake.server.models.workforce_action import WorkforceAction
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


def _give_province(processor, nation, row, column) -> None:
    """
    Give the province of a tile to a nation, so that its workers can go there.
    """
    scenario = processor.get_scenario()
    scenario.transfer_province_to_nation(scenario.province_at(column, row), nation)


def test_turn_waits_for_all_players_every_turn(processor) -> None:
    """
    A turn is processed when every player has sent orders, and the next turn waits for every player again.
    """
    alice, bob = _Client('alice'), _Client('bob')
    processor.set_player(alice, 0)
    processor.set_player(bob, 1)

    processor.client_turn_ended(alice, TurnPlanned(0))
    assert processor.results == []
    processor.client_turn_ended(bob, TurnPlanned(1))
    assert sorted(processor.results) == ['alice', 'bob']

    processor.results.clear()
    processor.client_turn_ended(alice, TurnPlanned(0))
    assert processor.results == []


def test_orders_of_non_players_are_ignored(processor) -> None:
    """
    Clients without a nation neither give orders nor hold up a turn.
    """
    player, spectator = _Client('player'), _Client('spectator')
    processor.set_player(player, 0)

    processor.client_turn_ended(spectator, TurnPlanned(1))
    assert processor.results == []
    processor.client_turn_ended(player, TurnPlanned(0))
    assert processor.results == ['player']


def test_new_orders_replace_earlier_ones_of_the_same_turn(processor) -> None:
    """
    Only the last orders of a player in a turn count.
    """
    alice, bob = _Client('alice'), _Client('bob')
    processor.set_player(alice, 0)
    processor.set_player(bob, 1)
    worker = Workforce(uuid.uuid4(), 13, 29, 0, WorkforceType.ENGINEER)
    processor.get_scenario().get_nation_asset(0).add_or_update_workforce(worker)

    for target in ((13, 28), (14, 29)):
        _give_province(processor, 0, *target)
        order = Workforce(worker.get_id(), 13, 29, 0, WorkforceType.ENGINEER)
        order.plan_action(*target, WorkforceAction.MOVE)
        turn_planned = TurnPlanned(0)
        turn_planned.add_workforce(order)
        processor.client_turn_ended(alice, turn_planned)
    processor.client_turn_ended(bob, TurnPlanned(1))

    workforces = processor.get_scenario().get_nation_asset(0).get_workforces()
    assert workforces[worker.get_id()].get_current_position() == (14, 29)


def test_disconnect_of_waited_for_player_processes_the_turn(processor) -> None:
    """
    When the last missing player leaves, the turn is processed for the others.
    """
    alice, bob = _Client('alice'), _Client('bob')
    processor.set_player(alice, 0)
    processor.set_player(bob, 1)

    processor.client_turn_ended(alice, TurnPlanned(0))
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
    processor.client_turn_ended(alice, TurnPlanned(0))
    assert processor.results == []


def _prepare_grain_tile(processor, *technologies) -> tuple[int, int]:
    """
    Make a tile of nation 0 a plain with grain and without structures, and set the available technologies.
    """
    row, column = 13, 29
    _give_province(processor, 0, row, column)
    scenario = processor.get_scenario()
    scenario.set_terrain_at(column, row, TerrainType.PLAIN.value)
    scenario.set_terrain_resource_at(column, row, TerrainResourceType.GRAIN.value)
    scenario.get_structures().clear()
    scenario.rules.starting_technologies[:] = technologies
    return row, column


def _work_orders(processor, nation, tile, workforce_type) -> TurnPlanned:
    """
    Add a worker to the state of the server and return orders for it to work on the tile it stands on.
    """
    workforce = Workforce(uuid.uuid4(), *tile, nation, workforce_type)
    processor.get_scenario().get_nation_asset(nation).add_or_update_workforce(copy.deepcopy(workforce))
    workforce.plan_action(*tile, WorkforceAction.DUTY_ACTION)
    turn_planned = TurnPlanned(nation)
    turn_planned.add_workforce(workforce)
    return turn_planned


def test_farmers_build_and_upgrade_up_to_the_available_technology(processor) -> None:
    """
    Working on a tile builds a structure, then upgrades it as far as the technologies allow.
    """
    tile = _prepare_grain_tile(processor, TechnologyType.FARMER_GRAIN_LEVEL1, TechnologyType.FARMER_GRAIN_LEVEL2)
    alice = _Client('alice')
    processor.set_player(alice, 0)
    # the worker of the last turn has to leave the tile for the next one
    workforces = processor.get_scenario().get_nation_asset(0).get_workforces()

    for level in (1, 2, 2):
        workforces.clear()
        processor.client_turn_ended(alice, _work_orders(processor, 0, tile, WorkforceType.FARMER))
        structure, = processor.get_scenario().get_structures_at(*tile)
        assert structure.get_type() == StructureType.FARM_ELEVATOR
        assert structure.get_raw_resource_type() == RawResourceType.WHEAT
        assert structure.get_level() == level


def test_structure_develops_once_per_turn(processor) -> None:
    """
    Workers of two nations on the same tile develop the structure by one level only. Both can work there, because the
    tile changes its owner between their orders.
    """
    tile = _prepare_grain_tile(processor, TechnologyType.FARMER_GRAIN_LEVEL1, TechnologyType.FARMER_GRAIN_LEVEL2)
    alice, bob = _Client('alice'), _Client('bob')
    processor.set_player(alice, 0)
    processor.set_player(bob, 1)

    processor.client_turn_ended(alice, _work_orders(processor, 0, tile, WorkforceType.FARMER))
    _give_province(processor, 1, *tile)
    processor.client_turn_ended(bob, _work_orders(processor, 1, tile, WorkforceType.FARMER))

    structure, = processor.get_scenario().get_structures_at(*tile)
    assert structure.get_level() == 1


def test_only_one_warehouse_per_tile(processor) -> None:
    """
    Building a warehouse where one exists changes nothing.
    """
    tile = _prepare_grain_tile(processor)
    processor.get_scenario().add_road(tile, (tile[0], tile[1] + 1))
    alice = _Client('alice')
    processor.set_player(alice, 0)

    for _ in range(2):
        processor.get_scenario().get_nation_asset(0).get_workforces().clear()
        processor.client_turn_ended(alice, _work_orders(processor, 0, tile, WorkforceType.ENGINEER))

    structure, = processor.get_scenario().get_structures_at(*tile)
    assert structure.get_type() == StructureType.WAREHOUSE
    assert structure.get_level() == 1


def test_refused_order_has_no_effect(processor) -> None:
    """
    Without the technology nothing is built.
    """
    tile = _prepare_grain_tile(processor)
    alice = _Client('alice')
    processor.set_player(alice, 0)

    processor.client_turn_ended(alice, _work_orders(processor, 0, tile, WorkforceType.FARMER))

    assert processor.results == ['alice']
    assert processor.get_scenario().get_structures_at(*tile) is None


def test_disbanding_pays_only_for_existing_workers(processor) -> None:
    """
    A nation gets money for a worker it disbands, but nothing for a worker that the server does not know.
    """
    alice = _Client('alice')
    processor.set_player(alice, 0)
    asset = processor.get_scenario().get_nation_asset(0)
    workforce = Workforce(uuid.uuid4(), 13, 29, 0, WorkforceType.FARMER)
    disband = copy.deepcopy(workforce)
    disband.plan_action(13, 29, WorkforceAction.DISBAND)
    turn_planned = TurnPlanned(0)
    turn_planned.add_workforce(disband)
    money = asset.get_raw_resources()[RawResourceType.MONEY]

    processor.client_turn_ended(alice, turn_planned)
    assert asset.get_raw_resources()[RawResourceType.MONEY] == money

    asset.add_or_update_workforce(workforce)
    processor.client_turn_ended(alice, turn_planned)
    assert asset.get_raw_resources()[RawResourceType.MONEY] > money
    assert asset.get_workforces() == {}
