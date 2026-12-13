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
Lobby data assembled by the server from scenarios: the list of core scenarios and scenario previews.

Clients refer to core scenarios by id, the file name in the core scenario folder, never by path.
"""

import logging
import pathlib

from imperialism_remake.base import constants
from imperialism_remake.server import messages
from imperialism_remake.server.models import scenario_archive

logger: logging.Logger = logging.getLogger(__name__)


def scenario_core_titles(folder: str = constants.CORE_SCENARIO_FOLDER) -> list[tuple[str, str]]:
    """
    Read the titles of all scenario files in a folder.

    Args:
        folder: Folder with the scenario files, by default the core scenario folder.

    Returns:
        Pairs of scenario title and scenario id, sorted by title.
    """
    scenarios = []
    for scenario_id in _scenario_ids(folder):
        properties = scenario_archive.read_properties(str(pathlib.Path(folder, scenario_id)))
        scenarios.append((properties[constants.ScenarioProperty.TITLE], scenario_id))
    return sorted(scenarios)


def core_scenario_file(scenario_id: str, folder: str = constants.CORE_SCENARIO_FOLDER) -> str:
    """
    Return the file of a scenario offered by the lobby.

    Args:
        scenario_id: Id of the scenario as sent by a client.
        folder: Folder with the scenario files, by default the core scenario folder.

    Returns:
        The scenario file.

    Raises:
        ValueError: If no scenario with this id is offered.
    """
    if scenario_id not in _scenario_ids(folder):
        raise ValueError('Unknown scenario {!r}.'.format(scenario_id))
    return str(pathlib.Path(folder, scenario_id))


def scenario_preview(server_scenario, scenario: str | None = None,
                     file_name: str | None = None) -> messages.ScenarioPreview:
    """
    Assemble the preview of a scenario that the lobby shows before a game starts.

    Args:
        server_scenario: The loaded scenario (ServerScenario).
        scenario: Id of a scenario offered by the lobby, sent back to identify the preview.
        file_name: File of a saved game, sent back to identify the preview, if no id is given.

    Returns:
        Scenario properties, nation properties and a map of nation ids per tile (-1 means no nation).

    Raises:
        ValueError: If the scenario has no nations, nobody could play it.
        IndexError: If a province has tiles outside the map.
    """
    columns = server_scenario[constants.ScenarioProperty.MAP_COLUMNS]
    rows = server_scenario[constants.ScenarioProperty.MAP_ROWS]

    nations = []
    nations_map = [-1] * (columns * rows)
    for nation_id in server_scenario.nations():
        nations.append(messages.PreviewNation(
            id=nation_id,
            name=server_scenario.nation_property(nation_id, constants.NationProperty.NAME),
            color=server_scenario.nation_property(nation_id, constants.NationProperty.COLOR),
            description=server_scenario.nation_property(nation_id, constants.NationProperty.DESCRIPTION)))
        for province in server_scenario.provinces_of_nation(nation_id):
            tiles = server_scenario.province_property(province, constants.ProvinceProperty.TILES)
            for column, row in tiles:
                nations_map[row * columns + column] = nation_id

    if not nations:
        raise ValueError('The scenario has no nations.')

    return messages.ScenarioPreview(scenario=scenario, file_name=file_name,
                                    title=server_scenario[constants.ScenarioProperty.TITLE],
                                    description=server_scenario[constants.ScenarioProperty.DESCRIPTION],
                                    map_columns=columns, map_rows=rows, nations=nations, map=nations_map)


def _scenario_ids(folder: str) -> list[str]:
    """
    Return the ids of all scenario files in a folder.

    Args:
        folder: The folder.

    Returns:
        File names of the scenario files.
    """
    scenario_ids = [path.name for path in pathlib.Path(folder).iterdir() if path.suffix == '.scenario']
    logger.debug('scenario ids:%s', scenario_ids)
    return scenario_ids
