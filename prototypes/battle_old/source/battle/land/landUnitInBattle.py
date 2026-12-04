"""
Provide land unit in battle functionality.

Copyright (c) 2026 The Imperialism Remake team
"""

#!/usr/bin/python3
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

from prototypes.battle.source.unit.landUnit import LandUnit


class LandUnitInBattle(LandUnit):

    """
    Represent land unit in battle.
    """
    def __init__(self, dead, status, retreat, moral, unit_strength, experience_level, unit_type, nation) -> None:
        """
        function __init__

        Args:
            dead: bool
            status: str {'Charge', 'Shoot', 'Stand'}
            retreat: bool
            moral: int range(0,100)
            unit_strength: int range(0,100)
            experience_level: int range(1,5)
            unit_type: LandUnitType
            nation: Nation

        Raises:
            ValueError: Raised when the operation cannot complete.
        """
        super().__init__(moral, unit_strength, experience_level, unit_type, nation)
        if not isinstance(dead, bool):
            raise ValueError('dead must be a boolean')
        if not isinstance(retreat, bool):
            raise ValueError('retreat must be a boolean')
        if not isinstance(status, str) or (status != 'Charge' and status != 'Shoot' and status != 'Stand'):
            raise ValueError('status must be a str in {\'Charge\', \'Shoot\', \'Stand\'}')
        self.dead = dead
        self.status = status
        self.retreat = retreat
        self.move_used = 0
        self.has_shoot = False

    # operations
    def can_shoot(self, unit) -> None:
        """
        function can_shoot

                returns boolean

        Args:
            unit: LandUnit

        Raises:
            NotImplementedError: Raised when the operation cannot complete.
        """
        raise NotImplementedError()

    def shoot(self, unit) -> None:
        """
        function shoot

                returns boolean

        Args:
            unit: LandUnit

        Raises:
            NotImplementedError: Raised when the operation cannot complete.
        """
        raise NotImplementedError()

    def can_move_to(self, field) -> None:
        """
        function can_move_to

                returns boolean

        Args:
            field: LandBattleField

        Raises:
            NotImplementedError: Raised when the operation cannot complete.
        """
        raise NotImplementedError()

    def move_to(self, field) -> None:
        """
        function move_to

                returns boolean

        Args:
            field: LandBattleField

        Raises:
            NotImplementedError: Raised when the operation cannot complete.
        """
        raise NotImplementedError()

    def increase_moral(self) -> None:
        """
        function increase_moral

                returns boolean

        Raises:
            NotImplementedError: Raised when the operation cannot complete.
        """
        raise NotImplementedError()

    def play_turn(self) -> None:
        """
        function play_turn

                returns

        Raises:
            NotImplementedError: Raised when the operation cannot complete.
        """
        raise NotImplementedError()

    def __str__(self) -> str:
        """
        function __str__

                returns string

        Returns:
            Result produced by this operation.
        """
        return "{info}{dead}".format(info=super().__str__(), dead=" (killed)" if self.dead else "")

    def print_to_text_edit(self, font, text_edit) -> None:
        """
        function print_to_text_edit

                returns

        Args:
            font: QFont
            text_edit: QTextEdit

        Raises:
            NotImplementedError: Raised when the operation cannot complete.
        """
        raise NotImplementedError()
