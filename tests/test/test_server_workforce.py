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
Tests which actions the technologies allow workers.
"""

import uuid

import pytest

from imperialism_remake.base import constants
from imperialism_remake.config import paths
from imperialism_remake.server.models.nation_asset import NationAsset
from imperialism_remake.server.models.scenario_rules import ScenarioRules
from imperialism_remake.server.models.server_scenario_base import ServerScenarioBase
from imperialism_remake.server.models.structure import Structure
from imperialism_remake.server.models.structure_type import StructureType
from imperialism_remake.server.models.technology_type import TechnologyType
from imperialism_remake.server.models.terrain_resource_type import TerrainResourceType
from imperialism_remake.server.models.terrain_type import TerrainType
from imperialism_remake.server.models.turn_planned import TurnPlanned
from imperialism_remake.server.models.workforce import Workforce
from imperialism_remake.server.models.workforce_action import WorkforceAction
from imperialism_remake.server.models.workforce_type import WorkforceType
from imperialism_remake.server.server_scenario import ServerScenario
from imperialism_remake.server.workforce.workforce_factory import WorkforceFactory

NATION = 1
OTHER_NATION = 2
PROVINCE = 1


@pytest.mark.parametrize('technology, allowed_resource, refused_resource', [
    (TechnologyType.FARMER_ORCHARD_LEVEL1, TerrainResourceType.ORCHARD, TerrainResourceType.GRAIN),
    (TechnologyType.FARMER_GRAIN_LEVEL1, TerrainResourceType.GRAIN, TerrainResourceType.ORCHARD)])
def test_farmer_needs_the_technology_of_the_resource(technology, allowed_resource, refused_resource) -> None:
    """
    A farmer can build on orchards and grain only with the technology for that resource.
    """
    scenario_base = ServerScenarioBase()
    scenario_base.rules = ScenarioRules.from_file(paths.SCENARIO_RULESET_STANDARD_FILE)
    scenario_base.rules.starting_technologies[:] = [technology]
    scenario_base.nations[NATION] = {constants.NationProperty.ASSETS: NationAsset(NATION),
                                     constants.NationProperty.PROVINCES: [PROVINCE]}
    scenario_base.provinces[PROVINCE] = {constants.ProvinceProperty.NATION: NATION,
                                         constants.ProvinceProperty.TILES: [[0, 0], [1, 0], [2, 0]]}
    server_scenario = ServerScenario(scenario_base)
    server_scenario.create_empty_map(3, 1)
    for column, resource in ((1, allowed_resource), (2, refused_resource)):
        server_scenario.set_terrain_at(column, 0, TerrainType.PLAIN.value)
        server_scenario.set_terrain_resource_at(column, 0, resource.value)
    farmer = WorkforceFactory.create_new_workforce(server_scenario, TurnPlanned(NATION),
                                                   Workforce(uuid.uuid4(), 0, 0, NATION, WorkforceType.FARMER))

    assert farmer.is_action_allowed(0, 1, WorkforceAction.DUTY_ACTION)
    assert not farmer.is_action_allowed(0, 2, WorkforceAction.DUTY_ACTION)


@pytest.fixture
def warehouse_scenario() -> ServerScenario:
    """
    A 3 x 1 map of plains with a road from (0, 0) to (0, 1). It is one province of the nation with a town at (0, 0), but
    not the capital.
    """
    scenario_base = ServerScenarioBase()
    scenario_base.rules = ScenarioRules.from_file(paths.SCENARIO_RULESET_STANDARD_FILE)
    server_scenario = ServerScenario(scenario_base)
    server_scenario.create_empty_map(3, 1)
    for column in range(3):
        server_scenario.set_terrain_at(column, 0, TerrainType.PLAIN.value)
    server_scenario.add_road((0, 0), (0, 1))
    scenario_base.provinces[PROVINCE] = {constants.ProvinceProperty.NATION: NATION,
                                         constants.ProvinceProperty.TILES: [[0, 0], [1, 0], [2, 0]],
                                         constants.ProvinceProperty.TOWN_LOCATION: [0, 0]}
    for nation, provinces in ((NATION, [PROVINCE]), (OTHER_NATION, [])):
        scenario_base.nations[nation] = {constants.NationProperty.ASSETS: NationAsset(nation),
                                         constants.NationProperty.PROVINCES: provinces}
    return server_scenario


def _can_build_warehouse(server_scenario, row, column) -> bool:
    """
    Return whether an engineer can work on the tile it stands on.
    """
    engineer = WorkforceFactory.create_new_workforce(server_scenario, TurnPlanned(NATION),
                                                     Workforce(uuid.uuid4(), row, column, NATION,
                                                               WorkforceType.ENGINEER))
    return engineer.is_action_allowed(row, column, WorkforceAction.DUTY_ACTION)


def test_warehouse_needs_a_road(warehouse_scenario) -> None:
    """
    An engineer can build a warehouse at both ends of a road, but not without a road.
    """
    assert _can_build_warehouse(warehouse_scenario, 0, 0)
    assert _can_build_warehouse(warehouse_scenario, 0, 1)
    assert not _can_build_warehouse(warehouse_scenario, 0, 2)


@pytest.mark.parametrize('structure_type, allowed', [
    (StructureType.WAREHOUSE, False),
    (StructureType.FARM_ELEVATOR, True)])
def test_only_another_warehouse_prevents_a_warehouse(warehouse_scenario, structure_type, allowed) -> None:
    """
    A tile can have only one warehouse, but a warehouse and a resource development.
    """
    warehouse_scenario.add_structure(0, 1, Structure(uuid.uuid4(), 0, 1, structure_type, None, 1))

    assert _can_build_warehouse(warehouse_scenario, 0, 1) == allowed


@pytest.mark.parametrize('nation', [NATION, OTHER_NATION])
def test_no_warehouse_on_a_capital(warehouse_scenario, nation) -> None:
    """
    The capital of any nation does not get a warehouse, the tile next to it can.
    """
    warehouse_scenario.set_nation_property(nation, constants.NationProperty.CAPITAL_PROVINCE, PROVINCE)

    assert not _can_build_warehouse(warehouse_scenario, 0, 0)
    assert _can_build_warehouse(warehouse_scenario, 0, 1)
