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
Tests the rules for changing the map of a scenario by hand.
"""

import pytest

from imperialism_remake.domain import editing
from imperialism_remake.domain.enums import TerrainResourceType, TerrainType
from imperialism_remake.domain.scenario import Scenario
from imperialism_remake.domain.scenario_data import ScenarioData

SEA, PLAIN = TerrainType.SEA.value, TerrainType.PLAIN.value
FISH = TerrainResourceType.FISH.value


@pytest.fixture
def scenario() -> Scenario:
    """
    A map of 5 x 3 tiles. The first three columns are land, the others sea.
    """
    scenario = Scenario(ScenarioData())
    scenario.create_empty_map(5, 3)
    for column in range(5):
        for row in range(3):
            scenario.set_terrain_at(column, row, PLAIN if column < 3 else SEA)
    return scenario


def test_sea_does_not_belong_to_a_province(scenario) -> None:
    """
    A tile that becomes sea leaves its province, which also loses its town there. Other terrain changes nothing.
    """
    province = scenario.add_province()
    for column in (0, 1):
        scenario.change_province_map_tile(province, [column, 0])
    scenario.set_town(province, 1, 0)

    editing.set_terrain(scenario, 1, 0, TerrainType.HILLS.value)
    assert scenario.province_at(1, 0) == province
    assert scenario.town_location(province) == [1, 0]

    editing.set_terrain(scenario, 1, 0, SEA)
    assert scenario.terrain_at(1, 0) == SEA
    assert scenario.province_at(1, 0) is None
    assert scenario.town_location(province) is None
    assert scenario.province_at(0, 0) == province


def test_fish_is_only_at_sea(scenario) -> None:
    """
    Fish can be added and removed at sea only and does not stay when the tile becomes land. Other resources stay.
    """
    editing.set_fish(scenario, 4, 1, True)
    assert editing.has_fish(scenario, 4, 1)
    editing.set_terrain(scenario, 4, 1, SEA)
    assert editing.has_fish(scenario, 4, 1)
    editing.set_terrain(scenario, 4, 1, PLAIN)
    assert scenario.terrain_resource_at(4, 1) == 0

    editing.set_fish(scenario, 3, 1, True)
    editing.set_fish(scenario, 3, 1, False)
    assert not editing.has_fish(scenario, 3, 1)

    with pytest.raises(ValueError):
        editing.set_fish(scenario, 0, 0, True)
    editing.set_resource(scenario, 0, 0, TerrainResourceType.GRAIN.value)
    editing.set_terrain(scenario, 0, 0, TerrainType.HILLS.value)
    assert scenario.terrain_resource_at(0, 0) == TerrainResourceType.GRAIN.value


@pytest.mark.parametrize('resource', [resource for resource in TerrainResourceType if resource.value != FISH])
def test_resource_brings_its_terrain(scenario, resource) -> None:
    """
    Every resource except fish can be set on land, and the tile gets a terrain other than sea.
    """
    editing.set_resource(scenario, 1, 1, resource.value)

    assert scenario.terrain_resource_at(1, 1) == resource.value
    assert scenario.terrain_at(1, 1) == editing.TERRAIN_OF_RESOURCE[resource].value != SEA


@pytest.mark.parametrize('resource', [FISH, 0, 999])
def test_refused_resource_changes_nothing(scenario, resource) -> None:
    """
    Fish and unknown resources are refused.
    """
    with pytest.raises(ValueError):
        editing.set_resource(scenario, 1, 1, resource)

    assert (scenario.terrain_at(1, 1), scenario.terrain_resource_at(1, 1)) == (PLAIN, 0)


def test_river_grows_and_shrinks_at_its_first_tile(scenario) -> None:
    """
    A river starts next to the sea, is extended to neighbors of its first tile and removed from there.
    """
    assert editing.can_start_river(scenario, 2, 1)
    assert not editing.can_start_river(scenario, 0, 1)
    assert editing.river_to_extend(scenario, 1, 1) is None

    editing.start_river(scenario, 2, 1)
    river, = scenario.get_rivers()
    first, mouth = river['tiles']
    assert first == [2, 1]
    assert mouth in scenario.neighbored_tiles(2, 1)
    assert not scenario.is_land_at(*mouth)
    assert not editing.can_start_river(scenario, 2, 1)

    assert editing.river_to_extend(scenario, 1, 1) is river
    assert editing.river_to_extend(scenario, 2, 1) is None
    editing.extend_river(river, 1, 1)
    assert river['tiles'] == [[1, 1], [2, 1], mouth]
    assert editing.river_starting_at(scenario, 1, 1) is river
    assert editing.river_starting_at(scenario, 2, 1) is None

    editing.shorten_river(river)
    assert river['tiles'] == [[2, 1], mouth]
    editing.shorten_river(river)
    assert river['tiles'] == []
    assert editing.can_start_river(scenario, 2, 1)


def test_roads_connect_to_roads_and_towns(scenario) -> None:
    """
    A road can be connected to tiles with a road or a town, not to other tiles.
    """
    province = scenario.add_province()
    for column in (0, 1):
        scenario.change_province_map_tile(province, [column, 0])
    scenario.set_town(province, 0, 0)
    scenario.add_road((2, 0), (2, 1))

    connectable = [(column, row) for column in range(5) for row in range(3)
                   if editing.can_connect_road(scenario, column, row)]
    assert connectable == [(0, 0), (0, 2), (1, 2)]
