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
Tests a complete turn of several nations, without players and connections.
"""

import uuid

import pytest
import server_helpers

from imperialism_remake.config import paths
from imperialism_remake.domain import scenario_files
from imperialism_remake.domain.enums import (
    Materials,
    ProspectorResourceState,
    RawResourceType,
    StructureType,
    TerrainResourceType,
    TerrainType,
    WorkforceAction,
    WorkforceType,
)
from imperialism_remake.domain.orders import TurnPlanned
from imperialism_remake.domain.scenario import Scenario
from imperialism_remake.domain.workforce import Workforce
from imperialism_remake.server.turn_processing.turn_engine import TurnEngine


@pytest.fixture
def scenario() -> Scenario:
    """
    The core scenario, which has no workers, roads and structures.
    """
    return scenario_files.load_scenario(server_helpers.CORE_SCENARIO, paths.SCENARIO_RULESET_FOLDER)


def _order(scenario: Scenario, orders: TurnPlanned, kind: WorkforceType, tile, target,
           action: WorkforceAction) -> uuid.UUID:
    """
    Give a nation a worker on a tile and order it to do something.
    """
    workforce = Workforce(uuid.uuid4(), *tile, orders.get_nation(), kind)
    scenario.get_nation_asset(orders.get_nation()).add_or_update_workforce(workforce)
    order = Workforce(workforce.get_id(), *tile, orders.get_nation(), kind)
    order.plan_action(*target, action)
    orders.add_workforce(order)
    return workforce.get_id()


def _land_next_to_capital(scenario: Scenario, nation: int) -> list[tuple[int, int]]:
    """
    The own land tiles (row, column) next to the capital of a nation.
    """
    column, row = scenario.get_capital_position(nation)
    own_tiles = scenario.tiles_of_nation(nation)
    return [(r, c) for c, r in scenario.neighbored_tiles(column, row)
            if (c, r) in own_tiles and scenario.is_land_at(c, r)]


def test_complete_turn_of_two_nations(scenario) -> None:
    """
    All orders of both nations are carried out in one turn, a new structure delivers more only from the next turn on.
    """
    first, second = [nation for nation in scenario.nations() if len(_land_next_to_capital(scenario, nation)) >= 3][:2]
    farm, forest, start = _land_next_to_capital(scenario, first)[:3]
    mountain, road_start, disbanded = _land_next_to_capital(scenario, second)[:3]
    capital_column, capital_row = scenario.get_capital_position(second)
    for (row, column), resource in ((farm, TerrainResourceType.GRAIN), (forest, TerrainResourceType.FOREST)):
        scenario.set_terrain_resource_at(column, row, resource.value)
    scenario.set_terrain_at(mountain[1], mountain[0], TerrainType.MOUNTAINS.value)
    scenario.set_terrain_resource_at(mountain[1], mountain[0], TerrainResourceType.COAL.value)

    orders = {nation: TurnPlanned(nation) for nation in (first, second)}
    duty = WorkforceAction.DUTY_ACTION
    farmer = _order(scenario, orders[first], WorkforceType.FARMER, start, farm, duty)
    sleeper = _order(scenario, orders[first], WorkforceType.FORESTER, start, start, WorkforceAction.SLEEP)
    _order(scenario, orders[first], WorkforceType.FORESTER, start, forest, duty)
    _order(scenario, orders[second], WorkforceType.PROSPECTOR, mountain, mountain, duty)
    engineer = _order(scenario, orders[second], WorkforceType.ENGINEER, road_start, (capital_row, capital_column), duty)
    leaving = _order(scenario, orders[second], WorkforceType.MINER, disbanded, disbanded, WorkforceAction.DISBAND)
    assets = {nation: scenario.get_nation_asset(nation) for nation in (first, second)}
    before = {nation: (dict(asset.get_raw_resources()), dict(asset.get_materials()))
              for nation, asset in assets.items()}

    engine = TurnEngine(scenario)
    engine.process_turn(orders)

    assert scenario.get_structures_at(*farm)[0].get_type() == StructureType.FARM_ELEVATOR
    assert scenario.get_structures_at(*forest)[0].get_type() == StructureType.LOGGING
    workers = assets[first].get_workforces()
    assert workers[farmer].get_current_position() == farm
    assert workers[farmer].get_action() != duty
    assert workers[sleeper].get_action() == WorkforceAction.SLEEP

    assert scenario.has_road(road_start, (capital_row, capital_column))
    assert assets[second].get_workforces()[engineer].get_current_position() == (capital_row, capital_column)
    assert leaving not in assets[second].get_workforces()
    assert assets[second].get_raw_resources()[RawResourceType.MONEY] == before[second][0][RawResourceType.MONEY] + 500
    assert assets[second].get_materials()[Materials.PAPER] == before[second][1][Materials.PAPER] + 2
    assert scenario.get_nation_prospector_resource_state(second, *mountain) == {
        TerrainResourceType.COAL.value: ProspectorResourceState.REVEALED}
    # only the nation of the prospector knows
    assert TerrainResourceType.COAL.value not in scenario.get_nation_prospector_resource_state(first, *mountain)

    wheat = [before[first][0][RawResourceType.WHEAT], assets[first].get_raw_resources()[RawResourceType.WHEAT]]
    for _ in range(2):
        engine.process_turn({nation: TurnPlanned(nation) for nation in (first, second)})
        wheat.append(assets[first].get_raw_resources()[RawResourceType.WHEAT])
    assert wheat[2] - wheat[1] > wheat[1] - wheat[0]
    assert wheat[3] - wheat[2] == wheat[2] - wheat[1]
