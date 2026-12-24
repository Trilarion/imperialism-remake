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
The running game with its players.
"""

import logging

from imperialism_remake.domain.orders import TurnPlanned
from imperialism_remake.domain.scenario import Scenario
from imperialism_remake.protocol import identifiers, messages
from imperialism_remake.server.server_network_client import ServerNetworkClient
from imperialism_remake.server.turn_processing import nation_view, order_validator
from imperialism_remake.server.turn_processing.turn_engine import TurnEngine

logger: logging.Logger = logging.getLogger(__name__)


class GameSession:
    """
    Knows the scenario and the players of the running game and collects their orders.

    Clients become players when they are assigned a nation. A turn is processed once every player has sent its
    orders; afterwards the orders are cleared and the next turn waits for every player again.
    """

    def __init__(self) -> None:
        """
        Start without a game.
        """
        self._scenario: Scenario | None = None
        # client id -> (client, nation) of the clients that play a nation
        self._players: dict[int, tuple[ServerNetworkClient, int]] = {}
        # client id -> orders for the current turn
        self._orders: dict[int, TurnPlanned] = {}

    def set_scenario(self, scenario: Scenario | None) -> None:
        """
        Set the scenario of the running game. A new game has no players yet.

        Args:
            scenario: The scenario, None to end the game.
        """
        self._scenario = scenario
        self._players = {}
        self._orders = {}

    def get_scenario(self) -> Scenario | None:
        """
        Return the scenario of the running game.

        Returns:
            The scenario, None if no game is running.
        """
        return self._scenario

    def set_player(self, client: ServerNetworkClient, nation: int) -> None:
        """
        Make a client the player of a nation. A client plays one nation; a nation played by another client so far
        is taken over.

        Args:
            client: The client.
            nation: The nation.
        """
        for client_id, (_, other_nation) in list(self._players.items()):
            if other_nation == nation and client_id != client.client_id:
                logger.info('nation %s moves from client %s to client %s', nation, client_id, client.client_id)
                self._remove_player(client_id)
        self._players[client.client_id] = (client, nation)
        # orders given for another nation do not count
        self._orders.pop(client.client_id, None)
        logger.info('client %s plays nation %s', client.client_id, nation)

    def get_nation(self, client: ServerNetworkClient) -> int | None:
        """
        Return the nation a client plays.

        Args:
            client: The client.

        Returns:
            The nation, None if the client does not play.
        """
        player = self._players.get(client.client_id)
        return player[1] if player is not None else None

    def remove_client(self, client: ServerNetworkClient) -> None:
        """
        Remove a client, for example after it disconnected. If the remaining players have all sent their orders, the
        turn is processed.

        Args:
            client: The client.
        """
        if client.client_id not in self._players:
            return
        self._remove_player(client.client_id)
        logger.info('player %s removed', client.client_id)
        self._process_turn_if_complete()

    def client_turn_ended(self, client: ServerNetworkClient, turn_planned: TurnPlanned) -> None:
        """
        A client sent its orders for this turn. Orders of clients that do not play are ignored, new orders of a
        player replace its earlier ones of the same turn. Orders that the rules do not allow are dropped.

        Args:
            client: The client.
            turn_planned: The orders, for the nation of the client.
        """
        logger.debug('client_turn_ended: %s', client)
        if client.client_id not in self._players:
            logger.warning('client %s does not play a nation, ignoring its orders', client.client_id)
            return
        self._orders[client.client_id] = order_validator.validate_orders(self._scenario, turn_planned)
        self._process_turn_if_complete()

    def _remove_player(self, client_id: int) -> None:
        """
        Remove a player and its orders.

        Args:
            client_id: Id of the client.
        """
        del self._players[client_id]
        self._orders.pop(client_id, None)

    def _process_turn_if_complete(self) -> None:
        """
        Process the turn if there are players and all of them have sent their orders. Every player gets the result for
        its nation.
        """
        if not self._players or set(self._orders) != set(self._players):
            return
        logger.debug('process the turn of %s players', len(self._players))

        orders = {turn_planned.get_nation(): turn_planned for turn_planned in self._orders.values()}
        self._orders = {}
        TurnEngine(self._scenario).process_turn(orders)
        for client, nation in list(self._players.values()):
            scenario_base = nation_view.get_scenario_base_for_nation(self._scenario, nation)
            client.send(identifiers.C.GAME, identifiers.M.GAME_TURN_PROCESS_RESPONSE,
                        messages.TurnResultContent(scenario=messages.ScenarioState.from_scenario_base(scenario_base)))
