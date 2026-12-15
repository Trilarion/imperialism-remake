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
Tests where the starting workers of the nations are placed.
"""

import uuid

import pytest
import server_helpers

from imperialism_remake.base import constants
from imperialism_remake.server.models.terrain_type import TerrainType
from imperialism_remake.server.models.workforce import Workforce
from imperialism_remake.server.models.workforce_type import WorkforceType
from imperialism_remake.server.server_scenario import ServerScenario

NATION = 6


@pytest.fixture
def scenario() -> ServerScenario:
    """
    A scenario in which no starting workers are placed yet.
    """
    return ServerScenario.from_file(server_helpers.CORE_SCENARIO)


def _town(scenario, nation) -> tuple[int, int]:
    """
    The tile (column, row) of the town of the capital.
    """
    return tuple(scenario.town_location(
        scenario.nation_property(nation, constants.NationProperty.CAPITAL_PROVINCE)))


def _own_tiles(scenario, nation) -> list[tuple[int, int]]:
    """
    The tiles (column, row) of a nation.
    """
    return [tuple(tile) for province in scenario.provinces_of_nation(nation)
            for tile in scenario.province_property(province, constants.ProvinceProperty.TILES)]


def _positions(scenario, nation) -> list[tuple[int, int]]:
    """
    The tiles (column, row) of the workers of a nation.
    """
    positions = [workforce.get_current_position()
                 for workforce in scenario.get_nation_asset(nation).get_workforces().values()]
    return [(column, row) for row, column in positions]


def test_workers_start_on_own_free_land(scenario) -> None:
    """
    The workers of every nation stand on different land tiles of the nation, but not on the town.
    """
    scenario.place_starting_workforces()

    for nation in scenario.nations():
        positions = _positions(scenario, nation)
        assert len(set(positions)) == len(positions) == len(scenario.rules.starting_workforces)
        assert set(positions) <= set(_own_tiles(scenario, nation)) - {_town(scenario, nation)}
        assert all(scenario.is_land_at(*position) for position in positions)


def test_existing_workers_are_kept(scenario) -> None:
    """
    A nation with workers in the scenario gets no others.
    """
    workforce = Workforce(uuid.uuid4(), 13, 29, NATION, WorkforceType.MINER)
    scenario.get_nation_asset(NATION).add_or_update_workforce(workforce)

    scenario.place_starting_workforces()

    assert list(scenario.get_nation_asset(NATION).get_workforces()) == [workforce.get_id()]
    assert len(_positions(scenario, 0)) == 6


def test_nation_with_little_land(scenario) -> None:
    """
    Workers are placed as far as there is land, also if it is across the sea.
    """
    town = _town(scenario, NATION)
    neighbors = [tuple(tile) for tile in scenario.neighbored_tiles(*town)]
    island = next(tile for tile in _own_tiles(scenario, NATION) if tile != town and tile not in neighbors)
    for tile in _own_tiles(scenario, NATION):
        if tile not in (town, island):
            scenario.set_terrain_at(*tile, TerrainType.SEA.value)

    scenario.place_starting_workforces()

    assert _positions(scenario, NATION) == [island]
