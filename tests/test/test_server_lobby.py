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
Tests the lobby data assembled by the server.
"""

import pytest

from imperialism_remake.base import constants
from imperialism_remake.server import server_lobby


class _FakeScenario:
    """
    A 3 x 2 map with two nations, nation 0 owning two tiles and nation 1 owning one tile.
    """

    _properties = {
        constants.ScenarioProperty.MAP_COLUMNS: 3,
        constants.ScenarioProperty.MAP_ROWS: 2,
        constants.ScenarioProperty.TITLE: 'Test',
        constants.ScenarioProperty.DESCRIPTION: 'A test scenario',
    }
    _provinces = {0: [10], 1: [11]}
    _tiles = {10: [(0, 0), (2, 1)], 11: [(1, 0)]}

    def __getitem__(self, key):
        return self._properties[key]

    def nations(self):
        return [0, 1]

    def nation_property(self, nation, key):
        return '{}-{}'.format(key.name, nation)

    def provinces_of_nation(self, nation):
        return self._provinces[nation]

    def province_property(self, province, key):
        assert key == constants.ProvinceProperty.TILES
        return self._tiles[province]


def test_scenario_preview() -> None:
    """
    The preview copies scenario and nation properties and maps every tile to its nation.
    """
    preview = server_lobby.scenario_preview(_FakeScenario(), 'test.scenario')

    assert preview.scenario == 'test.scenario'
    assert preview.title == 'Test'
    assert preview.map_columns == 3
    assert [(nation.id, nation.name) for nation in preview.nations] == [(0, 'NAME-0'), (1, 'NAME-1')]
    assert preview.map == [0, 1, -1,
                           -1, -1, 0]


def test_no_preview_without_nations(monkeypatch) -> None:
    """
    A scenario without nations cannot be played and has no preview.
    """
    monkeypatch.setattr(_FakeScenario, 'nations', lambda self: [])

    with pytest.raises(ValueError):
        server_lobby.scenario_preview(_FakeScenario(), 'test.scenario')


def test_scenario_core_titles_ignores_other_files(tmp_path) -> None:
    """
    Only files with the scenario extension are read.
    """
    (tmp_path / 'readme.txt').write_text('not a scenario', encoding='utf-8')
    assert server_lobby.scenario_core_titles(str(tmp_path)) == []


def test_core_scenario_file_accepts_only_offered_ids(tmp_path) -> None:
    """
    A scenario id resolves to a file in the folder only if the lobby offers it; paths are not accepted.
    """
    (tmp_path / 'a.scenario').write_bytes(b'')
    (tmp_path / 'readme.txt').write_text('not a scenario', encoding='utf-8')

    assert server_lobby.core_scenario_file('a.scenario', str(tmp_path)) == str(tmp_path / 'a.scenario')
    for scenario_id in ['readme.txt', 'b.scenario', '../a.scenario', str(tmp_path / 'a.scenario')]:
        with pytest.raises(ValueError):
            server_lobby.core_scenario_file(scenario_id, str(tmp_path))
