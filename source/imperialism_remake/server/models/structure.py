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
Provide structure functionality.
"""

import uuid

from imperialism_remake.server.models.structure_type import StructureType


class Structure:
    """
    Represent structure.
    """
    def __init__(self, structure_id: uuid.UUID, row: int, column: int, structure_type: StructureType, raw_resource_type,
                 max_level) -> None:
        """
        Initialize the instance.

        Args:
            structure_id: Value used for structure id.
            row: Value used for row.
            column: Value used for column.
            structure_type: Value used for structure type.
            raw_resource_type: Value used for raw resource type.
            max_level: Value used for max level.
        """
        self._structure_id = structure_id
        self._structure_type = structure_type

        self._row = row
        self._column = column

        self._level = 1
        self._max_level = max_level

        self._raw_resource_type = raw_resource_type

        # overriden in inherited workforce class implementations
        self._build_expenses = None

    def get_id(self) -> uuid.UUID:
        """
        Return id.

        Returns:
            Result produced by this operation.
        """
        return self._structure_id

    def get_type(self) -> StructureType:
        """
        Return type.

        Returns:
            Result produced by this operation.
        """
        return self._structure_type

    def get_position(self) -> tuple[int, int]:
        """
        Return the structure's row and column.

        Returns:
            Row and column.
        """
        return self._row, self._column

    def get_level(self) -> int:
        """
        Return level.

        Returns:
            Result produced by this operation.
        """
        return self._level

    def set_level(self, level: int) -> None:
        """
        Set the level, for example when loading a scenario.

        Args:
            level: New level, from 1 to the maximal level.
        """
        if not 1 <= level <= self._max_level:
            raise ValueError('Level {} is not between 1 and {}.'.format(level, self._max_level))
        self._level = level

    def get_max_level(self) -> int:
        """
        Return the maximal level.

        Returns:
            Maximal level.
        """
        return self._max_level

    def get_raw_resource_type(self):
        """
        Return raw resource type.

        Returns:
            Result produced by this operation.
        """
        return self._raw_resource_type

    def can_upgrade(self) -> bool:
        """
        Return whether upgrade.

        Returns:
            Result produced by this operation.
        """
        if self._level >= self._max_level:
            return False
        return True

    def upgrade(self) -> None:
        """
        Perform the upgrade operation.
        """
        if self.can_upgrade():
            self._level += 1
