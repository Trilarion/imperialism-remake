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
Tests the info panel of the map screens.
"""

import types

import pytest
import server_helpers

from imperialism_remake.client.game.game_info_panel import GameInfoPanel
from imperialism_remake.client.map.info_panel import InfoPanel
from imperialism_remake.config import paths
from imperialism_remake.domain import scenario_files
from imperialism_remake.domain.enums import ProspectorResourceState, RawResourceType, TerrainResourceType, TerrainType


@pytest.mark.parametrize('player_nation', [0, 6])
def test_prospected_resource_is_shown(qtbot, player_nation: int) -> None:
    """
    The player sees resources found by own prospectors, also with the nation of id 0.
    """
    server_scenario = scenario_files.load_scenario(server_helpers.SAVED_GAME, paths.SCENARIO_RULESET_FOLDER)
    server_scenario.set_player_nation(player_nation)
    column, row = 0, 0
    server_scenario.set_terrain_at(column, row, TerrainType.HILLS.value)
    # clients do not get hidden resources with the map
    server_scenario.set_terrain_resource_at(column, row, 0)
    server_scenario.set_nation_prospector_resource_state(player_nation, row, column, TerrainResourceType.COAL.value,
                                                         ProspectorResourceState.REVEALED)
    panel = InfoPanel(types.SimpleNamespace(server_scenario=server_scenario))
    qtbot.addWidget(panel)

    panel.update_tile_info(column, row)

    assert panel.resource_label.text() == 'Resource: Coal'


def test_resource_at_sea_is_shown(qtbot) -> None:
    """
    Fish is shown, and the resource of the previous tile is not kept when the next one has none.
    """
    server_scenario = scenario_files.load_scenario(server_helpers.SAVED_GAME, paths.SCENARIO_RULESET_FOLDER)
    for column, resource in ((0, TerrainResourceType.FISH.value), (1, 0)):
        server_scenario.set_terrain_at(column, 0, TerrainType.SEA.value)
        server_scenario.set_terrain_resource_at(column, 0, resource)
    panel = InfoPanel(types.SimpleNamespace(server_scenario=server_scenario))
    qtbot.addWidget(panel)

    panel.update_tile_info(0, 0)
    assert panel.resource_label.text() == 'Resource: Fish'
    panel.update_tile_info(1, 0)
    assert panel.resource_label.text() == ''


def test_nation_assets_are_shown(qtbot) -> None:
    """
    The player sees the amounts of all raw resources, materials and goods by name, three per line.
    """
    server_scenario = scenario_files.load_scenario(server_helpers.SAVED_GAME, paths.SCENARIO_RULESET_FOLDER)
    asset = server_scenario.get_nation_asset(server_scenario.get_player_nation())
    for amounts in (asset.get_raw_resources(), asset.get_materials(), asset.get_goods()):
        amounts.update({kind: 0 for kind in amounts})
    asset.get_raw_resources()[RawResourceType.COAL] = 7
    panel = GameInfoPanel(types.SimpleNamespace(server_scenario=server_scenario))
    qtbot.addWidget(panel)

    panel.refresh_nation_asset_info()

    sections = panel.nation_asset_label.text().split('<br>===')[1:]
    assert [section.count(': ') for section in sections] == [11, 6, 4]
    assert [section.count('<br>') for section in sections] == [4, 2, 2]
    assert 'Coal: 7 ' in sections[0]
    assert 'Steel: 0 ' in sections[1]
    assert 'Armaments: 0 ' in sections[2]


@pytest.mark.parametrize('player_nation', [0, 6])
def test_tile_info_after_player_nation_was_removed(qtbot, player_nation: int) -> None:
    """
    The editor shows tiles without a resource of a saved game whose player nation was removed.
    """
    server_scenario = scenario_files.load_scenario(server_helpers.SAVED_GAME, paths.SCENARIO_RULESET_FOLDER)
    server_scenario.set_player_nation(player_nation)
    server_scenario.set_terrain_at(0, 0, TerrainType.HILLS.value)
    server_scenario.set_terrain_resource_at(0, 0, 0)
    panel = InfoPanel(types.SimpleNamespace(server_scenario=server_scenario))
    qtbot.addWidget(panel)

    server_scenario.remove_nation(player_nation)
    panel.update_tile_info(0, 0)

    assert 'Terrain: Hills' in panel.tile_label.text()
    assert panel.resource_label.text() == ''
