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
Provide workforce common functionality.
"""

import uuid

from imperialism_remake.server.models.technology_type import TechnologyType
from imperialism_remake.server.models.turn_planned import TurnPlanned
from imperialism_remake.server.models.workforce_action import WorkforceAction
from imperialism_remake.server.models.workforce_type import WorkforceType
from imperialism_remake.server.server_scenario import ServerScenario


class WorkforceCommon:
    """
    Represent workforce common.
    """
    def __init__(self, server_scenario: ServerScenario, turn_planned: TurnPlanned, workforce,
                 tech_to_structure_level_map) -> None:
        """
        Initialize the instance.

        Args:
            server_scenario: Value used for server scenario.
            turn_planned: Value used for turn planned.
            workforce: Value used for workforce.
            tech_to_structure_level_map: Value used for tech to structure level map.
        """
        self._workforce = workforce
        self._server_scenario = server_scenario
        self._turn_planned = turn_planned
        self._tech_to_structure_level_map = tech_to_structure_level_map

    def is_action_allowed(self, new_row: int, new_column: int, workforce_action: WorkforceAction) -> bool:
        """
        Return whether action allowed.

        Args:
            new_row: Value used for new row.
            new_column: Value used for new column.
            workforce_action: Value used for workforce action.

        Returns:
            Result produced by this operation.
        """
        if not self._server_scenario.is_land_at(new_column, new_row):
            return False

        # other actions do not have a target, they stay possible for a worker that is already on foreign land
        if workforce_action in (WorkforceAction.MOVE, WorkforceAction.DUTY_ACTION) \
                and not self._is_own_land(new_row, new_column):
            return False

        # new workers are only in the planned turn, workers without orders only in the nation asset
        nation_asset = self._server_scenario.get_nation_asset(self._turn_planned.get_nation())
        workforces = {**nation_asset.get_workforces(), **self._turn_planned.get_workforces()}
        for w_id, workforce in workforces.items():
            if w_id != self.get_id():
                w_row, w_col = workforce.get_new_position()
                if new_row == w_row and new_column == w_col:
                    return False

        return True

    def _is_own_land(self, row: int, column: int) -> bool:
        """
        Return whether workers of the nation may enter a tile and work there, that is whether the nation owns it.

        Args:
            row: Row of the tile.
            column: Column of the tile.

        Returns:
            Whether the tile belongs to the nation.
        """
        return self._server_scenario.nation_at(row, column) == self._turn_planned.get_nation()

    def get_name(self) -> str:
        """
        Return name.

        Returns:
            Result produced by this operation.
        """
        return self._server_scenario.rules.workforce(self.get_type()).name

    def plan_action(self, new_row: int, new_column: int, workforce_action: WorkforceAction) -> None:
        """
        Perform the plan action operation.

        Args:
            new_row: Value used for new row.
            new_column: Value used for new column.
            workforce_action: Value used for workforce action.
        """
        if self.is_action_allowed(new_row, new_column, workforce_action):
            self._workforce.plan_action(new_row, new_column, workforce_action)

            self._turn_planned.add_workforce(self._workforce)
        else:
            if workforce_action == WorkforceAction.DUTY_ACTION:
                if self.is_action_allowed(new_row, new_column, WorkforceAction.MOVE):
                    self._workforce.plan_action(new_row, new_column, WorkforceAction.MOVE)

                    self._turn_planned.add_workforce(self._workforce)

    def cancel_action(self) -> None:
        """
        Perform the cancel action operation.
        """
        self._workforce.cancel_action()

        self._turn_planned.remove_workforce(self._workforce)

    def _is_tech_allowed_on_map(self, technology_type: TechnologyType) -> bool:
        """
        Return whether tech allowed on map.

        Args:
            technology_type: Value used for technology type.

        Returns:
            Result produced by this operation.
        """
        return self._server_scenario.is_technology_available(technology_type)

    def _can_build_or_upgrade(self, new_column, new_row, workforce_action, structure_type):
        """
        Return whether build or upgrade.

        Args:
            new_column: Value used for new column.
            new_row: Value used for new row.
            workforce_action: Value used for workforce action.
            structure_type: Value used for structure type.

        Returns:
            Result produced by this operation.
        """
        if workforce_action == WorkforceAction.DUTY_ACTION:
            terrain_resource_type = self._server_scenario.terrain_resource_at(new_column, new_row)
            structures = self._server_scenario.get_structures_at(new_row, new_column)
            if structures is not None:
                for structure in structures:
                    if structure.get_type() == structure_type:
                        return structure.can_upgrade() and self._is_upgrade_allowed(terrain_resource_type,
                                                                                    structure.get_level())
            return self._is_upgrade_allowed(terrain_resource_type, 0)
        return True

    def _is_upgrade_allowed(self, terrain_resource_type, current_level):
        """
        Return whether upgrade allowed.

        Args:
            terrain_resource_type: Value used for terrain resource type.
            current_level: Value used for current level.

        Returns:
            Result produced by this operation.
        """
        if terrain_resource_type not in self._tech_to_structure_level_map:
            return False
        if current_level + 1 not in self._tech_to_structure_level_map[terrain_resource_type]:
            return False

        return self._is_tech_allowed_on_map(self._tech_to_structure_level_map[terrain_resource_type][current_level + 1])

    def get_id(self) -> uuid.UUID:
        """
        Return id.

        Returns:
            Result produced by this operation.
        """
        return self._workforce.get_id()

    def get_type(self) -> WorkforceType:
        """
        Return type.

        Returns:
            Result produced by this operation.
        """
        return self._workforce.get_type()

    def get_action(self) -> WorkforceAction:
        """
        Return action.

        Returns:
            Result produced by this operation.
        """
        return self._workforce.get_action()

    def get_new_position(self) -> tuple[int, int]:
        """
        Return the destination row and column for the workforce's planned action.

        Returns:
            Destination row and column.
        """
        return self._workforce.get_new_position()

    def get_current_position(self) -> tuple[int, int]:
        """
        Return the workforce's current row and column.

        Returns:
            Current row and column.
        """
        return self._workforce.get_current_position()
