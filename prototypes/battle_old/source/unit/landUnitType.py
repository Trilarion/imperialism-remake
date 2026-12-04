"""
Provide land unit type functionality.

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


from PySide6 import QtGui


def mirror_pixmap(pixmap):
    """
    Perform the mirror pixmap operation.

    Args:
        pixmap: Value used for pixmap.

    Returns:
        Result produced by this operation.
    """
    transform = QtGui.QTransform()
    transform.scale(-1, 1)
    return QtGui.QPixmap(pixmap.transformed(transform))


UNIT_WIDTH = 400
UNIT_HEIGHT = 400


class LandUnitType:
    """
    Represent land unit type.
    """
    def __init__(self, name, evolution_level, description, officer, attack_strength, fire_range, speed, creation_cost,
                 upkeep, graphic_charge, graphic_shoot, graphic_stand) -> None:
        """
        function __init__

                :param description; str (not empty)
                :param graphic_charge; QPixmap

        Args:
            name: str (not empty)
            evolution_level: int range(0,3)
            officer: bool
            attack_strength: int range(0,20)
            fire_range: int range(2,8)
            speed: int range(2,10)
            creation_cost: float > 0
            upkeep: float > 0
            graphic_shoot: QPixmap
            graphic_stand: QPixmap
            description: Value used for description.
            graphic_charge: Value used for graphic charge.

        Raises:
            ValueError: Raised when the operation cannot complete.
        """
        if not isinstance(graphic_charge, QtGui.QPixmap) or graphic_charge is None or graphic_charge.isNull():
            raise ValueError('graphic_charge must be a QPixmap instance and not null')
        if not isinstance(graphic_shoot, QtGui.QPixmap) or graphic_shoot is None or graphic_shoot.isNull():
            raise ValueError('graphic_shoot must be a QPixmap instance and not null')
        if not isinstance(graphic_stand, QtGui.QPixmap) or graphic_stand is None or graphic_stand.isNull():
            raise ValueError('graphic_stand must be a QPixmap instance and not null')
        if not isinstance(name, str) or name == '':
            raise ValueError('name must be a non empty string')
        if not isinstance(evolution_level, int) or evolution_level not in range(1, 4):
            raise ValueError('evolution_level must be an int in  {1,2,3}')
        if not isinstance(description, str) or description == '':
            raise ValueError('description must be a non empty string')
        if not isinstance(officer, bool):
            raise ValueError('officer must be a boolean')
        if not isinstance(attack_strength, int) or attack_strength not in range(0, 21):
            raise ValueError('attack_strength must be an int in range(0,20)')
        if (not isinstance(fire_range, int) or fire_range not in range(2, 9)) and not officer:
            raise ValueError('fire_range must be an int in range(2,8)')
        if not isinstance(speed, int) or speed not in range(2, 11):
            raise ValueError('speed must be an int in range(2,10)')
        if not isinstance(creation_cost, float) or creation_cost < 0:
            raise ValueError('creation_cost must be an float>0 ' + str(creation_cost))
        if not isinstance(upkeep, float) or upkeep < 0:
            raise ValueError('upkeep must be an float>0')
        if graphic_charge.width() != UNIT_WIDTH or graphic_charge.height() != UNIT_HEIGHT:
            raise ValueError('graphic_charge must have the dimension ' + str(UNIT_WIDTH) + 'x' + str(UNIT_HEIGHT))
        if graphic_shoot.width() != UNIT_WIDTH or graphic_shoot.height() != UNIT_HEIGHT:
            raise ValueError('graphic_shoot must have the dimension ' + str(UNIT_WIDTH) + 'x' + str(UNIT_HEIGHT))
        if graphic_stand.width() != UNIT_WIDTH or graphic_stand.height() != UNIT_HEIGHT:
            raise ValueError('graphic_stand must have the dimension ' + str(UNIT_WIDTH) + 'x' + str(UNIT_HEIGHT))
        self.name = name
        self.evolution_level = evolution_level
        self.description = description
        self.officer = officer
        self.attack_strength = attack_strength
        self.fire_range = fire_range
        self.speed = speed
        self.creation_cost = creation_cost
        self.upkeep = upkeep
        self.graphic_charge = graphic_charge
        self.graphic_shoot = graphic_shoot
        self.graphic_stand = graphic_stand

    # operations
    def __str__(self) -> str:
        """
        Return a readable string representation of the instance.

        Returns:
            Result produced by this operation.
        """
        return self.name

    def __repr__(self):
        # TODO - blurgh!
        """
        Return an unambiguous string representation of the instance.

        Returns:
            Result produced by this operation.
        """
        return 'Name: %s\n\tEvolution level: %d\n\tDescription: %s\n\tOfficer: %r\n\t' \
               'Attacks: %d\n\tSpeed: %d\n\tRange: %d\n\tCreation Cost: %f\n\tUpkeep: %d\n' \
               % (self.name, self.evolution_level, self.description, self.officer, self.attack_strength,
                  self.speed, self.fire_range, self.creation_cost, self.upkeep)

    def to_html_table_row(self) -> None:
        """
        function to_html_table_row

                :return a row table describing the landUnit

        Raises:
            NotImplementedError: Raised when the operation cannot complete.
        """
        # TODO
        raise NotImplementedError()

    def get_pixmap(self, status):
        """
        Return pixmap.

        Args:
            status: Value used for status.

        Returns:
            Result produced by this operation.
        """
        if status == 'Charge':
            return self.graphic_charge
        elif status == 'Shoot':
            return self.graphic_shoot
        return self.graphic_stand

    def draw(self, defending, status, scene, size) -> None:
        """
        function draw

                no return

        Args:
            defending: boolean
            status: str {'Charge', 'Shoot', 'Stand'}
            scene: QGraphicsScene
            size: QSize
        """
        pix = QtGui.QPixmap('')
        pix.width()

        unit_pixmap = self.get_pixmap(status).scaled(size.width() * 80 / 100, size.height() * 80 / 100)
        if defending:
            unit_pixmap = mirror_pixmap(unit_pixmap)
        scene.addPixmap(unit_pixmap)
