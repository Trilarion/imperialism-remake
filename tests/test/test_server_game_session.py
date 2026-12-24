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

from imperialism_remake.config import paths
from imperialism_remake.domain import scenario_files
from imperialism_remake.domain.enums import (
    RawResourceType,
    StructureType,
    TechnologyType,
    TerrainResourceType,
    TerrainType,
    WorkforceAction,
    WorkforceType,
)
from imperialism_remake.domain.orders import TurnPlanned
from imperialism_remake.domain.workforce import Workforce
from imperialism_remake.protocol import identifiers
from imperialism_remake.server.game_session import GameSession

SAVED_GAME = os.path.join(paths.SCENARIO_FOLDER, 'test01.scenario')


class _Client:
    """
    A client that counts the turn results it is sent.
    """

    def __init__(self, name: str) -> None:
        self.client_id = name
        self.results = 0

    def send(self, channel: identifiers.C, action: identifiers.M, content) -> None:
        assert (channel, action) == (identifiers.C.GAME, identifiers.M.GAME_TURN_PROCESS_RESPONSE)
        self.results += 1


@pytest.fixture
def session() -> GameSession:
    """
    A session with a saved game.
    """
    session = GameSession()
    session.set_scenario(scenario_files.load_scenario(SAVED_GAME, paths.SCENARIO_RULESET_FOLDER))
    return session


def _give_province(session, nation, row, column) -> None:
    """
    Give the province of a tile to a nation, so that its workers can go there.
    """
    scenario = session.get_scenario()
    scenario.transfer_province_to_nation(scenario.province_at(column, row), nation)


def test_turn_waits_for_all_players_every_turn(session) -> None:
    """
    A turn is processed when every player has sent orders, and the next turn waits for every player again.
    """
    alice, bob = _Client('alice'), _Client('bob')
    session.set_player(alice, 0)
    session.set_player(bob, 1)

    session.client_turn_ended(alice, TurnPlanned(0))
    assert (alice.results, bob.results) == (0, 0)
    session.client_turn_ended(bob, TurnPlanned(1))
    assert (alice.results, bob.results) == (1, 1)

    session.client_turn_ended(alice, TurnPlanned(0))
    assert (alice.results, bob.results) == (1, 1)


def test_orders_of_non_players_are_ignored(session) -> None:
    """
    Clients without a nation neither give orders nor hold up a turn.
    """
    player, spectator = _Client('player'), _Client('spectator')
    session.set_player(player, 0)

    session.client_turn_ended(spectator, TurnPlanned(1))
    assert player.results == 0
    session.client_turn_ended(player, TurnPlanned(0))
    assert (player.results, spectator.results) == (1, 0)


def test_new_orders_replace_earlier_ones_of_the_same_turn(session) -> None:
    """
    Only the last orders of a player in a turn count.
    """
    alice, bob = _Client('alice'), _Client('bob')
    session.set_player(alice, 0)
    session.set_player(bob, 1)
    worker = Workforce(uuid.uuid4(), 13, 29, 0, WorkforceType.ENGINEER)
    session.get_scenario().get_nation_asset(0).add_or_update_workforce(worker)

    for target in ((13, 28), (14, 29)):
        _give_province(session, 0, *target)
        order = Workforce(worker.get_id(), 13, 29, 0, WorkforceType.ENGINEER)
        order.plan_action(*target, WorkforceAction.MOVE)
        turn_planned = TurnPlanned(0)
        turn_planned.add_workforce(order)
        session.client_turn_ended(alice, turn_planned)
    session.client_turn_ended(bob, TurnPlanned(1))

    workforces = session.get_scenario().get_nation_asset(0).get_workforces()
    assert workforces[worker.get_id()].get_current_position() == (14, 29)


def test_disconnect_of_waited_for_player_processes_the_turn(session) -> None:
    """
    When the last missing player leaves, the turn is processed for the others.
    """
    alice, bob = _Client('alice'), _Client('bob')
    session.set_player(alice, 0)
    session.set_player(bob, 1)

    session.client_turn_ended(alice, TurnPlanned(0))
    session.remove_client(bob)

    assert (alice.results, bob.results) == (1, 0)
    assert session.get_nation(bob) is None


def test_nation_taken_over_by_another_client(session) -> None:
    """
    A nation has one player; assigning it to another client removes the previous player.
    """
    alice, bob = _Client('alice'), _Client('bob')
    session.set_player(alice, 0)
    session.set_player(bob, 0)

    assert session.get_nation(alice) is None
    assert session.get_nation(bob) == 0


def test_new_scenario_has_no_players(session) -> None:
    """
    Loading another game forgets the players and orders of the previous one.
    """
    alice = _Client('alice')
    session.set_player(alice, 0)

    session.set_scenario(scenario_files.load_scenario(SAVED_GAME, paths.SCENARIO_RULESET_FOLDER))

    assert session.get_nation(alice) is None
    session.client_turn_ended(alice, TurnPlanned(0))
    assert alice.results == 0


def _prepare_grain_tile(session, *technologies) -> tuple[int, int]:
    """
    Make a tile of nation 0 a plain with grain and without structures, and set the available technologies.
    """
    row, column = 13, 29
    _give_province(session, 0, row, column)
    scenario = session.get_scenario()
    scenario.set_terrain_at(column, row, TerrainType.PLAIN.value)
    scenario.set_terrain_resource_at(column, row, TerrainResourceType.GRAIN.value)
    scenario.get_structures().clear()
    scenario.rules.starting_technologies[:] = technologies
    return row, column


def _work_orders(session, nation, tile, workforce_type) -> TurnPlanned:
    """
    Add a worker to the state of the server and return orders for it to work on the tile it stands on.
    """
    workforce = Workforce(uuid.uuid4(), *tile, nation, workforce_type)
    session.get_scenario().get_nation_asset(nation).add_or_update_workforce(copy.deepcopy(workforce))
    workforce.plan_action(*tile, WorkforceAction.DUTY_ACTION)
    turn_planned = TurnPlanned(nation)
    turn_planned.add_workforce(workforce)
    return turn_planned


def test_farmers_build_and_upgrade_up_to_the_available_technology(session) -> None:
    """
    Working on a tile builds a structure, then upgrades it as far as the technologies allow.
    """
    tile = _prepare_grain_tile(session, TechnologyType.FARMER_GRAIN_LEVEL1, TechnologyType.FARMER_GRAIN_LEVEL2)
    alice = _Client('alice')
    session.set_player(alice, 0)
    # the worker of the last turn has to leave the tile for the next one
    workforces = session.get_scenario().get_nation_asset(0).get_workforces()

    for level in (1, 2, 2):
        workforces.clear()
        session.client_turn_ended(alice, _work_orders(session, 0, tile, WorkforceType.FARMER))
        structure, = session.get_scenario().get_structures_at(*tile)
        assert structure.get_type() == StructureType.FARM_ELEVATOR
        assert structure.get_raw_resource_type() == RawResourceType.WHEAT
        assert structure.get_level() == level


def test_structure_develops_once_per_turn(session) -> None:
    """
    Workers of two nations on the same tile develop the structure by one level only. Both can work there, because the
    tile changes its owner between their orders.
    """
    tile = _prepare_grain_tile(session, TechnologyType.FARMER_GRAIN_LEVEL1, TechnologyType.FARMER_GRAIN_LEVEL2)
    alice, bob = _Client('alice'), _Client('bob')
    session.set_player(alice, 0)
    session.set_player(bob, 1)

    session.client_turn_ended(alice, _work_orders(session, 0, tile, WorkforceType.FARMER))
    _give_province(session, 1, *tile)
    session.client_turn_ended(bob, _work_orders(session, 1, tile, WorkforceType.FARMER))

    structure, = session.get_scenario().get_structures_at(*tile)
    assert structure.get_level() == 1


def test_only_one_warehouse_per_tile(session) -> None:
    """
    Building a warehouse where one exists changes nothing.
    """
    tile = _prepare_grain_tile(session)
    session.get_scenario().add_road(tile, (tile[0], tile[1] + 1))
    alice = _Client('alice')
    session.set_player(alice, 0)

    for _ in range(2):
        session.get_scenario().get_nation_asset(0).get_workforces().clear()
        session.client_turn_ended(alice, _work_orders(session, 0, tile, WorkforceType.ENGINEER))

    structure, = session.get_scenario().get_structures_at(*tile)
    assert structure.get_type() == StructureType.WAREHOUSE
    assert structure.get_level() == 1


def test_refused_order_has_no_effect(session) -> None:
    """
    Without the technology nothing is built.
    """
    tile = _prepare_grain_tile(session)
    alice = _Client('alice')
    session.set_player(alice, 0)

    session.client_turn_ended(alice, _work_orders(session, 0, tile, WorkforceType.FARMER))

    assert alice.results == 1
    assert session.get_scenario().get_structures_at(*tile) is None


def test_disbanding_pays_only_for_existing_workers(session) -> None:
    """
    A nation gets money for a worker it disbands, but nothing for a worker that the server does not know.
    """
    alice = _Client('alice')
    session.set_player(alice, 0)
    asset = session.get_scenario().get_nation_asset(0)
    workforce = Workforce(uuid.uuid4(), 13, 29, 0, WorkforceType.FARMER)
    disband = copy.deepcopy(workforce)
    disband.plan_action(13, 29, WorkforceAction.DISBAND)
    turn_planned = TurnPlanned(0)
    turn_planned.add_workforce(disband)
    money = asset.get_raw_resources()[RawResourceType.MONEY]

    session.client_turn_ended(alice, turn_planned)
    assert asset.get_raw_resources()[RawResourceType.MONEY] == money

    asset.add_or_update_workforce(workforce)
    session.client_turn_ended(alice, turn_planned)
    assert asset.get_raw_resources()[RawResourceType.MONEY] > money
    assert asset.get_workforces() == {}
