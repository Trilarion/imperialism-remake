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
Workers that build structures on resources: farmers, foresters, ranchers and miners.
"""

from imperialism_remake.domain.enums import TerrainResourceType, WorkforceAction
from imperialism_remake.domain.orders import TurnPlanned
from imperialism_remake.domain.scenario import Scenario
from imperialism_remake.domain.workers.improvements import IMPROVEMENTS
from imperialism_remake.domain.workers.workforce_common import WorkforceCommon
from imperialism_remake.domain.workforce import Workforce


class WorkforceImprover(WorkforceCommon):
    """
    A worker that builds and upgrades the structure of its type (see improvements).
    """

    def __init__(self, server_scenario: Scenario, turn_planned: TurnPlanned, workforce: Workforce) -> None:
        """
        Initialize the instance.

        Args:
            server_scenario: The scenario.
            turn_planned: The orders of the nation.
            workforce: The worker, of a type that has an improvement.
        """
        super().__init__(server_scenario, turn_planned, workforce)
        self._improvement = IMPROVEMENTS[workforce.get_type()]

    def is_action_allowed(self, new_row: int, new_column: int, workforce_action: WorkforceAction) -> bool:
        """
        Return whether an action is allowed.

        Args:
            new_row: Row of the target tile.
            new_column: Column of the target tile.
            workforce_action: The action.

        Returns:
            Whether the worker can do it.
        """
        if not super().is_action_allowed(new_row, new_column, workforce_action):
            return False
        return workforce_action != WorkforceAction.DUTY_ACTION or self._can_build_or_upgrade(new_row, new_column)

    def _can_build_or_upgrade(self, row: int, column: int) -> bool:
        """
        Return whether the nation has the technology for the next level of the structure on a tile.

        Args:
            row: Row of the tile.
            column: Column of the tile.

        Returns:
            Whether the worker can build or upgrade.
        """
        level = 0
        for structure in self._server_scenario.get_structures_at(row, column) or []:
            if structure.get_type() == self._improvement.structure_type:
                if not structure.can_upgrade():
                    return False
                level = structure.get_level()
                break

        resource = self._known_resource(row, column)
        # 0 for no resource
        technologies = self._improvement.technologies.get(TerrainResourceType(resource), ()) if resource else ()
        return level < len(technologies) and self._is_tech_allowed_on_map(technologies[level])

    def _known_resource(self, row: int, column: int) -> int:
        """
        Return the terrain resource of a tile, as far as the nation needs to know it for this work.

        Args:
            row: Row of the tile.
            column: Column of the tile.

        Returns:
            The value of the TerrainResourceType, 0 if there is none or it was not found yet.
        """
        if not self._improvement.needs_prospecting:
            return self._server_scenario.terrain_resource_at(column, row)
        # a tile has one prospected resource at most
        return next(iter(self._server_scenario.get_nation_prospector_resource_state(
            self._workforce.get_nation(), row, column)))
