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
Tests standard scenario rule validation and lookups.
"""

import pytest
import pydantic
import server_helpers

from imperialism_remake.base import constants
from imperialism_remake.config import paths
from imperialism_remake.lib.common import json_files
from imperialism_remake.server.models.goods import Goods
from imperialism_remake.server.models.materials import Materials
from imperialism_remake.server.models.raw_resource_type import RawResourceType
from imperialism_remake.server.models.scenario_rules import ScenarioRules
from imperialism_remake.server.models.server_scenario_base import ServerScenarioBase
from imperialism_remake.server.models.technology_type import TechnologyType
from imperialism_remake.server.models.terrain_resource_type import TerrainResourceType
from imperialism_remake.server.models.terrain_type import TerrainType
from imperialism_remake.server.models.workforce_type import WorkforceType
from imperialism_remake.server.server_scenario import ServerScenario


@pytest.fixture
def rules() -> ScenarioRules:
    """
    The standard rules.
    """
    return ScenarioRules.from_file(paths.SCENARIO_RULESET_STANDARD_FILE)


def test_lookup_by_id(rules) -> None:
    """
    Every kind of rules is found by its enum member.
    """
    assert rules.terrain(TerrainType.SEA).name == 'Sea'
    assert rules.terrain_resource(TerrainResourceType.HORSE).raw_resource_type is RawResourceType.MEAT
    assert rules.raw_resource(RawResourceType.COAL).name == 'Coal'
    assert rules.material(Materials.STEEL).name == 'Steel'
    assert rules.good(Goods.ARMAMENTS).name == 'Armaments'
    assert rules.workforce(WorkforceType.ENGINEER).name == 'Engineer'


@pytest.mark.parametrize('lookup, kinds', [('terrain', TerrainType), ('terrain_resource', TerrainResourceType),
                                           ('raw_resource', RawResourceType), ('material', Materials),
                                           ('good', Goods),
                                           # drillers are not implemented yet
                                           ('workforce', set(WorkforceType) - {WorkforceType.DRILLER})])
def test_standard_rules_are_complete(rules, lookup: str, kinds) -> None:
    """
    The standard rules have a record for every member of the enums, except for drillers.
    """
    for kind in kinds:
        assert getattr(rules, lookup)(kind).id is kind


def test_missing_rules_are_an_error(rules) -> None:
    """
    Looking up something without rules fails.
    """
    rules.goods_settings.clear()

    with pytest.raises(KeyError):
        rules.good(Goods.ARMAMENTS)


def test_raw_resource_type_of_tile() -> None:
    """
    A tile yields the raw resource of its terrain resource, a tile without one yields nothing.
    """
    server_scenario = ServerScenario.from_file(server_helpers.SAVED_GAME)
    server_scenario.set_terrain_resource_at(1, 0, 0)
    server_scenario.set_terrain_resource_at(2, 0, TerrainResourceType.HORSE.value)

    assert server_scenario.get_raw_resource_type(0, 1) is None
    assert server_scenario.get_raw_resource_type(0, 2) is RawResourceType.MEAT


def test_standard_starting_technologies(rules) -> None:
    """
    The standard rules start with the basic technologies.
    """
    assert set(rules.starting_technologies) == {
        TechnologyType.ROAD_THROUGH_HILLS,
        TechnologyType.ROAD_THROUGH_PLAINS,
        TechnologyType.PROSPECTOR_WORK_MOUNTAIN,
        TechnologyType.PROSPECTOR_WORK_HILLS,
        TechnologyType.FORESTER_FOREST_LEVEL1,
        TechnologyType.FARMER_ORCHARD_LEVEL1,
        TechnologyType.FARMER_GRAIN_LEVEL1,
        TechnologyType.MINER_MINE_LEVEL1,
        TechnologyType.RANCHER_LIVESTOCK_LEVEL1,
        TechnologyType.RANCHER_WOOL_LEVEL1
    }


def test_standard_starting_workers(rules) -> None:
    """
    The standard rules start with one worker of each type that has rules.
    """
    assert len(rules.starting_workforces) == 6
    assert set(rules.starting_workforces) == {setting.id for setting in rules.workforce_settings}


def test_load_rules_named_by_scenario(rules) -> None:
    """
    A scenario loads the ruleset it names.
    """
    server_scenario = ServerScenario(ServerScenarioBase())
    server_scenario[constants.ScenarioProperty.RULES] = 'standard.rules'

    server_scenario.load_rules()

    assert server_scenario.rules == rules


def test_available_technologies_follow_the_rules() -> None:
    """
    Only the starting technologies of the rules are available.
    """
    server_scenario = ServerScenario.from_file(server_helpers.SAVED_GAME)
    server_scenario.rules.starting_technologies[:] = [TechnologyType.ROAD_THROUGH_SWAMP]

    assert server_scenario.is_technology_available(TechnologyType.ROAD_THROUGH_SWAMP)
    assert not server_scenario.is_technology_available(TechnologyType.ROAD_THROUGH_PLAINS)


def test_unknown_starting_technology_is_rejected() -> None:
    """
    Reject starting technologies that are not members of the enum.
    """
    rules_data = json_files.read_as_json(paths.SCENARIO_RULESET_STANDARD_FILE)
    rules_data['starting_technologies'].append(999)

    with pytest.raises(pydantic.ValidationError):
        ScenarioRules.model_validate(rules_data)


def test_invalid_rule_enum_id_is_rejected() -> None:
    """
    Reject rule records whose IDs are not members of the declared enums.
    """
    rules_data = json_files.read_as_json(paths.SCENARIO_RULESET_STANDARD_FILE)
    rules_data['goods_settings'][0]['id'] = 999

    with pytest.raises(pydantic.ValidationError):
        ScenarioRules.model_validate(rules_data)
