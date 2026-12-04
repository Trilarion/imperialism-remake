#!/usr/bin/python3
"""
Provide land battle map functionality.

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

import math

from PySide6 import QtCore
from prototypes.battle.source.battle.land.landBattleField import LandBattleField
from prototypes.battle.source.config.config import Config
from prototypes.battle.source.config.hexagon import QHexagon, distance


class LandBattleMap:
    """
    Represent land battle map.
    """
    ROTATION_FIELD = 30
    ROTATION_CITY_AND_MAP = 0

    def __init__(self, config) -> None:
        """
        function __init__

        Args:
            config: Config

        Returns:
            Result produced by this operation.

        Raises:
            ValueError: Raised when the operation cannot complete.
        """
        if not isinstance(config, Config) and config.error_msg != '':
            raise ValueError('size_screen_width must be a int instance')
        self.config = config
        self.diameter = self.config.diameter_battlemap
        self.city_diameter = self.config.diameter_battlecity
        self.fields = []
        self.size_screen_width = 0
        self.size_screen_height = 0

    # operations
    def get_size_tile(self):
        """
        function get_size_tile

                returns

        Returns:
            Result produced by this operation.
        """
        return min(self.size_screen_height / ((self.diameter - 1) * 3 / 4 + 1),
                   self.size_screen_width / ((self.diameter - 1) * math.sqrt(3) / 2 + 1)) * 0.5

    @staticmethod
    def get_center_coord(diameter) -> tuple[int, int]:
        """
        Return center coord.

        Args:
            diameter: Value used for diameter.

        Returns:
            Result produced by this operation.
        """
        return round((diameter - 1) / 2), round((diameter - 1) / 2)

    def get_center_screen(self):
        """
        function get_center_screen

                returns QPointF

        Returns:
            Result produced by this operation.
        """
        column, row = self.get_center_coord(self.diameter)
        return self.grid_position_to_position(column, row)

    def get_field_center(self):
        """
        Return field center.

        Returns:
            Result produced by this operation.
        """
        column, row = self.get_center_coord(self.diameter)
        index = self.grid_position_to_index(column, row)
        return self.fields[index]

    def draw(self, scene) -> None:
        """
        function draw

                no return

        Args:
            scene: QGraphicsScene
        """
        self.size_screen_width = scene.width()
        self.size_screen_height = scene.height()
        self.fields = []
        self.create_fields()
        for field in self.fields:
            status = -1
            d = self.distance_center_map(field.sx, field.sy)
            if d == round((self.diameter - 1) / 2):
                status = 3
            field.draw(scene, status)

    def grid_position_to_index(self, column, row):
        """
        Perform the grid position to index operation.

        Args:
            column: Value used for column.
            row: Value used for row.

        Returns:
            Result produced by this operation.
        """
        return row + column * self.diameter

    def position_to_grid_position(self, position):
        """
        function position_to_grid_position

                returns int, int return (column,row) corresponding to the QPointF

        Args:
            position: QPointF

        Returns:
            Result produced by this operation.

        Raises:
            ValueError: Raised when the operation cannot complete.
        """
        if not isinstance(position, QtCore.QPointF):
            raise ValueError('position must be a QPointF instance')
        estimated_column = round(position.x() / (2 * self.get_size_tile()))
        estimated_row = round(position.y() / (math.sqrt(3) * self.get_size_tile()))
        for r in range(estimated_row - 3, estimated_row + 4):
            for c in range(estimated_column - 3, estimated_column + 4):
                field_index = self.grid_position_to_index(c, r)
                if len(self.fields) > field_index and self.fields[field_index].enable and \
                        self.fields[field_index].hexa.containsPoint(position, QtCore.Qt.OddEvenFill):
                    return c, r
        return -1, -1

    def grid_position_to_position(self, column, row):
        """
        function grid_position_to_position

                returns QPointF return the QPointF corresponding to the couple (column,row)

        Args:
            column: int
            row: int

        Returns:
            Result produced by this operation.
        """
        posx, posy = math.sqrt(3) / 2 * (column + ((row + 1) % 2) / 2), row * 3 / 4
        center = QtCore.QPointF((posx + 0.5) * self.get_size_tile() * 2, (posy + 0.5) * self.get_size_tile() * 2)
        return center

    def inside_city(self, col1, row1) -> bool:
        """
        Perform the inside city operation.

        Args:
            col1: Value used for col1.
            row1: Value used for row1.

        Returns:
            Result produced by this operation.
        """
        return self.distance_center_map(col1, row1) <= (self.city_diameter - 1) / 2

    def distance_center_map(self, col1, row1):
        """
        Perform the distance center map operation.

        Args:
            col1: Value used for col1.
            row1: Value used for row1.

        Returns:
            Result produced by this operation.
        """
        col2, row2 = self.get_center_coord(self.diameter)
        return distance(col1, row1, col2, row2)

    def inside_map_hexagon(self, col1, row1) -> bool:
        """
        Perform the inside map hexagon operation.

        Args:
            col1: Value used for col1.
            row1: Value used for row1.

        Returns:
            Result produced by this operation.
        """
        return self.distance_center_map(col1, row1) <= (self.diameter - 1) / 2

    def create_fields(self) -> None:
        """
        function create_fields: create the fields list

                no return
        """
        for column in range(0, self.diameter):
            for row in range(0, self.diameter):
                center = self.grid_position_to_position(column, row)
                hexa = QHexagon(center, self.get_size_tile(), LandBattleMap.ROTATION_FIELD)
                enable = self.inside_map_hexagon(column, row)

                if self.inside_city(column, row):
                    field_type = self.config.theme_selected.city_field
                else:
                    field_type = self.config.theme_selected.outsidecity_field

                field_tile = LandBattleField(enable, hexa.center, column, row, False, field_type, hexa)
                self.fields.append(field_tile)
