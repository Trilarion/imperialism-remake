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
Tests the lobby data assembled by the server and the lobby messages.
"""

import pytest
import server_helpers

from imperialism_remake.domain.scenario_data import DEFAULT_NATION_COLOR, Nation, Province, ScenarioProperties
from imperialism_remake.protocol import identifiers, messages
from imperialism_remake.server import server_lobby
from imperialism_remake.server.server_network_client import ServerNetworkClient


class _FakeScenario:
    """
    A 3 x 2 map with two nations, nation 0 owning two tiles and nation 1 owning one tile.
    """

    properties = ScenarioProperties('Test', 'A test scenario', map_columns=3, map_rows=2)
    _provinces = {0: [10], 1: [11]}
    _tiles = {10: [(0, 0), (2, 1)], 11: [(1, 0)]}

    def nations(self):
        return [0, 1]

    def nation(self, nation):
        return Nation('NAME-{}'.format(nation))

    def check_capitals(self):
        pass

    def provinces_of_nation(self, nation):
        return self._provinces[nation]

    def province(self, province):
        return Province('Province', self._tiles[province])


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


def test_scenario_without_title_is_not_offered(tmp_path) -> None:
    """
    A scenario without a title does not prevent that the others are listed.
    """
    server_helpers.no_title(str(tmp_path / 'untitled.scenario'))
    server_helpers.no_descriptions(str(tmp_path / 'titled.scenario'))

    assert server_lobby.scenario_core_titles(str(tmp_path)) == [('Europe 1814', 'titled.scenario')]


def test_no_preview_without_title(monkeypatch) -> None:
    """
    A scenario without a title has no preview.
    """
    monkeypatch.setattr(_FakeScenario, 'properties', ScenarioProperties(map_columns=3, map_rows=2))

    with pytest.raises(ValueError, match='no title'):
        server_lobby.scenario_preview(_FakeScenario(), 'test.scenario')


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


@pytest.fixture
def receiver(qapp) -> server_lobby.LobbyReceiver:
    """
    A lobby receiver without connected clients.
    """
    return server_lobby.LobbyReceiver([])


@pytest.fixture
def client(receiver) -> server_helpers.RecordingClient:
    """
    A client on another computer, connected to the lobby receiver.
    """
    client = server_helpers.RecordingClient()
    receiver.connect(client)
    return client


def test_lobby_lists_scenarios_by_id(client) -> None:
    """
    The lobby offers the core scenario by title and id, not by path.
    """
    server_helpers.deliver(client, identifiers.C.LOBBY, identifiers.M.LOBBY_SCENARIO_CORE_LIST, messages.Empty())

    assert client.sent == [(identifiers.M.LOBBY_SCENARIO_CORE_LIST, messages.ScenarioList(
        scenarios=[messages.ScenarioEntry(title='Europe 1814', scenario='Europe1814.scenario')]))]


def test_lobby_preview_of_unknown_scenario_is_refused(client) -> None:
    """
    A preview request for a scenario the lobby does not offer, for example a path, is refused.
    """
    request = messages.ScenarioPreviewRequest(scenario='../../secret.scenario')
    server_helpers.deliver(client, identifiers.C.LOBBY, identifiers.M.LOBBY_SCENARIO_PREVIEW, request)

    assert client.sent == [(identifiers.M.LOBBY_SCENARIO_PREVIEW_REFUSED,
                            messages.ScenarioPreviewRefused(scenario='../../secret.scenario'))]


def _preview(client: ServerNetworkClient, **source) -> None:
    """
    The client asks for the preview of a scenario or saved game.
    """
    server_helpers.deliver(client, identifiers.C.LOBBY, identifiers.M.LOBBY_SCENARIO_PREVIEW,
                           messages.ScenarioPreviewRequest(**source))


def test_local_client_previews_saved_game(client) -> None:
    """
    The client on the hosting computer gets the preview of a saved game by file name.
    """
    client.is_local = True
    _preview(client, file_name=server_helpers.SAVED_GAME)

    [(action, preview)] = client.sent
    assert action == identifiers.M.LOBBY_SCENARIO_PREVIEW
    assert preview.file_name == server_helpers.SAVED_GAME
    assert preview.scenario is None
    assert preview.title == 'Europe 1814'


def test_preview_of_scenario_with_missing_properties(client, tmp_path) -> None:
    """
    Missing descriptions and missing nation properties are replaced by defaults.
    """
    file_name = str(tmp_path / 'unfinished.scenario')
    server_helpers.no_descriptions(file_name)
    client.is_local = True
    _preview(client, file_name=file_name)

    [(action, preview)] = client.sent
    assert action == identifiers.M.LOBBY_SCENARIO_PREVIEW
    assert preview.description == ''
    nation = preview.nations[0]
    assert (nation.name, nation.color, nation.description) == ('Nation {}'.format(nation.id), DEFAULT_NATION_COLOR, '')


def test_remote_client_cannot_preview_files(client) -> None:
    """
    Other clients cannot make the server open files.
    """
    _preview(client, file_name=server_helpers.SAVED_GAME)

    assert client.sent == [(identifiers.M.LOBBY_SCENARIO_PREVIEW_REFUSED,
                            messages.ScenarioPreviewRefused(file_name=server_helpers.SAVED_GAME))]


@pytest.mark.parametrize('file_name', ['does_not_exist.scenario', __file__])
def test_preview_of_broken_file_is_refused(client, file_name) -> None:
    """
    A missing file or a file that is no scenario archive is refused and raises nothing.
    """
    client.is_local = True
    _preview(client, file_name=file_name)

    assert client.sent == [(identifiers.M.LOBBY_SCENARIO_PREVIEW_REFUSED,
                            messages.ScenarioPreviewRefused(file_name=file_name))]


@pytest.mark.parametrize('write_file', [server_helpers.corrupt_data, server_helpers.tiles_outside_map,
                                        server_helpers.no_nations, server_helpers.no_rules,
                                        server_helpers.no_title, server_helpers.no_capital,
                                        server_helpers.no_capital_town])
def test_preview_of_damaged_scenario_is_refused(client, tmp_path, write_file) -> None:
    """
    An archive with damaged data or a scenario that cannot be shown is refused and raises nothing.
    """
    file_name = str(tmp_path / 'damaged.scenario')
    write_file(file_name)
    client.is_local = True
    _preview(client, file_name=file_name)

    assert client.sent == [(identifiers.M.LOBBY_SCENARIO_PREVIEW_REFUSED,
                            messages.ScenarioPreviewRefused(file_name=file_name))]


def test_connected_clients_have_a_name(qapp) -> None:
    """
    The list of connected clients leaves out clients that have not told their name yet.
    """
    clients = [server_helpers.RecordingClient(name=name) for name in ('Alice', '', 'Bob')]
    receiver = server_lobby.LobbyReceiver(clients)
    receiver.connect(clients[0])

    server_helpers.deliver(clients[0], identifiers.C.LOBBY, identifiers.M.LOBBY_CONNECTED_CLIENTS, messages.Empty())

    assert clients[0].sent == [(identifiers.M.LOBBY_CONNECTED_CLIENTS, messages.ClientNames(names=['Alice', 'Bob']))]
