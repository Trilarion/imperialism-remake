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
from imperialism_remake.lib.common import outlines, staggered_grid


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
    scene_column, scene_row = staggered_grid.scene_position(column, row)
    y = (scene_row + 0.5) * constants.TILE_SIZE - widget.width() / 2
    x = (scene_column + 0.5) * constants.TILE_SIZE - widget.height() / 2

    widget.move(x, y)


def tile_edge(column: int, row: int, direction: staggered_grid.TileDirections) -> tuple[tuple[float, float],
                                                                                        tuple[float, float]]:
    """
    Return the edge of a map tile that it shares with its neighbor in a direction, in scene coordinates (see
    staggered_grid.tile_edge()).

    Args:
        column: Column of the tile.
        row: Row of the tile.
        direction: Direction of the neighbor.

    Returns:
        Start and end point (x, y) of the edge.
    """
    (start_x, start_y), (end_x, end_y) = staggered_grid.tile_edge(column, row, direction)
    return ((start_x * constants.TILE_SIZE, start_y * constants.TILE_SIZE),
            (end_x * constants.TILE_SIZE, end_y * constants.TILE_SIZE))


def outline_path(edges, inset: float) -> QtGui.QPainterPath:
    """
    Join the edges around a region into continuous outlines and move them into the region (see
    outlines.inset_outlines()). Drawn with a miter join, the moved outlines of neighboring regions meet without gaps or
    overlaps.

    Args:
        edges: Edges as start and end point (x, y), as tile_edge() returns them.
        inset: Distance by which the outlines are moved into the region.

    Returns:
        A path with one subpath for each outline.
    """
    path = QtGui.QPainterPath()
    for points, closed in outlines.inset_outlines(edges, inset):
        path.moveTo(*points[0])
        for point in points[1:]:
            path.lineTo(*point)
        if closed:
            path.closeSubpath()
    return path
