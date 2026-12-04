"""
Provide land unit functionality.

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

from PySide6 import QtCore
from PySide6 import QtGui
from PySide6 import QtWidgets

from prototypes.battle.source.nation.nation import Nation
from prototypes.battle.source.unit.landUnitType import LandUnitType


class LandUnit:
    """
    Class LandUnit
    """

    # constructor:
    def __init__(self, moral, unit_strength, experience_level, unit_type, nation) -> None:
        """
        function __init__

        Args:
            unit_strength: int range(0,100)
            experience_level: int range(1,5)
            unit_type: LandUnitType
            nation: Nation
            moral: Value used for moral.

        Raises:
            ValueError: Raised when the operation cannot complete.
        """
        if not isinstance(unit_strength, int) or unit_strength not in range(0, 101):
            raise ValueError('unit_strength must be an int in range(0,100)')
        if not isinstance(experience_level, int) or experience_level not in range(1, 5):
            raise ValueError('experience_level must be an int in range(1,5)')
        if not isinstance(unit_type, LandUnitType) or unit_type is None:
            raise ValueError('unit_type must be a LandUnitType instance and not null')
        if not isinstance(nation, Nation) or nation is None:
            raise ValueError('nation must be a Nation instance and not null')
        if not isinstance(moral, int) or moral not in range(0, 101):
            raise ValueError('moral must be an int in range(0,100)')
        self.unit_strength = unit_strength
        self.experience_level = experience_level
        self.unit_type = unit_type
        self.nation = nation
        self.moral = moral  # [0, 100]  # (int)

    # operations
    def increase_experience_level(self) -> None:
        """
        function increase_experience_level

                returns bool

        Raises:
            NotImplementedError: Raised when the operation cannot complete.
        """
        raise NotImplementedError()

    def draw(self, defending, status, scene, size) -> None:
        """
        function draw

                no return

        Args:
            defending: bool
            status: str {'Charge', 'Shoot', 'Stand'}
            scene: QGraphicsScene
            size: QSize

        Raises:
            ValueError: Raised when the operation cannot complete.
        """
        if not isinstance(defending, bool):
            raise ValueError('defending must be a boolean')
        if not isinstance(status, str) or (status != 'Charge' and status != 'Shoot' and status != 'Stand'):
            raise ValueError('status must be a str in {\'Charge\', \'Shoot\', \'Stand\'}')

        self.unit_type.draw(defending, status, scene, size)
        flag_width = self.nation.flag.width() * 10 / self.nation.flag.height()
        item = scene.addPixmap(self.nation.flag.scaled(flag_width, 10))
        item.setPos(size.width() - 5 - flag_width, 0)
        # life bar
        item1 = QtWidgets.QGraphicsRectItem(0, size.height() - 10, size.width() - 5, 5)
        item1.setBrush(QtGui.QBrush(QtCore.Qt.white))
        item2 = QtWidgets.QGraphicsRectItem(0, size.height() - 10, self.unit_strength / 100 * (size.width() - 5), 5)
        item2.setBrush(QtGui.QBrush(QtCore.Qt.green))
        # moral bar
        item3 = QtWidgets.QGraphicsRectItem(0, size.height() - 15, size.width() - 5, 5)
        item3.setBrush(QtGui.QBrush(QtCore.Qt.white))
        item4 = QtWidgets.QGraphicsRectItem(0, size.height() - 15, self.moral / 100 * (size.width() - 5), 5)
        item4.setBrush(QtGui.QBrush(QtCore.Qt.blue))
        scene.addItem(item1)
        scene.addItem(item2)
        scene.addItem(item3)
        scene.addItem(item4)

    def __str__(self) -> str:
        """
        function __str__

                returns string

        Returns:
            Result produced by this operation.
        """
        return "{type} [{exp}/5] of {nation}".format(type=self.unit_type, exp=self.experience_level, nation=self.nation)
