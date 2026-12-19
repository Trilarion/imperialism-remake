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

from PySide6 import QtCore, QtWidgets, QtGui

from imperialism_remake.base import constants

#: for each direction the edge of a tile towards that neighbor as start and end point and the inward direction, all
#: relative to the upper, left corner of the tile and normalized by the tile size
_TILE_EDGES = {
    constants.TileDirections.WEST: ((0, 0), (0, 1), (1, 0)),
    constants.TileDirections.NORTH_WEST: ((0, 0), (0.5, 0), (0, 1)),
    constants.TileDirections.NORTH_EAST: ((0.5, 0), (1, 0), (0, 1)),
    constants.TileDirections.EAST: ((1, 0), (1, 1), (-1, 0)),
    constants.TileDirections.SOUTH_EAST: ((0.5, 1), (1, 1), (0, -1)),
    constants.TileDirections.SOUTH_WEST: ((0, 1), (0.5, 1), (0, -1)),
}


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


def tile_edge(column: int, row: int, direction: constants.TileDirections,
              inset: float = 0) -> tuple[QtCore.QPointF, QtCore.QPointF]:
    """
    Return the edge of a map tile that it shares with its neighbor in a direction, in scene coordinates.

    Because each second row is shifted by one half (see scene_position()), the upper and lower sides of a tile are
    each split in two halves that border two different tiles, while the left and right sides border one tile each.

    Args:
        column: Column of the tile.
        row: Row of the tile.
        direction: Direction of the neighbor, see constants.TileDirections.
        inset: Distance in scene units by which the edge is moved into the tile.

    Returns:
        Start and end point of the edge.
    """
    start, end, inward = _TILE_EDGES[direction]
    sx, sy = scene_position(column, row)
    dx = inward[0] * inset
    dy = inward[1] * inset
    return (QtCore.QPointF((sx + start[0]) * constants.TILE_SIZE + dx, (sy + start[1]) * constants.TILE_SIZE + dy),
            QtCore.QPointF((sx + end[0]) * constants.TILE_SIZE + dx, (sy + end[1]) * constants.TILE_SIZE + dy))
