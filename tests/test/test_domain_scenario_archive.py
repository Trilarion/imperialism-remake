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
Tests reading and writing scenario archives.
"""

import json
import os
import uuid
import zipfile

import pydantic
import pytest

from imperialism_remake.config import paths
from imperialism_remake.domain import enums, scenario_archive, scenario_files, structure as structure_module
from imperialism_remake.domain.enums import TerrainResourceType
from imperialism_remake.domain.scenario import Scenario
from imperialism_remake.lib.common import zip_archives
from imperialism_remake.server import server_lobby

CORE_SCENARIO = os.path.join(paths.CORE_SCENARIO_FOLDER, 'Europe1814.scenario')
#: saved game with structures and workforces
SAVED_GAME = os.path.join(paths.SCENARIO_FOLDER, 'test01.scenario')


def _content(server_scenario: Scenario) -> scenario_archive.ScenarioArchive:
    """
    The archive content of a loaded scenario, for comparisons.
    """
    return scenario_files.to_archive(server_scenario)


def test_core_scenario_loads() -> None:
    """
    The core scenario loads with its properties, provinces and nations.
    """
    server_scenario = scenario_files.load_scenario(CORE_SCENARIO, paths.SCENARIO_RULESET_FOLDER)

    assert server_scenario[enums.ScenarioProperty.TITLE] == 'Europe 1814'
    assert server_scenario[enums.ScenarioProperty.MAP_COLUMNS] == 100
    assert server_scenario[enums.ScenarioProperty.MAP_ROWS] == 60
    assert server_scenario[enums.ScenarioProperty.GAME_YEAR_RANGE] == (1814, 1914)
    assert len(list(server_scenario.provinces())) == 213
    assert len(list(server_scenario.nations())) == 23
    assert server_scenario.get_roads() == []
    assert server_scenario.get_structures() == {}


def test_fish_of_core_scenario_is_collectable_but_not_at_capitals() -> None:
    """
    Fish is only on sea tiles next to land, so that it can be collected, and not next to a capital, which would deliver
    it without any work.
    """
    server_scenario = scenario_files.load_scenario(CORE_SCENARIO, paths.SCENARIO_RULESET_FOLDER)
    columns = server_scenario[enums.ScenarioProperty.MAP_COLUMNS]
    rows = server_scenario[enums.ScenarioProperty.MAP_ROWS]
    fishing_grounds = [(column, row) for column in range(columns) for row in range(rows) if
                       server_scenario.terrain_resource_at(column, row) == TerrainResourceType.FISH.value]

    assert fishing_grounds
    for column, row in fishing_grounds:
        neighbors = server_scenario.neighbored_tiles(column, row)
        assert not server_scenario.is_land_at(column, row)
        assert any(server_scenario.is_land_at(*neighbor) for neighbor in neighbors)
        assert not any(server_scenario.is_capital_at(neighbor[1], neighbor[0]) for neighbor in neighbors)


@pytest.mark.parametrize('name, capital', [('Spain', 'Madrid'), ('Switzerland', 'Bern'), ('BeNeLux', 'Holland'),
                                           ('Lower Saxony', 'Hamburg'), ('Denmark', 'Copenhagen')])
def test_nations_of_core_scenario_have_matching_capitals(name, capital) -> None:
    """
    The name and the description of a nation belong to the country that its capital province is in.
    """
    server_scenario = scenario_files.load_scenario(CORE_SCENARIO, paths.SCENARIO_RULESET_FOLDER)
    nation = next(nation for nation in server_scenario.nations() if
                  server_scenario.nation_property(nation, enums.NationProperty.NAME) == name)
    province = server_scenario.nation_property(nation, enums.NationProperty.CAPITAL_PROVINCE)

    assert server_scenario.nation_property(nation, enums.NationProperty.DESCRIPTION) == name
    assert server_scenario.province_property(province, enums.ProvinceProperty.NAME) == capital


def test_archive_members_are_json() -> None:
    """
    All members of a scenario archive are JSON, the properties carry the format version.
    """
    with zipfile.ZipFile(CORE_SCENARIO) as archive:
        members = {name: json.loads(archive.read(name).decode('utf-8')) for name in archive.namelist()}

    assert set(members) == {scenario_archive.SCENARIO_FILE_PROPERTIES, scenario_archive.SCENARIO_FILE_MAPS,
                            scenario_archive.SCENARIO_FILE_PROVINCES, scenario_archive.SCENARIO_FILE_NATIONS}
    assert members[scenario_archive.SCENARIO_FILE_PROPERTIES]['format_version'] == scenario_archive.FORMAT_VERSION


@pytest.mark.parametrize('file_name', [CORE_SCENARIO, SAVED_GAME])
def test_save_and_load_round_trip(file_name, tmp_path) -> None:
    """
    Saving and loading again keeps all scenario data.
    """
    server_scenario = scenario_files.load_scenario(file_name, paths.SCENARIO_RULESET_FOLDER)
    saved_file = str(tmp_path / 'saved.scenario')
    scenario_files.save_scenario(server_scenario, saved_file)

    assert _content(scenario_files.load_scenario(saved_file,
                                                 paths.SCENARIO_RULESET_FOLDER)) == _content(server_scenario)


def test_save_replaces_existing_file(tmp_path) -> None:
    """
    Saving over an existing file replaces it and leaves no other file behind.
    """
    folder = tmp_path / 'saves'
    folder.mkdir()
    saved_file = folder / 'saved.scenario'
    saved_file.write_bytes(b'old')
    server_scenario = scenario_files.load_scenario(SAVED_GAME, paths.SCENARIO_RULESET_FOLDER)
    scenario_files.save_scenario(server_scenario, str(saved_file))

    assert _content(scenario_files.load_scenario(str(saved_file),
                                                 paths.SCENARIO_RULESET_FOLDER)) == _content(server_scenario)
    assert list(folder.iterdir()) == [saved_file]


def test_scenario_without_capital_is_not_saved(tmp_path) -> None:
    """
    A scenario with a nation without a capital is not saved, an existing file stays. Without nations it is saved.
    """
    saved_file = tmp_path / 'saved.scenario'
    saved_file.write_bytes(b'old')
    server_scenario = scenario_files.load_scenario(SAVED_GAME, paths.SCENARIO_RULESET_FOLDER)
    nation = server_scenario.add_nation()

    with pytest.raises(ValueError, match='Nation {}'.format(nation)):
        scenario_files.save_scenario(server_scenario, str(saved_file))
    assert saved_file.read_bytes() == b'old'

    for nation in list(server_scenario.nations()):
        server_scenario.remove_nation(nation)
    scenario_files.save_scenario(server_scenario, str(saved_file))
    assert not scenario_files.load_scenario(str(saved_file), paths.SCENARIO_RULESET_FOLDER).nations()


@pytest.mark.parametrize('owner, name', [(zip_archives.ZipArchiveWriter, 'write'), (os, 'replace')])
def test_failed_save_keeps_existing_file(tmp_path, monkeypatch, owner, name) -> None:
    """
    If writing or replacing the file fails, for example on a full disk, the existing file stays and no temporary file
    is left.
    """
    folder = tmp_path / 'saves'
    folder.mkdir()
    saved_file = folder / 'saved.scenario'
    saved_file.write_bytes(b'old')
    server_scenario = scenario_files.load_scenario(SAVED_GAME, paths.SCENARIO_RULESET_FOLDER)

    def fail(*args) -> None:
        raise OSError('No space left on device')

    monkeypatch.setattr(owner, name, fail)
    with pytest.raises(OSError, match='No space left'):
        scenario_files.save_scenario(server_scenario, str(saved_file))

    assert saved_file.read_bytes() == b'old'
    assert list(folder.iterdir()) == [saved_file]


def test_saved_game_restores_structures_and_workforces() -> None:
    """
    Structures are placed on the map and workforces are located at their positions.
    """
    server_scenario = scenario_files.load_scenario(SAVED_GAME, paths.SCENARIO_RULESET_FOLDER)

    structures = server_scenario.get_structures_at(13, 29)
    assert structures is not None
    assert structures[0].get_position() == (13, 29)

    nation = server_scenario[enums.ScenarioProperty.PLAYER_NATION]
    asset = server_scenario.get_nation_asset(nation)
    assert asset.get_workforces()
    for workforce in asset.get_workforces().values():
        row, column = workforce.get_current_position()
        assert workforce.get_nation() == nation
        assert asset.asset_locations[row][column] is workforce


def test_unknown_field_is_rejected() -> None:
    """
    Archive records do not accept unknown fields.
    """
    with pytest.raises(pydantic.ValidationError):
        scenario_archive.PropertiesRecord.model_validate({'title': 'Test', 'unknown': 1})


def test_unknown_runtime_key_is_rejected() -> None:
    """
    Runtime data with a key that is not a property cannot be saved.
    """
    with pytest.raises(ValueError):
        scenario_archive.PropertiesRecord.from_runtime({'title': 'Test'})


def test_structure_level_is_restored() -> None:
    """
    A structure keeps its level, which must be between 1 and the maximal level.
    """
    structure = structure_module.Structure(uuid.uuid4(), 1, 2, enums.StructureType.MINE, None, 3)
    record = scenario_archive.StructureRecord.from_runtime(structure)
    record.level = 2
    assert record.to_runtime().get_level() == 2

    record.level = 4
    with pytest.raises(ValueError):
        record.to_runtime()


def test_lobby_lists_and_previews_core_scenario() -> None:
    """
    The lobby lists the core scenario by title and builds its preview.
    """
    assert server_lobby.scenario_core_titles() == [('Europe 1814', 'Europe1814.scenario')]

    preview = server_lobby.scenario_preview(scenario_files.load_scenario(CORE_SCENARIO,
                                                                         paths.SCENARIO_RULESET_FOLDER), 'Europe1814.scenario')
    assert preview.title == 'Europe 1814'
    assert len(preview.map) == 100 * 60
    assert len(preview.nations) == 23


@pytest.mark.parametrize('change, message', [
    (lambda archive: setattr(archive.properties, 'map_rows', None), 'Invalid map size'),
    (lambda archive: setattr(archive.properties, 'map_columns', 0), 'Invalid map size'),
    (lambda archive: archive.maps.terrain.pop(), 'Map terrain has'),
    (lambda archive: archive.maps.resource.append(0), 'Map resource has'),
    (lambda archive: archive.provinces.append(archive.provinces[0]), 'provinces have the same id'),
    (lambda archive: archive.nations.append(archive.nations[0]), 'nations have the same id'),
    (lambda archive: archive.provinces[0].tiles.append((100, 0)), 'outside the map'),
    (lambda archive: archive.provinces[0].tiles.append((0, -1)), 'outside the map'),
    (lambda archive: setattr(archive.provinces[0], 'town_location', (0, 60)), 'outside the map'),
    (lambda archive: archive.provinces[0].tiles.append(archive.provinces[1].tiles[0]), 'used more than once'),
    (lambda archive: setattr(archive.provinces[0], 'nation', 999), 'unknown nation 999'),
    (lambda archive: archive.nations[0].provinces.pop(), 'does not list its province'),
    (lambda archive: archive.nations[0].provinces.append(archive.nations[0].provinces[0]), 'more than once'),
    (lambda archive: archive.nations[0].provinces.append(999), 'unknown province 999'),
    (lambda archive: archive.nations[0].provinces.append(archive.nations[1].provinces[0]), 'belongs to nation 1'),
    (lambda archive: setattr(archive.nations[0], 'capital_province', archive.nations[1].provinces[0]),
     'does not own its capital'),
])
def test_inconsistent_scenario_is_not_loaded(tmp_path, change, message) -> None:
    """
    A scenario whose records do not fit together can be written, but loading it is an error.
    """
    archive = scenario_archive.ScenarioArchive.read(CORE_SCENARIO)
    change(archive)
    file_name = str(tmp_path / 'inconsistent.scenario')
    archive.write(file_name)

    with pytest.raises(ValueError, match=message):
        scenario_files.load_scenario(file_name, paths.SCENARIO_RULESET_FOLDER)


def test_unfinished_scenario_is_loaded(tmp_path) -> None:
    """
    A file with gaps in the ids, provinces without a nation and nations without provinces or a capital can be loaded,
    for example to complete it in the editor.
    """
    server_scenario = scenario_files.load_scenario(CORE_SCENARIO, paths.SCENARIO_RULESET_FOLDER)
    server_scenario.remove_nation(0)
    server_scenario.remove_province(server_scenario.nation_property(1, enums.NationProperty.CAPITAL_PROVINCE))
    server_scenario.add_nation()
    server_scenario.add_province()
    file_name = str(tmp_path / 'unfinished.scenario')
    base = server_scenario.get_scenario_base()
    scenario_archive.ScenarioArchive.from_runtime(base.properties, base.maps, base.provinces,
                                                  base.nations).write(file_name)

    loaded = scenario_files.load_scenario(file_name, paths.SCENARIO_RULESET_FOLDER)
    assert list(loaded.nations()) == list(server_scenario.nations())
    assert list(loaded.provinces()) == list(server_scenario.provinces())
