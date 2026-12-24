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
Tests adding, removing and transferring provinces and nations of a scenario.
"""

import pytest
import server_helpers

from imperialism_remake.config import paths
from imperialism_remake.domain import scenario_archive, scenario_files
from imperialism_remake.domain.enums import TerrainType
from imperialism_remake.domain.scenario import Scenario
from imperialism_remake.domain.scenario_archive import NationRecord, PropertiesRecord, ProvinceRecord
from imperialism_remake.domain.scenario_data import DEFAULT_NATION_COLOR, ScenarioData


@pytest.fixture
def scenario() -> Scenario:
    """
    A scenario with two nations (0, 1) and three provinces: 0 (the capital) and 1 belong to nation 0, 2 to nation 1.
    """
    scenario = Scenario(ScenarioData())
    for _ in range(2):
        scenario.add_nation()
    for nation in (0, 0, 1):
        scenario.transfer_province_to_nation(scenario.add_province(), nation)
    scenario.nation(0).capital_province = 0
    return scenario


def test_ids_start_at_zero(scenario) -> None:
    """
    Ids of a new scenario are consecutive and start at zero.
    """
    assert list(scenario.nations()) == [0, 1]
    assert list(scenario.provinces()) == [0, 1, 2]


def test_add_province_after_removal_keeps_existing_provinces(scenario) -> None:
    """
    A province added after another one was removed does not replace an existing province.
    """
    scenario.province(2).name = 'Crete'
    scenario.remove_province(0)

    assert scenario.add_province() == 3
    assert list(scenario.provinces()) == [1, 2, 3]
    assert scenario.province(2).name == 'Crete'
    assert list(scenario.provinces_of_nation(1)) == [2]


def test_add_nation_after_removal_keeps_existing_nations(scenario) -> None:
    """
    A nation added after another one was removed does not replace an existing nation.
    """
    scenario.remove_nation(0)

    assert scenario.add_nation() == 2
    assert list(scenario.nations()) == [1, 2]
    assert list(scenario.provinces_of_nation(1)) == [2]


def test_remove_player_nation(scenario) -> None:
    """
    Removing the nation of the player leaves no player nation, also not for a new nation that gets the same id. Removing
    another nation keeps it.
    """
    scenario.set_player_nation(1)

    scenario.remove_nation(0)
    assert scenario.get_player_nation() == 1

    scenario.remove_nation(1)
    assert scenario.get_player_nation() is None
    assert scenario.add_nation() == 0
    assert scenario.get_player_nation() is None


def test_unknown_player_nation_in_file_is_ignored(tmp_path) -> None:
    """
    A file that names a player nation it does not contain is loaded without a player nation.
    """
    file_name = str(tmp_path / 'removed.scenario')
    archive = scenario_archive.ScenarioArchive.read(server_helpers.SAVED_GAME)
    archive.properties.player_nation = 99
    archive.write(file_name)

    assert scenario_files.load_scenario(file_name, paths.SCENARIO_RULESET_FOLDER).get_player_nation() is None


def test_remove_province_without_nation(scenario) -> None:
    """
    Provinces without a nation can be removed.
    """
    new_province = scenario.add_province()
    assert scenario.province(new_province).nation is None

    scenario.remove_province(new_province)

    assert list(scenario.provinces()) == [0, 1, 2]


def test_unknown_province_is_an_error(scenario) -> None:
    """
    There is no province with an unknown id, but asking for its nation or town is allowed.
    """
    with pytest.raises(RuntimeError, match='Unknown province 9'):
        scenario.province(9)
    assert scenario.nation_of_province(9) is None
    assert scenario.town_location(9) is None


def test_mistyped_province_attribute_is_an_error(scenario) -> None:
    """
    Provinces have only the attributes of their class.
    """
    with pytest.raises(AttributeError):
        scenario.province(0).town = [0, 0]


def test_default_province_name_is_not_stored(scenario) -> None:
    """
    A province without a name has a default name, which is not written to files and is there again after reading them.
    """
    scenario.province(1).name = 'Crete'

    records = [ProvinceRecord.from_runtime(province, scenario.province(province)) for province in (0, 1)]

    assert scenario.province(0).name == 'Province 0'
    assert [record.name for record in records] == [None, 'Crete']
    assert [record.to_runtime().name for record in records] == ['Province 0', 'Crete']


def test_capital_without_town_has_no_position(scenario) -> None:
    """
    The error names the reason.
    """
    with pytest.raises(RuntimeError, match='capital of nation 0 has no town'):
        scenario.get_capital_position(0)


def test_remove_province_removes_references(scenario) -> None:
    """
    The nation of a removed province neither lists it nor has it as its capital; other nations are not changed.
    """
    scenario.nation(1).capital_province = 2
    scenario.remove_province(0)

    nations = scenario.get_scenario_base().nations
    assert nations[0].provinces == [1]
    assert nations[0].capital_province is None
    assert nations[1].provinces == [2]
    assert nations[1].capital_province == 2


def test_remove_other_province_keeps_capital(scenario) -> None:
    """
    Removing a province that is not the capital keeps the capital.
    """
    scenario.remove_province(1)

    assert scenario.nation(0).capital_province == 0


def test_transfer_province_moves_it(scenario) -> None:
    """
    A transferred province belongs only to its new nation and is no longer the capital of the previous one.
    """
    scenario.transfer_province_to_nation(0, 1)

    assert scenario.provinces_of_nation(0) == [1]
    assert scenario.provinces_of_nation(1) == [2, 0]
    assert scenario.province(0).nation == 1
    assert scenario.nation(0).capital_province is None


def test_transfer_province_to_its_own_nation_changes_nothing(scenario) -> None:
    """
    A province transferred to the nation it belongs to is not listed twice and stays the capital.
    """
    scenario.transfer_province_to_nation(0, 0)

    assert scenario.provinces_of_nation(0) == [0, 1]
    assert scenario.nation(0).capital_province == 0


@pytest.mark.parametrize('province, nation', [(0, 9), (9, 1)])
def test_transfer_with_unknown_id_changes_nothing(scenario, province, nation) -> None:
    """
    Transferring an unknown province or to an unknown nation is an error and leaves the nations as they were.
    """
    with pytest.raises(RuntimeError):
        scenario.transfer_province_to_nation(province, nation)

    assert scenario.provinces_of_nation(0) == [0, 1]
    assert scenario.provinces_of_nation(1) == [2]


def test_nation_defaults_are_not_stored(scenario) -> None:
    """
    A new nation has default values, which are not written to files and are there again after reading them.
    """
    nation = scenario.nation(1)
    assert (nation.name, nation.color, nation.description) == ('Nation 1', DEFAULT_NATION_COLOR, '')
    assert nation.capital_province is None

    record = NationRecord.from_runtime(1, nation)

    assert record == NationRecord(id=1, provinces=[2])
    assert record.to_runtime() == nation


def test_unknown_nation_is_an_error(scenario) -> None:
    """
    There is no nation with an unknown id.
    """
    with pytest.raises(RuntimeError, match='Unknown nation 9'):
        scenario.nation(9)


def test_mistyped_nation_attribute_is_an_error(scenario) -> None:
    """
    Nations have only the attributes of their class.
    """
    with pytest.raises(AttributeError):
        scenario.nation(0).colour = '#ff0000'


def test_capital_position_without_capital(scenario) -> None:
    """
    The error names the reason.
    """
    with pytest.raises(RuntimeError, match='Nation 1 has no capital'):
        scenario.get_capital_position(1)


def test_absent_scenario_properties_have_defaults(scenario) -> None:
    """
    A new scenario has default properties, which are not written to files and are there again after reading them.
    """
    properties = scenario.properties
    assert (properties.title, properties.description, properties.game_year_range) == (None, '', (1814, 1914))
    assert (properties.player_nation, properties.starting_workforces_placed) == (None, False)

    record = PropertiesRecord.from_runtime(properties)

    assert record == PropertiesRecord(map_columns=0, map_rows=0, rivers=[])
    assert record.to_runtime() == properties


def test_new_scenario_has_empty_maps() -> None:
    """
    Before a map is created there are no roads and structures, also not on a tile.
    """
    scenario = Scenario(ScenarioData())

    assert scenario.get_roads() == []
    assert scenario.get_structures() == {}
    assert scenario.get_structures_at(0, 0) is None


def test_mistyped_map_is_an_error(scenario) -> None:
    """
    The maps have only the attributes of their class.
    """
    with pytest.raises(AttributeError):
        scenario.get_scenario_base().maps.road = []


def test_mistyped_property_is_an_error(scenario) -> None:
    """
    The properties have only the attributes of their class.
    """
    with pytest.raises(AttributeError):
        scenario.properties.titel = 'Europe'


def test_nations_without_capital(scenario) -> None:
    """
    A nation needs a capital and the capital needs a town.
    """
    assert scenario.nations_without_capital() == [0, 1]

    scenario.province(0).town_location = [0, 0]
    assert scenario.nations_without_capital() == [1]
    with pytest.raises(ValueError, match=r'Nation 1 \(1\)'):
        scenario.check_capitals()

    scenario.province(2).town_location = [1, 0]
    scenario.nation(1).capital_province = 2
    assert scenario.nations_without_capital() == []
    scenario.check_capitals()


@pytest.fixture
def map_scenario(scenario) -> Scenario:
    """
    The scenario with a 3 x 4 land map, except for a sea tile at (2, 0). Province 0 has the tiles (0, 0), (1, 0) and
    (2, 0) and its town at (0, 0), province 1 has the tile (0, 1).
    """
    scenario.create_empty_map(3, 4)
    for row in range(4):
        for column in range(3):
            scenario.set_terrain_at(column, row, TerrainType.PLAIN)
    scenario.set_terrain_at(2, 0, TerrainType.SEA)
    for province, tile in ((0, [0, 0]), (0, [1, 0]), (0, [2, 0]), (1, [0, 1])):
        scenario.change_province_map_tile(province, tile)
    scenario.set_town(0, 0, 0)
    return scenario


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
