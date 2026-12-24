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
The running game on the server: starting, loading and saving it and processing the turns of its players.
"""

import logging

from imperialism_remake.config import paths
from imperialism_remake.domain import scenario_files
from imperialism_remake.domain.scenario import Scenario
from imperialism_remake.protocol import identifiers, messages
from imperialism_remake.server import server_lobby, starting_workers
from imperialism_remake.server.server_network_client import ServerNetworkClient
from imperialism_remake.server.turn_processing import nation_view
from imperialism_remake.server.turn_processing.server_turn_processor import ServerTurnProcessor

logger: logging.Logger = logging.getLogger(__name__)


class GameReceiver:
    """
    Receives the messages of clients about the running game: turns on the game channel, saving and loading on the
    system channel.
    """

    def __init__(self) -> None:
        """
        Start without a running game.
        """
        self._server_turn_processor = ServerTurnProcessor()
        self._server_turn_processor.set_turn_processing_finished_event_handler(
            self._turn_processing_finished_event_handler)

    def connect(self, client: ServerNetworkClient) -> None:
        """
        Receive the game messages of a client. Only a client on the hosting computer may save and load games.

        Args:
            client: The client.
        """
        client.connect_to_channel(identifiers.C.GAME, self._game_message_received)
        if client.is_local:
            client.connect_to_channel(identifiers.C.SYSTEM, self._system_messages)

    def remove_client(self, client: ServerNetworkClient) -> None:
        """
        Forget a client that disconnected, also as a player.

        Args:
            client: The client.
        """
        self._server_turn_processor.remove_client(client)

    def stop(self) -> None:
        """
        End the running game without processing the current turn.
        """
        self._server_turn_processor.set_scenario(None)

    def _turn_processing_finished_event_handler(self, client, turn_result) -> None:
        """
        Send the result of a processed turn to a player.

        Args:
            client: The client of the player.
            turn_result: The turn result for the nation of the player.
        """
        logger.debug('_turn_processing_finished_event_handler client_id:%s turn_result:%s', client.client_id,
                     turn_result)
        content = messages.TurnResultContent(
            scenario=messages.ScenarioState.from_scenario_base(turn_result.get_server_scenario_base()))
        client.send(identifiers.C.GAME, identifiers.M.GAME_TURN_PROCESS_RESPONSE, content)

    def _game_message_received(self, client: ServerNetworkClient, channel: identifiers.C, action: identifiers.M, content) -> None:
        """
        Handles the orders of a player.

        Args:
            client: The client.
            channel: The channel.
            action: The action.
            content: The orders.
        """
        logger.debug('_game_message_received action: %s, content:%s', action, content)
        if action == identifiers.M.GAME_TURN_PROCESS_REQUEST:
            nation = self._server_turn_processor.get_nation(client)
            if nation is None:
                logger.warning('client %s does not play a nation, ignoring its orders', client.client_id)
                return
            if content.nation != nation:
                logger.warning('client %s plays nation %s but sent orders for nation %s, using %s', client.client_id,
                               nation, content.nation, nation)
            self._server_turn_processor.client_turn_ended(client, content.to_runtime(nation))

    def _system_messages(self, client: ServerNetworkClient, channel: identifiers.C, action: identifiers.M, content) -> None:
        """
        Handles the requests of a local client to save or load a game. The server manager handles the other system
        messages.

        Args:
            client: The requesting client.
            channel: The channel to answer on.
            action: The action.
            content: The request.
        """
        if action == identifiers.M.GAME_SAVE_REQUEST:
            self._save_game(client, channel, content.file_name)

        elif action == identifiers.M.GAME_LOAD_REQUEST:
            self._load_game(client, channel, content)

    def _save_game(self, client: ServerNetworkClient, channel: identifiers.C, file_name: str) -> None:
        """
        Save the running game and tell the client whether that worked.

        Args:
            client: The requesting client.
            channel: The channel to answer on.
            file_name: The file to save to.
        """
        try:
            scenario = self._server_turn_processor.get_scenario()
            if scenario is None:
                raise ValueError('No game is running.')
            scenario_files.save_scenario(scenario, file_name)
        except scenario_files.SCENARIO_ERRORS as error:
            logger.warning('client %s: game not saved to %r, %r', client.client_id, file_name, error)
            client.send(channel, identifiers.M.GAME_SAVE_REFUSED, messages.GameSaveRefused(file_name=file_name))
            return
        client.send(channel, identifiers.M.GAME_SAVE_RESPONSE, messages.GameSaveResponse(file_name=file_name))

    def _load_game(self, client: ServerNetworkClient, channel: identifiers.C, request: messages.GameLoadRequest) -> None:
        """
        Start a scenario or saved game with the client as its player. The running game is only replaced once the new
        one is completely prepared; if that fails, the request is refused and the running game goes on.

        Args:
            client: The requesting client.
            channel: The channel to answer on.
            request: The scenario or saved game and the nation of the player.
        """
        try:
            server_scenario, response = self._prepare_game(request)
        except scenario_files.SCENARIO_ERRORS as error:
            logger.warning('client %s: game not loaded, %r', client.client_id, error)
            client.send(channel, identifiers.M.GAME_LOAD_REFUSED,
                        messages.GameLoadRefused(scenario=request.scenario, file_name=request.file_name))
            return

        self._server_turn_processor.set_scenario(server_scenario)
        self._server_turn_processor.set_player(client, response.nation)
        client.send(channel, identifiers.M.GAME_LOAD_RESPONSE, response)

    @staticmethod
    def _prepare_game(request: messages.GameLoadRequest) -> tuple[Scenario, messages.GameLoadResponse]:
        """
        Read a scenario or saved game and assemble the answer for its player.

        Args:
            request: The scenario or saved game and the nation of the player.

        Returns:
            The scenario and the answer.

        Raises:
            SCENARIO_ERRORS: If the scenario cannot be read, does not have the nation of the player or has a nation
                without a capital.
        """
        if request.scenario is not None:
            file_name = server_lobby.core_scenario_file(request.scenario)
        else:
            file_name = request.file_name
        server_scenario = scenario_files.load_scenario(file_name, paths.SCENARIO_RULESET_FOLDER)
        server_scenario.check_capitals()
        starting_workers.place_starting_workforces(server_scenario)

        nation = request.nation
        if nation is None:
            nation = server_scenario.get_player_nation()
            logger.info('use player nation %s from the file', nation)
        if nation not in server_scenario.nations():
            raise ValueError('The scenario has no nation {!r}.'.format(nation))
        server_scenario.set_player_nation(nation)

        scenario_base = nation_view.get_scenario_base_for_nation(server_scenario, nation)
        return server_scenario, messages.GameLoadResponse(
            nation=nation, scenario=messages.ScenarioState.from_scenario_base(scenario_base))
