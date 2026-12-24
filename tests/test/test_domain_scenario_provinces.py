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
Tests adding, removing and transferring provinces and nations of a server scenario.
"""

import pytest
import server_helpers

from imperialism_remake.config import paths
from imperialism_remake.domain import scenario_archive
from imperialism_remake.domain.enums import NationProperty, ProvinceProperty, ScenarioProperty
from imperialism_remake.domain.scenario import DEFAULT_NATION_COLOR, ServerScenario
from imperialism_remake.domain.scenario_data import ServerScenarioBase


@pytest.fixture
def server_scenario() -> ServerScenario:
    """
    A scenario with two nations (0, 1) and three provinces: 0 (the capital) and 1 belong to nation 0, 2 to nation 1.
    """
    server_scenario = ServerScenario(ServerScenarioBase())
    for _ in range(2):
        server_scenario.add_nation()
    for nation in (0, 0, 1):
        server_scenario.transfer_province_to_nation(server_scenario.add_province(), nation)
    server_scenario.set_nation_property(0, NationProperty.CAPITAL_PROVINCE, 0)
    return server_scenario


def test_ids_start_at_zero(server_scenario) -> None:
    """
    Ids of a new scenario are consecutive and start at zero.
    """
    assert list(server_scenario.nations()) == [0, 1]
    assert list(server_scenario.provinces()) == [0, 1, 2]


def test_add_province_after_removal_keeps_existing_provinces(server_scenario) -> None:
    """
    A province added after another one was removed does not replace an existing province.
    """
    server_scenario.set_province_property(2, ProvinceProperty.NAME, 'Crete')
    server_scenario.remove_province(0)

    assert server_scenario.add_province() == 3
    assert list(server_scenario.provinces()) == [1, 2, 3]
    assert server_scenario.province_property(2, ProvinceProperty.NAME) == 'Crete'
    assert list(server_scenario.provinces_of_nation(1)) == [2]


def test_add_nation_after_removal_keeps_existing_nations(server_scenario) -> None:
    """
    A nation added after another one was removed does not replace an existing nation.
    """
    server_scenario.remove_nation(0)

    assert server_scenario.add_nation() == 2
    assert list(server_scenario.nations()) == [1, 2]
    assert list(server_scenario.provinces_of_nation(1)) == [2]


def test_remove_player_nation(server_scenario) -> None:
    """
    Removing the nation of the player leaves no player nation, also not for a new nation that gets the same id. Removing
    another nation keeps it.
    """
    server_scenario.set_player_nation(1)

    server_scenario.remove_nation(0)
    assert server_scenario.get_player_nation() == 1

    server_scenario.remove_nation(1)
    assert server_scenario.get_player_nation() is None
    assert server_scenario.add_nation() == 0
    assert server_scenario.get_player_nation() is None


def test_unknown_player_nation_in_file_is_ignored(tmp_path) -> None:
    """
    A file that names a player nation it does not contain is loaded without a player nation.
    """
    file_name = str(tmp_path / 'removed.scenario')
    archive = scenario_archive.ScenarioArchive.read(server_helpers.SAVED_GAME)
    archive.properties.player_nation = 99
    archive.write(file_name)

    assert ServerScenario.from_file(file_name, paths.SCENARIO_RULESET_FOLDER).get_player_nation() is None


def test_remove_province_without_nation(server_scenario) -> None:
    """
    Provinces without a nation can be removed, whether the property is None or, as after loading, absent.
    """
    new_province = server_scenario.add_province()
    server_scenario.remove_province(new_province)

    del server_scenario.get_scenario_base().provinces[1][ProvinceProperty.NATION]
    server_scenario.get_scenario_base().nations[0][NationProperty.PROVINCES].remove(1)
    server_scenario.remove_province(1)

    assert list(server_scenario.provinces()) == [0, 2]


def test_remove_province_removes_references(server_scenario) -> None:
    """
    The nation of a removed province neither lists it nor has it as its capital; other nations are not changed.
    """
    server_scenario.set_nation_property(1, NationProperty.CAPITAL_PROVINCE, 2)
    server_scenario.remove_province(0)

    nations = server_scenario.get_scenario_base().nations
    assert nations[0][NationProperty.PROVINCES] == [1]
    assert NationProperty.CAPITAL_PROVINCE not in nations[0]
    assert nations[1][NationProperty.PROVINCES] == [2]
    assert nations[1][NationProperty.CAPITAL_PROVINCE] == 2


def test_remove_other_province_keeps_capital(server_scenario) -> None:
    """
    Removing a province that is not the capital keeps the capital.
    """
    server_scenario.remove_province(1)

    assert server_scenario.nation_property(0, NationProperty.CAPITAL_PROVINCE) == 0


def test_transfer_province_moves_it(server_scenario) -> None:
    """
    A transferred province belongs only to its new nation and is no longer the capital of the previous one.
    """
    server_scenario.transfer_province_to_nation(0, 1)

    assert server_scenario.provinces_of_nation(0) == [1]
    assert server_scenario.provinces_of_nation(1) == [2, 0]
    assert server_scenario.province_property(0, ProvinceProperty.NATION) == 1
    assert NationProperty.CAPITAL_PROVINCE not in server_scenario.get_scenario_base().nations[0]


def test_transfer_province_to_its_own_nation_changes_nothing(server_scenario) -> None:
    """
    A province transferred to the nation it belongs to is not listed twice and stays the capital.
    """
    server_scenario.transfer_province_to_nation(0, 0)

    assert server_scenario.provinces_of_nation(0) == [0, 1]
    assert server_scenario.nation_property(0, NationProperty.CAPITAL_PROVINCE) == 0


@pytest.mark.parametrize('province, nation', [(0, 9), (9, 1)])
def test_transfer_with_unknown_id_changes_nothing(server_scenario, province, nation) -> None:
    """
    Transferring an unknown province or to an unknown nation is an error and leaves the nations as they were.
    """
    with pytest.raises(RuntimeError):
        server_scenario.transfer_province_to_nation(province, nation)

    assert server_scenario.provinces_of_nation(0) == [0, 1]
    assert server_scenario.provinces_of_nation(1) == [2]


@pytest.mark.parametrize('key, default', [(NationProperty.COLOR, DEFAULT_NATION_COLOR),
                                          (NationProperty.NAME, 'Nation 1'),
                                          (NationProperty.DESCRIPTION, ''),
                                          (NationProperty.CAPITAL_PROVINCE, None)])
def test_absent_nation_property_has_default(server_scenario, key, default) -> None:
    """
    Absent nation properties have defaults, which are not stored.
    """
    assert server_scenario.nation_property(1, key) == default
    assert key not in server_scenario.get_scenario_base().nations[1]


def test_absent_provinces_raise(server_scenario) -> None:
    """
    A nation without a list of provinces is an error, there is no default.
    """
    del server_scenario.get_scenario_base().nations[1][NationProperty.PROVINCES]

    with pytest.raises(RuntimeError):
        server_scenario.nation_property(1, NationProperty.PROVINCES)


def test_capital_position_without_capital(server_scenario) -> None:
    """
    The error names the reason.
    """
    with pytest.raises(RuntimeError, match='Nation 1 has no capital'):
        server_scenario.get_capital_position(1)


def test_absent_scenario_properties_have_defaults(server_scenario) -> None:
    """
    A new scenario has an empty description and default game years, which are not stored. A missing title is an error.
    """
    assert server_scenario[ScenarioProperty.DESCRIPTION] == ''
    assert server_scenario[ScenarioProperty.GAME_YEAR_RANGE] == (1814, 1914)
    properties = server_scenario.get_scenario_base().properties
    assert not {ScenarioProperty.DESCRIPTION, ScenarioProperty.GAME_YEAR_RANGE} & set(properties)
    with pytest.raises(RuntimeError):
        server_scenario[ScenarioProperty.TITLE]


def test_nations_without_capital(server_scenario) -> None:
    """
    A nation needs a capital and the capital needs a town.
    """
    assert server_scenario.nations_without_capital() == [0, 1]

    server_scenario.set_province_property(0, ProvinceProperty.TOWN_LOCATION, [0, 0])
    assert server_scenario.nations_without_capital() == [1]
    with pytest.raises(ValueError, match=r'Nation 1 \(1\)'):
        server_scenario.check_capitals()

    server_scenario.set_province_property(2, ProvinceProperty.TOWN_LOCATION, [1, 0])
    server_scenario.set_nation_property(1, NationProperty.CAPITAL_PROVINCE, 2)
    assert server_scenario.nations_without_capital() == []
    server_scenario.check_capitals()


@pytest.fixture
def map_scenario(server_scenario) -> ServerScenario:
    """
    The scenario with a 3 x 4 land map, except for a sea tile at (2, 0). Province 0 has the tiles (0, 0), (1, 0) and
    (2, 0) and its town at (0, 0), province 1 has the tile (0, 1).
    """
    server_scenario.create_empty_map(3, 4)
    for row in range(4):
        for column in range(3):
            server_scenario.set_terrain_at(column, row, 1)
    server_scenario.set_terrain_at(2, 0, 0)
    for province, tile in ((0, [0, 0]), (0, [1, 0]), (0, [2, 0]), (1, [0, 1])):
        server_scenario.change_province_map_tile(province, tile)
    server_scenario.set_town(0, 0, 0)
    return server_scenario


def test_set_town(map_scenario) -> None:
    """
    A province has one town, on one of its own land tiles.
    """
    map_scenario.set_town(0, 1, 0)
    assert map_scenario.town_location(0) == [1, 0]

    for column, row in ((2, 0), (0, 1), (2, 3)):
        with pytest.raises(ValueError):
            map_scenario.set_town(0, column, row)
    with pytest.raises(RuntimeError):
        map_scenario.set_town(99, 0, 0)
    assert map_scenario.town_location(0) == [1, 0]


def test_town_is_lost_with_its_tile(map_scenario) -> None:
    """
    A province loses its town only if the tile of the town moves to another province.
    """
    map_scenario.change_province_map_tile(1, [1, 0])
    map_scenario.change_province_map_tile(0, [0, 0])
    assert map_scenario.town_location(0) == [0, 0]
    assert 0 not in map_scenario.nations_without_capital()

    map_scenario.change_province_map_tile(1, [0, 0])
    assert map_scenario.town_location(0) is None
    assert map_scenario.town_location(1) is None
    assert 0 in map_scenario.nations_without_capital()


def test_neighbored_tiles_are_inside_the_map(map_scenario) -> None:
    """
    Tiles at the edge have fewer neighbors, tiles inside have six, and neighbors are mutual.
    """
    neighbors = {(column, row): {tuple(tile) for tile in map_scenario.neighbored_tiles(column, row)}
                 for row in range(4) for column in range(3)}

    assert neighbors[0, 0] == {(1, 0), (0, 1)}
    assert neighbors[2, 3] == {(1, 3), (2, 2)}
    assert neighbors[1, 1] == {(0, 1), (1, 0), (2, 0), (2, 1), (2, 2), (1, 2)}
    for tile, tiles in neighbors.items():
        assert all(tile in neighbors[neighbor] for neighbor in tiles)
