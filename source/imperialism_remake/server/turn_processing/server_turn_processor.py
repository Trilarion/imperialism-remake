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
Provide server turn processor functionality.
"""

import copy
import logging
import uuid

from imperialism_remake.server.models.materials import Materials
from imperialism_remake.server.models.prospector_resource_state import ProspectorResourceState
from imperialism_remake.server.models.raw_resource_type import RawResourceType
from imperialism_remake.server.models.structure import Structure
from imperialism_remake.server.models.structure_type import StructureType
from imperialism_remake.server.models.turn_result import TurnResult
from imperialism_remake.server.models.workforce import Workforce
from imperialism_remake.server.models.workforce_action import WorkforceAction
from imperialism_remake.server.models.workforce_type import WorkforceType
from imperialism_remake.server.turn_processing import order_validator
from imperialism_remake.server.turn_processing.resource_calculator import ResourceCalculator
from imperialism_remake.server.workforce.workforce_price import WorkforcePrice

logger: logging.Logger = logging.getLogger(__name__)


class ServerTurnProcessor:
    """
    Processes the turns of the running game.

    Clients become players when they are assigned a nation. A turn is processed once every player has sent its
    orders; afterwards the orders are cleared and the next turn waits for every player again.
    """
    def __init__(self) -> None:
        """
        Initialize the instance.
        """
        # client id -> (client, nation) of the clients that play a nation
        self._players = {}
        # client id -> planned turn of the current turn
        self._clients_turn_planned = {}
        self._turn_processing_finished_event_handler = None
        self._server_scenario = None
        # (row, column, structure type) of the structures built or upgraded in the turn being processed
        self._developed_structures = set()

    def set_scenario(self, server_scenario) -> None:
        """
        Set the scenario of the running game. A new game has no players yet.

        Args:
            server_scenario: The scenario.
        """
        self._server_scenario = server_scenario
        self._players = {}
        self._clients_turn_planned = {}

    def set_player(self, client, nation) -> None:
        """
        Make a client the player of a nation. A client plays one nation; a nation played by another client so far
        is taken over.

        Args:
            client: The client.
            nation: The nation.
        """
        for client_id, (other_client, other_nation) in list(self._players.items()):
            if other_nation == nation and client_id != client.client_id:
                logger.info('nation %s moves from client %s to client %s', nation, client_id, client.client_id)
                self._remove_player(client_id)
        self._players[client.client_id] = (client, nation)
        # orders given for another nation do not count
        self._clients_turn_planned.pop(client.client_id, None)
        logger.info('client %s plays nation %s', client.client_id, nation)

    def get_nation(self, client):
        """
        Return the nation a client plays.

        Args:
            client: The client.

        Returns:
            The nation, None if the client does not play.
        """
        player = self._players.get(client.client_id)
        return player[1] if player is not None else None

    def remove_client(self, client) -> None:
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

    def get_scenario(self):
        """
        Return scenario.

        Returns:
            Result produced by this operation.
        """
        return self._server_scenario

    def client_turn_ended(self, client, turn_planned) -> None:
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
        self._clients_turn_planned[client.client_id] = order_validator.validate_orders(self._server_scenario,
                                                                                       turn_planned)
        self._process_turn_if_complete()

    def set_turn_processing_finished_event_handler(self, turn_processing_finished_event_handler) -> None:
        """
        Set turn processing finished event handler.

        Args:
            turn_processing_finished_event_handler: Value used for turn processing finished event handler.
        """
        self._turn_processing_finished_event_handler = turn_processing_finished_event_handler

    def _remove_player(self, client_id) -> None:
        """
        Remove a player and its orders.

        Args:
            client_id: Id of the client.
        """
        del self._players[client_id]
        self._clients_turn_planned.pop(client_id, None)

    def _process_turn_if_complete(self) -> None:
        """
        Process the turn if there are players and all of them have sent their orders.
        """
        if self._players and set(self._clients_turn_planned) == set(self._players):
            self._process_turn()

    def _process_turn(self) -> None:
        """
        Process turn, send the results to the players and clear the orders.
        """
        logger.debug('_process_turn for %s players', len(self._players))

        old_roads = copy.deepcopy(self._server_scenario.get_roads())
        old_structures = copy.deepcopy(self._server_scenario.get_structures())

        self._process_common_turn_result()
        for client, nation_id in list(self._players.values()):

            self._calculate_nation_asset(nation_id, old_roads, old_structures)

            self._process_personal_turn_result(client)

            scenario_base_for_nation = self._server_scenario.get_scenario_base_for_nation(nation_id)
            self._turn_processing_finished_event_handler(client, TurnResult(scenario_base_for_nation))

        self._clients_turn_planned = {}

    def _process_personal_turn_result(self, client) -> None:
        """
        Process personal turn result.

        Args:
            client: Value used for client.
        """
        def __add_to_nation_asset(asset, asset_type, price) -> None:
            """
            Add to nation asset.

            Args:
                asset: Value used for asset.
                asset_type: Value used for asset type.
                price: Value used for price.
            """
            for name, value in price[asset_type].items():
                asset[name] += value

        nation_id = self._clients_turn_planned[client.client_id].get_nation()

        old_workforces = self._clients_turn_planned[client.client_id].get_workforces()
        for k, w in old_workforces.items():
            r, c = w.get_new_position()

            if w.get_action() == WorkforceAction.DISBAND:
                price = WorkforcePrice.get_price(w)
                __add_to_nation_asset(self._server_scenario.get_nation_asset(nation_id).get_raw_resources(),
                                      RawResourceType, price)
                __add_to_nation_asset(self._server_scenario.get_nation_asset(nation_id).get_materials(),
                                      Materials, price)

                self._server_scenario.get_nation_asset(nation_id).delete_workforce(w)
                continue

            if w.get_action() == WorkforceAction.DUTY_ACTION:
                if w.get_type() == WorkforceType.PROSPECTOR:
                    self._process_prospector(nation_id, c, r)

            # move worker to new position
            new_workforce = Workforce(w.get_id(), r, c, w.get_nation(), w.get_type())
            if w.get_action() == WorkforceAction.SLEEP:
                new_workforce.plan_action(r, c, WorkforceAction.SLEEP)
            self._server_scenario.get_nation_asset(nation_id).add_or_update_workforce(new_workforce)

    def _process_common_turn_result(self) -> None:
        """
        Process common turn result.
        """
        self._developed_structures.clear()
        for turn_planned in self._clients_turn_planned.values():
            old_workforces = turn_planned.get_workforces()

            for k, w in old_workforces.items():
                r, c = w.get_new_position()

                if w.get_action() == WorkforceAction.DUTY_ACTION:
                    if w.get_type() == WorkforceType.ENGINEER:
                        self._process_engineer(c, r, w)
                    elif w.get_type() == WorkforceType.FORESTER:
                        self._process_forester(c, r)
                    elif w.get_type() == WorkforceType.FARMER:
                        self._process_farmer(c, r)
                    elif w.get_type() == WorkforceType.MINER:
                        self._process_miner(c, r)
                    elif w.get_type() == WorkforceType.RANCHER:
                        self._process_rancher(c, r)

    def _calculate_nation_asset(self, nation_id, old_roads, old_structures) -> None:
        """
        Calculate nation asset.

        Args:
            nation_id: Value used for nation id.
            old_roads: Value used for old roads.
            old_structures: Value used for old structures.
        """
        logger.debug('_calculate_nation_asset nation_id:%s', nation_id)

        resource_calculator = ResourceCalculator(self._server_scenario, nation_id, old_roads, old_structures)
        resource_calculator.calculate()
        resource_calculator.update_raw_resources(self._server_scenario.get_nation_asset(nation_id).get_raw_resources())

    def _build_or_upgrade(self, row, column, structure_type, raw_resource_type, max_level) -> None:
        """
        Upgrade the structure of this type on a tile by one level or build it if there is none. A structure develops
        only once per turn, even if workers of several nations work on it.

        Args:
            row: Row of the tile.
            column: Column of the tile.
            structure_type: The type of the structure.
            raw_resource_type: The raw resource a new structure delivers, None for none.
            max_level: The maximal level of a new structure.
        """
        key = (row, column, structure_type)
        if key in self._developed_structures:
            return
        self._developed_structures.add(key)

        for structure in self._server_scenario.get_structures_at(row, column) or []:
            if structure.get_type() == structure_type:
                structure.upgrade()
                return
        self._server_scenario.add_structure(
            row, column, Structure(uuid.uuid4(), row, column, structure_type, raw_resource_type, max_level))

    def _process_engineer(self, c, r, w) -> None:
        """
        Process engineer.

        Args:
            c: Value used for c.
            r: Value used for r.
            w: Value used for w.
        """
        logger.debug('_process_engineer c:%s, r:%s', c, r)

        # add roads
        old_r, old_c = w.get_current_position()
        if old_r != r or old_c != c:
            self._server_scenario.add_road((r, c), (old_r, old_c))

        # add structures
        if old_r == r and old_c == c:
            self._build_or_upgrade(r, c, StructureType.WAREHOUSE, None, 1)

    def _process_forester(self, c, r) -> None:
        """
        Process forester.

        Args:
            c: Value used for c.
            r: Value used for r.
        """
        logger.debug('_process_forester c:%s, r:%s', c, r)

        # add structures
        self._build_or_upgrade(r, c, StructureType.LOGGING, self._server_scenario.get_raw_resource_type(r, c), 3)

    def _process_farmer(self, c, r) -> None:
        """
        Process farmer.

        Args:
            c: Value used for c.
            r: Value used for r.
        """
        logger.debug('_process_farmer c:%s, r:%s', c, r)

        # add structures
        self._build_or_upgrade(r, c, StructureType.FARM_ELEVATOR, self._server_scenario.get_raw_resource_type(r, c), 3)

    def _process_prospector(self, nation_id, c, r) -> None:
        """
        Process prospector.

        Args:
            nation_id: Value used for nation id.
            c: Value used for c.
            r: Value used for r.
        """
        logger.debug('_process_prospector c:%s, r:%s', c, r)
        terrain_resource = self._server_scenario.terrain_resource_at(c, r)
        if terrain_resource > 0:
            self._server_scenario.set_nation_prospector_resource_state(nation_id, r, c, terrain_resource,
                                                                       ProspectorResourceState.REVEALED)

    def _process_miner(self, c, r) -> None:
        """
        Process miner.

        Args:
            c: Value used for c.
            r: Value used for r.
        """
        logger.debug('_process_miner c:%s, r:%s', c, r)

        # add structures
        self._build_or_upgrade(r, c, StructureType.MINE, self._server_scenario.get_raw_resource_type(r, c), 3)

    def _process_rancher(self, c, r) -> None:
        """
        Process rancher.

        Args:
            c: Value used for c.
            r: Value used for r.
        """
        logger.debug('_process_rancher c:%s, r:%s', c, r)

        # add structures
        self._build_or_upgrade(r, c, StructureType.RANCH, self._server_scenario.get_raw_resource_type(r, c), 3)
