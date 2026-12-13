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
Content models of the network messages between client and server.

Every action has one Pydantic content model per direction it is sent in. TO_SERVER and TO_CLIENT map the actions to
these models; base.network.NetworkClient validates incoming messages against them. Scenarios are transferred with
the records of the scenario archive plus the rules.
"""

import functools
import typing

import pydantic

from imperialism_remake.base import constants
from imperialism_remake.server.models import scenario_archive
from imperialism_remake.server.models import scenario_rules
from imperialism_remake.server.models import server_scenario_base as server_scenario_base_module
from imperialism_remake.server.models import turn_planned as turn_planned_module

M = constants.M


class Content(pydantic.BaseModel):
    """
    Base of all message contents: unknown fields are an error.
    """

    model_config = pydantic.ConfigDict(extra='forbid')


class Empty(Content):
    """
    Content of actions without data.
    """


class ClientName(Content):
    """
    The name a client gives itself.
    """

    name: str


class ChatText(Content):
    """
    A chat message.
    """

    text: str


class ChatLog(Content):
    """
    The last chat messages, oldest first.
    """

    messages: list[str]


class ClientNames(Content):
    """
    Names of the connected clients.
    """

    names: list[str]


class ScenarioEntry(Content):
    """
    A scenario the lobby offers. The id is the file name in the core scenario folder.
    """

    title: str
    scenario: str


class ScenarioList(Content):
    """
    The scenarios the lobby offers, sorted by title.
    """

    scenarios: list[ScenarioEntry]


class ScenarioSource(Content):
    """
    A scenario offered by the lobby (its id) or a saved game (its file name, only accepted from the client on the
    hosting computer). Exactly one of them is given.
    """

    scenario: str | None = None
    file_name: str | None = None

    @pydantic.model_validator(mode='after')
    def _one_source(self) -> 'ScenarioSource':
        """
        Exactly one of scenario and file name must be given.
        """
        if (self.scenario is None) == (self.file_name is None):
            raise ValueError('give either a scenario or a file name')
        return self


class ScenarioPreviewRequest(ScenarioSource):
    """
    Request of the preview of a scenario offered by the lobby or of a saved game.
    """


class PreviewNation(Content):
    """
    A nation in a scenario preview.
    """

    id: int
    name: str
    color: str
    description: str


class ScenarioPreview(ScenarioSource):
    """
    Preview of a scenario or saved game, naming it as the request did. The map has one entry per tile with the
    nation id, -1 means no nation.
    """

    title: str
    description: str
    map_columns: int
    map_rows: int
    nations: list[PreviewNation]
    map: list[int]


class ScenarioPreviewRefused(ScenarioSource):
    """
    There is no preview of a scenario or saved game, naming it as the request did. The reason is only logged on the
    server, so clients cannot find out which files exist there.
    """


class MonitorUpdate(Content):
    """
    Server statistics for the server monitor.
    """

    number_connected_clients: int


class GameSaveRequest(Content):
    """
    Request to save the running game.
    """

    file_name: str


class GameSaveResponse(Content):
    """
    The running game was saved to the requested file.
    """

    file_name: str


class GameSaveRefused(Content):
    """
    The running game could not be saved to the requested file, an existing file was not changed. The reason is only
    logged on the server.
    """

    file_name: str


class GameLoadRequest(ScenarioSource):
    """
    Request to start a scenario offered by the lobby or to load a saved game. Without a nation the player nation
    stored in the file is used.
    """

    nation: int | None = None


class ScenarioState(Content):
    """
    A scenario as a client sees it: the archive records and the rules.
    """

    archive: scenario_archive.ScenarioArchive
    rules: scenario_rules.ScenarioRules

    @classmethod
    def from_scenario_base(cls, scenario_base: server_scenario_base_module.ServerScenarioBase) -> 'ScenarioState':
        """
        Convert a runtime scenario. The rules are read from the rules file the scenario names, they do not change
        while a scenario runs.

        Args:
            scenario_base: The scenario.

        Returns:
            The content.
        """
        archive = scenario_archive.ScenarioArchive.from_runtime(scenario_base.properties, scenario_base.maps,
                                                                scenario_base.provinces, scenario_base.nations)
        return cls(archive=archive, rules=_read_rules(scenario_base.properties[constants.ScenarioProperty.RULES]))

    def to_scenario_base(self) -> server_scenario_base_module.ServerScenarioBase:
        """
        Convert to a runtime scenario.

        Returns:
            The scenario.
        """
        scenario_base = server_scenario_base_module.ServerScenarioBase()
        (scenario_base.properties, scenario_base.maps, scenario_base.provinces,
         scenario_base.nations) = self.archive.to_runtime()
        scenario_base.rules = self.rules.to_runtime_data()
        return scenario_base


class GameLoadResponse(Content):
    """
    The started or loaded game for the nation of the player.
    """

    nation: int
    scenario: ScenarioState


class GameLoadRefused(ScenarioSource):
    """
    A scenario or saved game could not be started, naming it as the request did. The reason is only logged on the
    server. A running game goes on.
    """


class TurnPlannedContent(Content):
    """
    The orders of a nation for the next turn. The server ignores the nation and uses the one it assigned to the
    client.
    """

    nation: int
    workforces: list[scenario_archive.WorkforceRecord]

    @classmethod
    def from_runtime(cls, turn_planned: turn_planned_module.TurnPlanned) -> 'TurnPlannedContent':
        """
        Convert a runtime planned turn.

        Args:
            turn_planned: The planned turn.

        Returns:
            The content.
        """
        return cls(nation=turn_planned.get_nation(),
                   workforces=[scenario_archive.WorkforceRecord.from_runtime(workforce)
                               for workforce in turn_planned.get_workforces().values()])

    def to_runtime(self, nation: int) -> turn_planned_module.TurnPlanned:
        """
        Convert to a runtime planned turn. The nation is the one the server assigned to the sending client; the
        nation named in the content is not trusted.

        Args:
            nation: The nation of the sending client.

        Returns:
            The planned turn, with all workforces of this nation.
        """
        turn_planned = turn_planned_module.TurnPlanned(nation)
        for record in self.workforces:
            turn_planned.add_workforce(record.to_runtime(nation))
        return turn_planned


class TurnResultContent(Content):
    """
    The scenario after a processed turn, as the nation of the receiving client sees it.
    """

    scenario: ScenarioState


#: content models of the messages a client sends to the server
TO_SERVER: typing.Mapping[constants.M, type[Content]] = {
    M.GENERAL_NAME: ClientName,
    M.CHAT_SUBSCRIBE: Empty,
    M.CHAT_UNSUBSCRIBE: Empty,
    M.CHAT_LOG: Empty,
    M.CHAT_MESSAGE: ChatText,
    M.LOBBY_SCENARIO_CORE_LIST: Empty,
    M.LOBBY_SCENARIO_PREVIEW: ScenarioPreviewRequest,
    M.LOBBY_CONNECTED_CLIENTS: Empty,
    M.SYSTEM_SHUTDOWN: Empty,
    M.SYSTEM_MONITOR_UPDATE: Empty,
    M.GAME_SAVE_REQUEST: GameSaveRequest,
    M.GAME_LOAD_REQUEST: GameLoadRequest,
    M.GAME_TURN_PROCESS_REQUEST: TurnPlannedContent,
}

#: content models of the messages the server sends to a client
TO_CLIENT: typing.Mapping[constants.M, type[Content]] = {
    M.CHAT_LOG: ChatLog,
    M.CHAT_MESSAGE: ChatText,
    M.LOBBY_SCENARIO_CORE_LIST: ScenarioList,
    M.LOBBY_SCENARIO_PREVIEW: ScenarioPreview,
    M.LOBBY_SCENARIO_PREVIEW_REFUSED: ScenarioPreviewRefused,
    M.LOBBY_CONNECTED_CLIENTS: ClientNames,
    M.SYSTEM_MONITOR_UPDATE: MonitorUpdate,
    M.GAME_SAVE_RESPONSE: GameSaveResponse,
    M.GAME_SAVE_REFUSED: GameSaveRefused,
    M.GAME_LOAD_RESPONSE: GameLoadResponse,
    M.GAME_LOAD_REFUSED: GameLoadRefused,
    M.GAME_TURN_PROCESS_RESPONSE: TurnResultContent,
}


@functools.lru_cache(maxsize=8)
def _read_rules(rules_file_name: str) -> scenario_rules.ScenarioRules:
    """
    Read the rules of a scenario.

    Args:
        rules_file_name: File name of the rules in the rules folder.

    Returns:
        The validated rules.
    """
    return scenario_rules.ScenarioRules.from_file(constants.extend(constants.SCENARIO_RULESET_FOLDER, rules_file_name))
