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
Tests which orders of a client the server accepts.
"""

import uuid

import pytest

from imperialism_remake.base import constants
from imperialism_remake.config import paths
from imperialism_remake.server.models.scenario_rules import ScenarioRules
from imperialism_remake.server.models.server_scenario_base import ServerScenarioBase
from imperialism_remake.server.models.technology_type import TechnologyType
from imperialism_remake.server.models.terrain_resource_type import TerrainResourceType
from imperialism_remake.server.models.terrain_type import TerrainType
from imperialism_remake.server.models.turn_planned import TurnPlanned
from imperialism_remake.server.models.workforce import Workforce
from imperialism_remake.server.models.workforce_action import WorkforceAction
from imperialism_remake.server.models.workforce_type import WorkforceType
from imperialism_remake.server.server_scenario import ServerScenario
from imperialism_remake.server.turn_processing.order_validator import validate_orders
from imperialism_remake.server.workforce.workforce_factory import WorkforceFactory

NATION = 1
OTHER_NATION = 2


@pytest.fixture
def scenario() -> ServerScenario:
    """
    Two nations on a 5 x 2 map: plains, but sea at (1, 4), and no technologies. The first nation owns all tiles.
    """
    scenario_base = ServerScenarioBase()
    scenario_base.rules = ScenarioRules.from_file(paths.SCENARIO_RULESET_STANDARD_FILE)
    scenario_base.rules.starting_technologies.clear()
    scenario_base.nations[NATION] = {constants.NationProperty.PROVINCES: []}
    scenario_base.nations[OTHER_NATION] = {constants.NationProperty.PROVINCES: []}
    scenario = ServerScenario(scenario_base)
    scenario.create_empty_map(5, 2)
    for row in range(2):
        for column in range(5):
            if (row, column) != (1, 4):
                scenario.set_terrain_at(column, row, TerrainType.PLAIN.value)
    _give_tiles(scenario, NATION, *((row, column) for row in range(2) for column in range(5)))
    return scenario


def _give_tiles(scenario, nation, *tiles) -> None:
    """
    Move tiles (row, column) to a new province of a nation, or of no nation if it is None.
    """
    province = scenario.add_province()
    if nation is not None:
        scenario.transfer_province_to_nation(province, nation)
    for row, column in tiles:
        scenario.change_province_map_tile(province, [column, row])


def _add_worker(scenario, row, column, workforce_type=WorkforceType.FARMER, nation=NATION) -> uuid.UUID:
    """
    Add a worker to the server state of a nation.
    """
    workforce = Workforce(uuid.uuid4(), row, column, nation, workforce_type)
    scenario.get_nation_asset(nation).add_or_update_workforce(workforce)
    return workforce.get_id()


def _order(worker_id, position, target, action, workforce_type=WorkforceType.FARMER) -> Workforce:
    """
    An order as a client sends it.
    """
    workforce = Workforce(worker_id, *position, NATION, workforce_type)
    workforce.plan_action(*target, action)
    return workforce


def _validate(scenario, *orders) -> dict:
    """
    Validate orders and return the action and target of each remaining worker.
    """
    turn_planned = TurnPlanned(NATION)
    for order in orders:
        turn_planned.add_workforce(order)
    workforces = validate_orders(scenario, turn_planned).get_workforces()
    return {key: (workforce.get_action(), workforce.get_new_position()) for key, workforce in workforces.items()}


def test_work_needs_the_technology(scenario) -> None:
    """
    A worker can only work if the technology is available.
    """
    scenario.set_terrain_resource_at(1, 0, TerrainResourceType.GRAIN.value)
    worker = _add_worker(scenario, 0, 0)
    order = _order(worker, (0, 0), (0, 1), WorkforceAction.DUTY_ACTION)

    assert _validate(scenario, order) == {worker: (WorkforceAction.STAND, (0, 0))}
    scenario.rules.starting_technologies.append(TechnologyType.FARMER_GRAIN_LEVEL1)
    assert _validate(scenario, order) == {worker: (WorkforceAction.DUTY_ACTION, (0, 1))}


def test_type_and_position_are_those_of_the_server(scenario) -> None:
    """
    A client cannot change the type or the current position of a worker.
    """
    worker = _add_worker(scenario, 0, 0)
    turn_planned = TurnPlanned(NATION)
    turn_planned.add_workforce(_order(worker, (1, 2), (1, 3), WorkforceAction.MOVE, WorkforceType.ENGINEER))

    workforce = validate_orders(scenario, turn_planned).get_workforces()[worker]

    assert workforce.get_type() == WorkforceType.FARMER
    assert workforce.get_current_position() == (0, 0)
    assert workforce.get_new_position() == (1, 3)


@pytest.mark.parametrize('target', [(-1, 0), (0, -1), (0, 5), (2, 0), (1, 4)])
@pytest.mark.parametrize('action', [WorkforceAction.MOVE, WorkforceAction.DUTY_ACTION])
def test_targets_must_be_land_on_the_map(scenario, target, action) -> None:
    """
    Workers cannot go to the sea or leave the map.
    """
    worker = _add_worker(scenario, 0, 0, WorkforceType.ENGINEER)

    assert _validate(scenario, _order(worker, (0, 0), target, action)) == {worker: (WorkforceAction.STAND, (0, 0))}


@pytest.mark.parametrize('owner', [OTHER_NATION, None])
@pytest.mark.parametrize('action', [WorkforceAction.MOVE, WorkforceAction.DUTY_ACTION])
def test_targets_must_be_own_land(scenario, owner, action) -> None:
    """
    Workers cannot move to or work on land of other nations or of nobody.
    """
    scenario.rules.starting_technologies.append(TechnologyType.FARMER_GRAIN_LEVEL1)
    for column in (1, 2):
        scenario.set_terrain_resource_at(column, 0, TerrainResourceType.GRAIN.value)
    _give_tiles(scenario, owner, (0, 1))
    worker = _add_worker(scenario, 0, 0)

    assert _validate(scenario, _order(worker, (0, 0), (0, 1), action)) == {worker: (WorkforceAction.STAND, (0, 0))}
    assert _validate(scenario, _order(worker, (0, 0), (0, 2), action)) == {worker: (action, (0, 2))}


def test_worker_on_foreign_land_can_leave(scenario) -> None:
    """
    A worker that is already on foreign land cannot work there, but it can rest, be disbanded and return.
    """
    scenario.rules.starting_technologies.append(TechnologyType.FARMER_GRAIN_LEVEL1)
    scenario.set_terrain_resource_at(0, 0, TerrainResourceType.GRAIN.value)
    _give_tiles(scenario, OTHER_NATION, (0, 0))
    worker = _add_worker(scenario, 0, 0)

    assert _validate(scenario, _order(worker, (0, 0), (0, 0), WorkforceAction.DUTY_ACTION)) == {
        worker: (WorkforceAction.STAND, (0, 0))}
    for action in (WorkforceAction.SLEEP, WorkforceAction.DONE, WorkforceAction.DISBAND):
        assert _validate(scenario, _order(worker, (0, 0), (0, 0), action)) == {worker: (action, (0, 0))}
    assert _validate(scenario, _order(worker, (0, 0), (0, 1), WorkforceAction.MOVE)) == {
        worker: (WorkforceAction.MOVE, (0, 1))}


def test_client_can_wake_a_worker_on_foreign_land(scenario) -> None:
    """
    Selecting a sleeping worker wakes it, wherever it is.
    """
    _give_tiles(scenario, OTHER_NATION, (0, 0))
    sleeping = _order(uuid.uuid4(), (0, 0), (0, 0), WorkforceAction.SLEEP)
    worker = WorkforceFactory.create_new_workforce(scenario, TurnPlanned(NATION), sleeping)

    worker.plan_action(0, 0, WorkforceAction.STAND)

    assert worker.get_action() == WorkforceAction.STAND


@pytest.mark.parametrize('foreign_tile', [(0, 0), (0, 1)])
def test_roads_need_own_land_at_both_ends(scenario, foreign_tile) -> None:
    """
    An engineer can only build a road between two tiles of its nation.
    """
    scenario.rules.starting_technologies.append(TechnologyType.ROAD_THROUGH_PLAINS)
    worker = _add_worker(scenario, 0, 0, WorkforceType.ENGINEER)
    order = _order(worker, (0, 0), (0, 1), WorkforceAction.DUTY_ACTION)

    assert _validate(scenario, order) == {worker: (WorkforceAction.DUTY_ACTION, (0, 1))}
    _give_tiles(scenario, OTHER_NATION, foreign_tile)
    assert _validate(scenario, order) == {worker: (WorkforceAction.STAND, (0, 0))}


@pytest.mark.parametrize('action, target, accepted', [
    (WorkforceAction.SLEEP, (0, 0), True),
    (WorkforceAction.DONE, (0, 0), True),
    (WorkforceAction.DISBAND, (0, 0), True),
    (WorkforceAction.SLEEP, (0, 1), False),
    (WorkforceAction.STAND, (0, 1), False),
    (WorkforceAction.EDITOR, (0, 0), False)])
def test_actions_without_a_target(scenario, action, target, accepted) -> None:
    """
    These actions do not move the worker, and the action of the editor is not part of the game.
    """
    worker = _add_worker(scenario, 0, 0)

    expected = action if accepted else WorkforceAction.STAND
    assert _validate(scenario, _order(worker, (0, 0), target, action)) == {worker: (expected, (0, 0))}


def test_workers_cannot_share_a_tile(scenario) -> None:
    """
    Of two workers with the same target at least one stays, and nobody moves to a worker without orders.
    """
    first, second = _add_worker(scenario, 0, 0), _add_worker(scenario, 0, 1)
    _add_worker(scenario, 1, 0)

    targets = [target for _, target in _validate(
        scenario, _order(first, (0, 0), (0, 3), WorkforceAction.MOVE),
        _order(second, (0, 1), (0, 3), WorkforceAction.MOVE)).values()]
    assert len(set(targets)) == 2
    assert _validate(scenario, _order(first, (0, 0), (1, 0), WorkforceAction.MOVE)) == {
        first: (WorkforceAction.STAND, (0, 0))}


def test_worker_can_follow_another_one(scenario) -> None:
    """
    A worker can move to a tile another one leaves, whatever the order of the workers, but not if the other one has to
    stay.
    """
    first, second = _add_worker(scenario, 0, 0), _add_worker(scenario, 0, 1)
    follow = _order(first, (0, 0), (0, 1), WorkforceAction.MOVE)
    leave = _order(second, (0, 1), (0, 2), WorkforceAction.MOVE)
    leave_to_sea = _order(second, (0, 1), (1, 4), WorkforceAction.MOVE)

    for orders in ((follow, leave), (leave, follow)):
        assert _validate(scenario, *orders) == {first: (WorkforceAction.MOVE, (0, 1)),
                                                second: (WorkforceAction.MOVE, (0, 2))}
    for orders in ((follow, leave_to_sea), (leave_to_sea, follow)):
        assert _validate(scenario, *orders) == {first: (WorkforceAction.STAND, (0, 0)),
                                                second: (WorkforceAction.STAND, (0, 1))}


def test_prospecting_does_not_reveal_hidden_oil(scenario) -> None:
    """
    The client cannot see hidden oil and allows prospecting there, so the server has to do so as well.
    """
    scenario.rules.starting_technologies.append(TechnologyType.PROSPECTOR_WORK_HILLS)
    scenario.set_terrain_at(1, 0, TerrainType.HILLS.value)
    scenario.set_terrain_resource_at(1, 0, TerrainResourceType.OIL.value)
    worker = _add_worker(scenario, 0, 0, WorkforceType.PROSPECTOR)

    assert _validate(scenario, _order(worker, (0, 0), (0, 1), WorkforceAction.DUTY_ACTION)) == {
        worker: (WorkforceAction.DUTY_ACTION, (0, 1))}


def test_unknown_workers(scenario) -> None:
    """
    Workers that the server does not know and workers of other nations are refused.
    """
    unknown = uuid.uuid4()
    foreign = _add_worker(scenario, 0, 3, nation=OTHER_NATION)

    assert _validate(scenario, _order(unknown, (0, 0), (0, 0), WorkforceAction.STAND),
                     _order(foreign, (0, 3), (0, 3), WorkforceAction.STAND)) == {}
