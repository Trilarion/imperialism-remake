"""
Provide workforce functionality.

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
import uuid

from imperialism_remake.server.models.workforce_action import WorkforceAction
from imperialism_remake.server.models.workforce_type import WorkforceType


class Workforce:
    """
    Represent workforce.
    """
    def __init__(self, workforce_id: uuid.UUID, row: int, column: int, nation, workforce_type: WorkforceType) -> None:
        """
        Initialize the instance.

        Args:
            workforce_id: Value used for workforce id.
            row: Value used for row.
            column: Value used for column.
            nation: Value used for nation.
            workforce_type: Value used for workforce type.
        """
        self._workforce_id = workforce_id
        self._workforce_type = workforce_type
        self._workforce_action = WorkforceAction.STAND
        self._nation = nation

        self._row = row
        self._column = column
        self._new_row = row
        self._new_column = column

    def get_nation(self):
        """
        Return nation.

        Returns:
            Result produced by this operation.
        """
        return self._nation

    def get_id(self) -> uuid.UUID:
        """
        Return id.

        Returns:
            Result produced by this operation.
        """
        return self._workforce_id

    def get_type(self) -> WorkforceType:
        """
        Return type.

        Returns:
            Result produced by this operation.
        """
        return self._workforce_type

    def get_action(self) -> WorkforceAction:
        """
        Return action.

        Returns:
            Result produced by this operation.
        """
        return self._workforce_action

    def get_new_position(self) -> tuple[int, int]:
        """
        Return the destination row and column for the workforce's planned action.

        Returns:
            Destination row and column.
        """
        return self._new_row, self._new_column

    def get_current_position(self) -> tuple[int, int]:
        """
        Return the workforce's current row and column.

        Returns:
            Current row and column.
        """
        return self._row, self._column

    def plan_action(self, new_row: int, new_column: int, workforce_action: WorkforceAction) -> None:
        """
        Perform the plan action operation.

        Args:
            new_row: Value used for new row.
            new_column: Value used for new column.
            workforce_action: Value used for workforce action.
        """
        self._workforce_action = workforce_action
        self._new_row = new_row
        self._new_column = new_column

    def cancel_action(self) -> None:
        """
        Perform the cancel action operation.
        """
        self._workforce_action = WorkforceAction.STAND
        self._new_row = self._row
        self._new_column = self._column
