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
Calculates the turns of a game.
"""

import copy
import logging
import uuid

from imperialism_remake.domain.enums import (
    Materials,
    ProspectorResourceState,
    RawResourceType,
    StructureType,
    WorkforceAction,
    WorkforceType,
)
from imperialism_remake.domain.orders import TurnPlanned
from imperialism_remake.domain.scenario import Scenario
from imperialism_remake.domain.structure import Structure
from imperialism_remake.domain.workers.workforce_price import WorkforcePrice
from imperialism_remake.domain.workforce import Workforce
from imperialism_remake.server.turn_processing.resource_calculator import ResourceCalculator

logger: logging.Logger = logging.getLogger(__name__)


class TurnEngine:
    """
    Applies the orders of the nations to the scenario of a game. It knows neither players nor clients.
    """

    def __init__(self, scenario: Scenario) -> None:
        """
        Initialize the instance.

        Args:
            scenario: The scenario of the game, every turn changes it.
        """
        self._scenario = scenario
        # (row, column, structure type) of the structures built or upgraded in the turn being processed
        self._developed_structures = set()

    def process_turn(self, orders: dict[int, TurnPlanned]) -> None:
        """
        Process a turn. Nations collect with the roads and structures from before the turn. Nations without orders do
        nothing, they do not even collect.

        Args:
            orders: The orders by nation, only orders that are allowed (see order_validator).
        """
        logger.debug('process_turn for nations %s', list(orders))

        old_roads = copy.deepcopy(self._scenario.get_roads())
        old_structures = copy.deepcopy(self._scenario.get_structures())

        self._develop_land(orders)
        for nation, turn_planned in orders.items():
            self._collect_resources(nation, old_roads, old_structures)
            self._update_workers(nation, turn_planned)

    def _develop_land(self, orders: dict[int, TurnPlanned]) -> None:
        """
        Build and upgrade the roads and structures ordered by all nations.

        Args:
            orders: The orders by nation.
        """
        self._developed_structures.clear()
        for turn_planned in orders.values():
            for w in turn_planned.get_workforces().values():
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

    def _collect_resources(self, nation: int, old_roads, old_structures) -> None:
        """
        Add the resources that a nation collects in this turn to its assets.

        Args:
            nation: The nation.
            old_roads: The roads before the turn.
            old_structures: The structures before the turn.
        """
        resource_calculator = ResourceCalculator(self._scenario, nation, old_roads, old_structures)
        resource_calculator.calculate()
        resource_calculator.update_raw_resources(self._scenario.get_nation_asset(nation).get_raw_resources())

    def _update_workers(self, nation: int, turn_planned: TurnPlanned) -> None:
        """
        Move or disband the workers of a nation and let its prospectors search.

        Args:
            nation: The nation.
            turn_planned: The orders of the nation.
        """
        asset = self._scenario.get_nation_asset(nation)
        for w in turn_planned.get_workforces().values():
            r, c = w.get_new_position()

            if w.get_action() == WorkforceAction.DISBAND:
                price = WorkforcePrice.get_price(w)
                for kind, amount in price[RawResourceType].items():
                    asset.get_raw_resources()[kind] += amount
                for kind, amount in price[Materials].items():
                    asset.get_materials()[kind] += amount
                asset.delete_workforce(w)
                continue

            if w.get_action() == WorkforceAction.DUTY_ACTION and w.get_type() == WorkforceType.PROSPECTOR:
                self._process_prospector(nation, c, r)

            # move worker to new position
            new_workforce = Workforce(w.get_id(), r, c, w.get_nation(), w.get_type())
            if w.get_action() == WorkforceAction.SLEEP:
                new_workforce.plan_action(r, c, WorkforceAction.SLEEP)
            asset.add_or_update_workforce(new_workforce)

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

        for structure in self._scenario.get_structures_at(row, column) or []:
            if structure.get_type() == structure_type:
                structure.upgrade()
                return
        self._scenario.add_structure(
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
            self._scenario.add_road((r, c), (old_r, old_c))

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
        self._build_or_upgrade(r, c, StructureType.LOGGING, self._scenario.get_raw_resource_type(r, c), 3)

    def _process_farmer(self, c, r) -> None:
        """
        Process farmer.

        Args:
            c: Value used for c.
            r: Value used for r.
        """
        logger.debug('_process_farmer c:%s, r:%s', c, r)

        # add structures
        self._build_or_upgrade(r, c, StructureType.FARM_ELEVATOR, self._scenario.get_raw_resource_type(r, c), 3)

    def _process_prospector(self, nation_id, c, r) -> None:
        """
        Process prospector.

        Args:
            nation_id: Value used for nation id.
            c: Value used for c.
            r: Value used for r.
        """
        logger.debug('_process_prospector c:%s, r:%s', c, r)
        terrain_resource = self._scenario.terrain_resource_at(c, r)
        if terrain_resource > 0:
            self._scenario.set_nation_prospector_resource_state(nation_id, r, c, terrain_resource,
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
        self._build_or_upgrade(r, c, StructureType.MINE, self._scenario.get_raw_resource_type(r, c), 3)

    def _process_rancher(self, c, r) -> None:
        """
        Process rancher.

        Args:
            c: Value used for c.
            r: Value used for r.
        """
        logger.debug('_process_rancher c:%s, r:%s', c, r)

        # add structures
        self._build_or_upgrade(r, c, StructureType.RANCH, self._scenario.get_raw_resource_type(r, c), 3)
