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
The lobby on the server: receives the lobby messages of clients and assembles the lobby data from scenarios (the list
of core scenarios and scenario previews).

Clients refer to core scenarios by id, the file name in the core scenario folder, never by path.
"""

import logging
import pathlib
import time

from imperialism_remake.base import constants
from imperialism_remake.config import paths
from imperialism_remake.server import messages
from imperialism_remake.server.models import scenario_archive
from imperialism_remake.server.server_network_client import ServerNetworkClient
from imperialism_remake.server.server_scenario import SCENARIO_ERRORS, ServerScenario

logger: logging.Logger = logging.getLogger(__name__)


class LobbyReceiver:
    """
    Receives the lobby messages of clients and answers them.
    """

    def __init__(self, clients: list[ServerNetworkClient]) -> None:
        """
        Args:
            clients: The connected clients, kept up to date by the server manager.
        """
        self._clients = clients

    def connect(self, client: ServerNetworkClient) -> None:
        """
        Receive the lobby messages of a client.

        Args:
            client: The client.
        """
        client.connect_to_channel(constants.C.LOBBY, self._lobby_messages)

    def _lobby_messages(self, client: ServerNetworkClient, channel: constants.C, action: constants.M, content) -> None:
        """
        Handles the requests for scenarios, previews and the connected clients.

        Args:
            client: The requesting client.
            channel: The channel to answer on.
            action: The action.
            content: The request.
        """
        logger.debug('_lobby_messages action: %s', action)

        if action == constants.M.LOBBY_SCENARIO_CORE_LIST:
            # get list of scenarios and send it back
            scenarios = [messages.ScenarioEntry(title=title, scenario=scenario_id)
                         for title, scenario_id in scenario_core_titles()]
            client.send(channel, action, messages.ScenarioList(scenarios=scenarios))

        elif action == constants.M.LOBBY_SCENARIO_PREVIEW:
            # get preview and send it back, saved games only for the client on the hosting computer
            refused = messages.ScenarioPreviewRefused(scenario=content.scenario, file_name=content.file_name)
            if content.file_name is not None and not client.is_local:
                logger.warning('client %s is not local, no preview of file %r', client.client_id, content.file_name)
                client.send(channel, constants.M.LOBBY_SCENARIO_PREVIEW_REFUSED, refused)
                return
            try:
                preview = self._scenario_preview(scenario=content.scenario, file_name=content.file_name)
            except (*SCENARIO_ERRORS, RuntimeError) as error:
                # RuntimeError: the scenario lacks a property without default, for example the title
                logger.warning('client %s: no preview, %r', client.client_id, error)
                client.send(channel, constants.M.LOBBY_SCENARIO_PREVIEW_REFUSED, refused)
                return
            client.send(channel, action, preview)

        elif action == constants.M.LOBBY_CONNECTED_CLIENTS:
            # get list of connected clients and send it back, clients without a name are not in the lobby yet
            connected_clients = [c.name for c in self._clients if c.name]
            client.send(channel, action, messages.ClientNames(names=connected_clients))

    @staticmethod
    def _scenario_preview(scenario: str | None = None, file_name: str | None = None) -> messages.ScenarioPreview:
        """
        Assemble the preview of a scenario offered by the lobby or of a saved game. Exactly one of scenario and file
        name is given.

        Args:
            scenario: Id of a scenario offered by the lobby.
            file_name: File of a saved game.

        Returns:
            The preview.

        Raises:
            ValueError: If the lobby does not offer a scenario with this id or the file is not a valid scenario.
            OSError, KeyError, zipfile.BadZipFile, zlib.error: If the file cannot be read as a scenario archive.
            RuntimeError: If the scenario lacks a property without default, for example the title.
        """
        t0 = time.perf_counter()

        file_path = core_scenario_file(scenario) if scenario is not None else file_name
        server_scenario = ServerScenario.from_file(file_path)
        logger.info('reading of the file took {}s'.format(time.perf_counter() - t0))

        preview = scenario_preview(server_scenario, scenario=scenario, file_name=file_name)
        logger.info('generating preview took {}s'.format(time.perf_counter() - t0))

        return preview


def scenario_core_titles(folder: str = paths.CORE_SCENARIO_FOLDER) -> list[tuple[str, str]]:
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


def core_scenario_file(scenario_id: str, folder: str = paths.CORE_SCENARIO_FOLDER) -> str:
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
        ValueError: If the scenario has no nations or a nation has no capital, nobody could play it.
        IndexError: If a province has tiles outside the map.
        RuntimeError: If the scenario lacks a property without default, for example the title.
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
    server_scenario.check_capitals()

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
