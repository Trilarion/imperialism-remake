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
Position graphics items relative to map tiles.
"""

from PySide6 import QtWidgets, QtGui

from imperialism_remake.base import constants


def put_pixmap_in_tile_center(scene: QtWidgets.QGraphicsScene, pixmap: QtGui.QPixmap, row: float, column: float,
                              z_value: int) -> QtWidgets.QGraphicsPixmapItem | None:
    """
    Perform the put pixmap in tile center operation.

    Args:
        scene: Value used for scene.
        pixmap: Value used for pixmap.
        row: Value used for row.
        column: Value used for column.
        z_value: Value used for z value.

    Returns:
        The new item in the scene, None without a pixmap.
    """
    if pixmap is None:
        return None

    x = (row + 0.5) * constants.TILE_SIZE - pixmap.width() / 2
    y = (column + 0.5) * constants.TILE_SIZE - pixmap.height() / 2
    item = scene.addPixmap(pixmap)
    item.setOffset(x, y)
    item.setZValue(z_value)
    return item


def put_widget_in_tile_center(widget: QtWidgets.QWidget, row: int, column: int) -> None:
    """
    Perform the put widget in tile center operation.

    Args:
        widget: Value used for widget.
        row: Value used for row.
        column: Value used for column.
    """
    scene_column, scene_row = scene_position(column, row)
    y = (scene_row + 0.5) * constants.TILE_SIZE - widget.width() / 2
    x = (scene_column + 0.5) * constants.TILE_SIZE - widget.height() / 2

    widget.move(x, y)


def scene_position(column: int, row: int) -> tuple[float, int]:
    """
    Converts a map position to a scene position.

    A scene position is the the normalized (by the tile size) position of the upper, left corner of a map tile
    at position (column, row) in the map.

    Our convention for this is that each second row is shifted right (positive) by one half, starting with the
    second. Columns and rows start at zero. To not mix this up with other possible ways all the knowledge about
    the shift of the stagger is in this class in methods scene_position() and map_position().

    Args:
        column: Value used for column.
        row: Value used for row.

    Returns:
        Result produced by this operation.
    """
    return column + (row % 2) / 2, row
