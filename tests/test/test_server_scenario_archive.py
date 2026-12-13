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

from imperialism_remake.base import constants
from imperialism_remake.lib import utils
from imperialism_remake.server import server_lobby
from imperialism_remake.server.models import scenario_archive
from imperialism_remake.server.models import structure as structure_module
from imperialism_remake.server.models import structure_type as structure_type_module
from imperialism_remake.server.server_scenario import ServerScenario

CORE_SCENARIO = os.path.join(constants.CORE_SCENARIO_FOLDER, 'Europe1814.scenario')
#: saved game with structures and workforces
SAVED_GAME = os.path.join(constants.SCENARIO_FOLDER, 'test01.scenario')


def _content(server_scenario: ServerScenario) -> scenario_archive.ScenarioArchive:
    """
    The archive content of a loaded scenario, for comparisons.
    """
    base = server_scenario.get_scenario_base()
    return scenario_archive.ScenarioArchive.from_runtime(base.properties, base.maps, base.provinces, base.nations)


def test_core_scenario_loads() -> None:
    """
    The core scenario loads with its properties, provinces and nations.
    """
    server_scenario = ServerScenario.from_file(CORE_SCENARIO)

    assert server_scenario[constants.ScenarioProperty.TITLE] == 'Europe 1814'
    assert server_scenario[constants.ScenarioProperty.MAP_COLUMNS] == 100
    assert server_scenario[constants.ScenarioProperty.MAP_ROWS] == 60
    assert server_scenario[constants.ScenarioProperty.GAME_YEAR_RANGE] == (1814, 1914)
    assert len(list(server_scenario.provinces())) == 213
    assert len(list(server_scenario.nations())) == 23
    assert server_scenario.get_roads() == []
    assert server_scenario.get_structures() == {}


def test_archive_members_are_json() -> None:
    """
    All members of a scenario archive are JSON, the properties carry the format version.
    """
    with zipfile.ZipFile(CORE_SCENARIO) as archive:
        members = {name: json.loads(archive.read(name).decode('utf-8')) for name in archive.namelist()}

    assert set(members) == {constants.SCENARIO_FILE_PROPERTIES, constants.SCENARIO_FILE_MAPS,
                            constants.SCENARIO_FILE_PROVINCES, constants.SCENARIO_FILE_NATIONS}
    assert members[constants.SCENARIO_FILE_PROPERTIES]['format_version'] == scenario_archive.FORMAT_VERSION


@pytest.mark.parametrize('file_name', [CORE_SCENARIO, SAVED_GAME])
def test_save_and_load_round_trip(file_name, tmp_path) -> None:
    """
    Saving and loading again keeps all scenario data.
    """
    server_scenario = ServerScenario.from_file(file_name)
    saved_file = str(tmp_path / 'saved.scenario')
    server_scenario.save(saved_file)

    assert _content(ServerScenario.from_file(saved_file)) == _content(server_scenario)


def test_save_replaces_existing_file(tmp_path) -> None:
    """
    Saving over an existing file replaces it and leaves no other file behind.
    """
    folder = tmp_path / 'saves'
    folder.mkdir()
    saved_file = folder / 'saved.scenario'
    saved_file.write_bytes(b'old')
    server_scenario = ServerScenario.from_file(SAVED_GAME)
    server_scenario.save(str(saved_file))

    assert _content(ServerScenario.from_file(str(saved_file))) == _content(server_scenario)
    assert list(folder.iterdir()) == [saved_file]


@pytest.mark.parametrize('owner, name', [(utils.ZipArchiveWriter, 'write'), (os, 'replace')])
def test_failed_save_keeps_existing_file(tmp_path, monkeypatch, owner, name) -> None:
    """
    If writing or replacing the file fails, for example on a full disk, the existing file stays and no temporary file
    is left.
    """
    folder = tmp_path / 'saves'
    folder.mkdir()
    saved_file = folder / 'saved.scenario'
    saved_file.write_bytes(b'old')
    server_scenario = ServerScenario.from_file(SAVED_GAME)

    def fail(*args) -> None:
        raise OSError('No space left on device')

    monkeypatch.setattr(owner, name, fail)
    with pytest.raises(OSError, match='No space left'):
        server_scenario.save(str(saved_file))

    assert saved_file.read_bytes() == b'old'
    assert list(folder.iterdir()) == [saved_file]


def test_saved_game_restores_structures_and_workforces() -> None:
    """
    Structures are placed on the map and workforces are located at their positions.
    """
    server_scenario = ServerScenario.from_file(SAVED_GAME)

    structures = server_scenario.get_structures_at(13, 29)
    assert structures is not None
    assert structures[0].get_position() == (13, 29)

    nation = server_scenario[constants.ScenarioProperty.PLAYER_NATION]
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
    structure = structure_module.Structure(uuid.uuid4(), 1, 2, structure_type_module.StructureType.MINE, None, 3)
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

    preview = server_lobby.scenario_preview(ServerScenario.from_file(CORE_SCENARIO), 'Europe1814.scenario')
    assert preview.title == 'Europe 1814'
    assert len(preview.map) == 100 * 60
    assert len(preview.nations) == 23
