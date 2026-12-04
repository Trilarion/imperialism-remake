"""
Provide structure factory functionality.

Copyright (c) 2026 The Imperialism Remake team
"""

# Imperialism remake
# Copyright (C) The remake team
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

from imperialism_remake.server.models.structure_type import StructureType
from imperialism_remake.server.server_scenario import ServerScenario
from imperialism_remake.server.structures.structure_common import StructureCommon
from imperialism_remake.server.structures.structure_farm_elevator import StructureFarmElevator
from imperialism_remake.server.structures.structure_logging import StructureLogging
from imperialism_remake.server.structures.structure_mine import StructureMine
from imperialism_remake.server.structures.structure_ranch import StructureRanch
from imperialism_remake.server.structures.structure_warehouse import StructureWarehouse


class StructureFactory:
    """
    Represent structure factory.
    """
    @staticmethod
    def create_new_structure(server_scenario: ServerScenario, structure) -> StructureCommon:
        """
        Create new structure.

        Args:
            server_scenario: Value used for server scenario.
            structure: Value used for structure.

        Returns:
            Result produced by this operation.
        """
        if structure.get_type() == StructureType.FARM_ELEVATOR:
            return StructureFarmElevator(server_scenario, structure)
        elif structure.get_type() == StructureType.WAREHOUSE:
            return StructureWarehouse(server_scenario, structure)
        elif structure.get_type() == StructureType.LOGGING:
            return StructureLogging(server_scenario, structure)
        elif structure.get_type() == StructureType.MINE:
            return StructureMine(server_scenario, structure)
        elif structure.get_type() == StructureType.RANCH:
            return StructureRanch(server_scenario, structure)
