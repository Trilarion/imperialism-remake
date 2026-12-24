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
Tests road sections of a server scenario.
"""

import collections
import os
import uuid

import pytest

from imperialism_remake.base import constants
from imperialism_remake.config import paths
from imperialism_remake.server.models.raw_resource_type import RawResourceType
from imperialism_remake.server.models.scenario_rules import ScenarioRules
from imperialism_remake.server.models.server_scenario_base import ServerScenarioBase
from imperialism_remake.server.models.structure import Structure
from imperialism_remake.server.models.structure_type import StructureType
from imperialism_remake.server.models.terrain_resource_type import TerrainResourceType
from imperialism_remake.server.models.terrain_type import TerrainType
from imperialism_remake.server.server_scenario import ServerScenario
from imperialism_remake.server.turn_processing.resource_calculator import ResourceCalculator


@pytest.fixture
def server_scenario() -> ServerScenario:
    """
    An empty 10 x 10 scenario.
    """
    server_scenario = ServerScenario(ServerScenarioBase())
    server_scenario.create_empty_map(10, 10)
    return server_scenario


def _own_tiles_east_of_capital(server_scenario, nation) -> None:
    """
    Add the tiles of the capital's row up to 8 columns east of it to the capital province.
    """
    column, row = server_scenario.get_capital_position(nation)
    province = server_scenario.nation_property(nation, constants.NationProperty.CAPITAL_PROVINCE)
    for offset in range(1, 9):
        server_scenario.change_province_map_tile(province, [column + offset, row])


def _produced(server_scenario, nation) -> dict:
    """
    Calculate the raw resources a nation gets in a turn.
    """
    calculator = ResourceCalculator(server_scenario, nation, server_scenario.get_roads(),
                                    server_scenario.get_structures())
    calculator.calculate()
    amounts = collections.defaultdict(int)
    calculator.update_raw_resources(amounts)
    return amounts


def test_roads_are_stored_as_tuples(server_scenario) -> None:
    """
    Lists (as the editor passes them) and tuples (as the turn processing passes them) are stored alike.
    """
    server_scenario.add_road([1, 2], [1, 3])
    server_scenario.add_road((2, 2), (1, 2))

    assert server_scenario.get_roads() == [((1, 2), (1, 3)), ((2, 2), (1, 2))]


def test_duplicate_road_is_skipped_in_both_directions(server_scenario) -> None:
    """
    A section that exists already, in either direction and as list or tuple, is not added again.
    """
    server_scenario.add_road((1, 2), (1, 3))
    server_scenario.add_road([1, 2], [1, 3])
    server_scenario.add_road([1, 3], [1, 2])

    assert server_scenario.get_roads() == [((1, 2), (1, 3))]


def test_remove_road_in_both_directions(server_scenario) -> None:
    """
    A section is removed whichever direction is given, and only once.
    """
    server_scenario.add_road((1, 2), (1, 3))
    server_scenario.add_road((1, 3), (2, 3))

    assert server_scenario.remove_road([1, 3], [1, 2])
    assert not server_scenario.remove_road((1, 2), (1, 3))
    assert server_scenario.get_roads() == [((1, 3), (2, 3))]


def test_has_road_in_both_directions(server_scenario) -> None:
    """
    A section connects its tiles in both directions, as list or tuple, and no other tiles.
    """
    server_scenario.add_road((1, 2), (1, 3))

    assert server_scenario.has_road((1, 2), (1, 3))
    assert server_scenario.has_road([1, 3], [1, 2])
    assert not server_scenario.has_road((1, 2), (2, 2))


def test_is_on_road(server_scenario) -> None:
    """
    Both ends of a section are on the road, other tiles are not.
    """
    server_scenario.add_road([1, 2], [1, 3])

    assert server_scenario.is_on_road(1, 2)
    assert server_scenario.is_on_road(1, 3)
    assert not server_scenario.is_on_road(2, 1)


def test_resource_calculation_with_editor_roads() -> None:
    """
    Roads added like the editor does (lists) can be used by the resource calculation, which uses tiles as keys.
    """
    server_scenario = ServerScenario.from_file(os.path.join(paths.SCENARIO_FOLDER, 'test01.scenario'))
    nation = server_scenario[constants.ScenarioProperty.PLAYER_NATION]
    column, row = server_scenario.get_capital_position(nation)
    server_scenario.add_road([row, column], [row, column + 1])

    calculator = ResourceCalculator(server_scenario, nation, server_scenario.get_roads(),
                                    server_scenario.get_structures())
    calculator.calculate()


def test_warehouse_and_farm_on_the_same_tile() -> None:
    """
    The farm delivers even if the warehouse was built first on its tile, and surrounding resources count only once.
    """
    server_scenario = ServerScenario.from_file(os.path.join(paths.SCENARIO_FOLDER, 'test01.scenario'))
    nation = server_scenario[constants.ScenarioProperty.PLAYER_NATION]
    column, row = server_scenario.get_capital_position(nation)
    server_scenario.get_roads().clear()
    server_scenario.get_structures().clear()
    _own_tiles_east_of_capital(server_scenario, nation)
    tile = (row, column + 3)
    server_scenario.add_road((row, column), tile)

    server_scenario.add_structure(*tile, Structure(uuid.uuid4(), *tile, StructureType.WAREHOUSE, None, 1))
    without_farm = _produced(server_scenario, nation)
    server_scenario.add_structure(*tile, Structure(uuid.uuid4(), *tile, StructureType.FARM_ELEVATOR,
                                                   RawResourceType.WHEAT, 3))
    with_farm = _produced(server_scenario, nation)

    without_farm[RawResourceType.WHEAT] += 1
    assert with_farm == without_farm


@pytest.mark.parametrize('roads, warehouses, grain', [
    (((0, 4),), (4,), 5),
    (((0, 4), (4, 7)), (4,), 5),
    (((4, 0), (4, 7)), (4,), 5),
    (((0, 4), (4, 6)), (4, 6), 5),
    (((0, 2),), (2,), 1)],
    ids=['end of road', 'middle of road', 'middle of road, built outwards', 'between two warehouses',
         'between warehouse and capital'])
def test_resource_tile_delivers_once(roads, warehouses, grain) -> None:
    """
    A resource tile delivers once, whatever the direction of the roads and however many warehouses reach it. Positions
    are columns relative to the capital.
    """
    server_scenario = ServerScenario.from_file(os.path.join(paths.SCENARIO_FOLDER, 'test01.scenario'))
    nation = server_scenario[constants.ScenarioProperty.PLAYER_NATION]
    capital_column, row = server_scenario.get_capital_position(nation)
    server_scenario.get_roads().clear()
    server_scenario.get_structures().clear()
    _own_tiles_east_of_capital(server_scenario, nation)
    for tile_column in range(server_scenario[constants.ScenarioProperty.MAP_COLUMNS]):
        for tile_row in range(server_scenario[constants.ScenarioProperty.MAP_ROWS]):
            server_scenario.set_terrain_resource_at(tile_column, tile_row, 0)
    server_scenario.set_terrain_resource_at(capital_column + grain, row, TerrainResourceType.GRAIN.value)
    for start, stop in roads:
        server_scenario.add_road((row, capital_column + start), (row, capital_column + stop))
    for warehouse in warehouses:
        column = capital_column + warehouse
        server_scenario.add_structure(row, column,
                                      Structure(uuid.uuid4(), row, column, StructureType.WAREHOUSE, None, 1))

    assert _produced(server_scenario, nation) == {RawResourceType.WHEAT: 1}


@pytest.fixture
def border_scenario() -> ServerScenario:
    """
    Two nations on a 10 x 1 map. Nation 1 owns the columns 0 to 4 with its capital at 0, nation 2 the others with its
    capital at 9. Both have a warehouse at the border, at 4 and 5, connected to their capitals.
    """
    scenario_base = ServerScenarioBase()
    scenario_base.rules = ScenarioRules.from_file(paths.SCENARIO_RULESET_STANDARD_FILE)
    for nation, columns, town in ((1, range(5), 0), (2, range(5, 10), 9)):
        scenario_base.provinces[nation] = {constants.ProvinceProperty.NATION: nation,
                                           constants.ProvinceProperty.TILES: [[column, 0] for column in columns],
                                           constants.ProvinceProperty.TOWN_LOCATION: [town, 0]}
        scenario_base.nations[nation] = {constants.NationProperty.PROVINCES: [nation],
                                         constants.NationProperty.CAPITAL_PROVINCE: nation}
    scenario = ServerScenario(scenario_base)
    scenario.create_empty_map(10, 1)
    for column in range(10):
        scenario.set_terrain_at(column, 0, TerrainType.PLAIN.value)
        scenario.set_terrain_resource_at(column, 0, 0)
    scenario.add_road((0, 0), (0, 4))
    scenario.add_road((0, 9), (0, 5))
    for column in (4, 5):
        _add_structure(scenario, column, StructureType.WAREHOUSE, None)
    return scenario


def _add_structure(scenario, column, structure_type, raw_resource_type) -> None:
    """
    Add a structure to the only row of the border scenario.
    """
    scenario.add_structure(0, column, Structure(uuid.uuid4(), 0, column, structure_type, raw_resource_type, 3))


def test_border_tiles_deliver_to_their_owner_only(border_scenario) -> None:
    """
    A warehouse does not collect the resource and the farm of a neighboring foreign tile.
    """
    border_scenario.set_terrain_resource_at(5, 0, TerrainResourceType.GRAIN.value)
    _add_structure(border_scenario, 5, StructureType.FARM_ELEVATOR, RawResourceType.WHEAT)

    assert _produced(border_scenario, 1) == {}
    assert _produced(border_scenario, 2) == {RawResourceType.WHEAT: 2}


def test_capital_does_not_collect_foreign_tiles(border_scenario) -> None:
    """
    A capital at the border only collects the tiles of its nation.
    """
    border_scenario.get_structures().clear()
    border_scenario.set_town(1, 4, 0)
    for column in (3, 5):
        border_scenario.set_terrain_resource_at(column, 0, TerrainResourceType.GRAIN.value)

    assert _produced(border_scenario, 1) == {RawResourceType.WHEAT: 1}


@pytest.mark.parametrize('terrain, resource, expected', [
    (TerrainType.SEA, TerrainResourceType.FISH, {RawResourceType.FISH: 1}),
    (TerrainType.SEA, TerrainResourceType.GRAIN, {}),
    (TerrainType.PLAIN, TerrainResourceType.FISH, {})])
def test_only_fish_is_collected_from_unowned_sea(border_scenario, terrain, resource, expected) -> None:
    """
    Fishing grounds need no owner, but other resources at sea and unowned land deliver nothing.
    """
    border_scenario.remove_province_map_tile(2, [5, 0])
    border_scenario.set_terrain_at(5, 0, terrain.value)
    border_scenario.set_terrain_resource_at(5, 0, resource.value)

    assert _produced(border_scenario, 1) == expected


def test_roads_across_a_border_do_not_connect(border_scenario) -> None:
    """
    A road to foreign land gives no access to the network there, nor to own land behind it.
    """
    border_scenario.change_province_map_tile(1, [7, 0])
    _add_structure(border_scenario, 7, StructureType.WAREHOUSE, None)
    for column in (6, 7):
        border_scenario.set_terrain_resource_at(column, 0, TerrainResourceType.GRAIN.value)
    border_scenario.add_road((0, 4), (0, 5))
    border_scenario.add_road((0, 5), (0, 7))

    assert _produced(border_scenario, 1) == {}
    assert _produced(border_scenario, 2) == {RawResourceType.WHEAT: 1}
