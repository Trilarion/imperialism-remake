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
Geometry of a staggered grid, a map of square tiles where every second row is shifted by half a tile.

Map positions are the column and row of a tile and start at zero. Scene positions are positions in the plane, normalized
by the tile size. Each second row, starting with the second, is shifted right (positive) by one half. To not mix this up
with other possible ways, all the knowledge about the shift is in this module.
"""

import math
from enum import unique

from imperialism_remake.lib.common import auto_enum


@unique
class TileDirections(auto_enum.AutoNumberedEnum):
    """
    Six directions for six neighbored tiles in clockwise order.
    """
    WEST = ()
    NORTH_WEST = ()
    NORTH_EAST = ()
    EAST = ()
    SOUTH_EAST = ()
    SOUTH_WEST = ()


#: for each direction the difference in columns from an even row, from an odd row and the difference in rows
_NEIGHBOR_OFFSETS = {
    TileDirections.WEST: (-1, -1, 0),
    TileDirections.NORTH_WEST: (-1, 0, -1),
    TileDirections.NORTH_EAST: (0, 1, -1),
    TileDirections.EAST: (1, 1, 0),
    TileDirections.SOUTH_EAST: (0, 1, 1),
    TileDirections.SOUTH_WEST: (-1, 0, 1),
}

#: for each direction the edge of a tile towards that neighbor as start and end point, clockwise around the tile,
#: relative to the upper, left corner of the tile and normalized by the tile size
_TILE_EDGES = {
    TileDirections.WEST: ((0, 1), (0, 0)),
    TileDirections.NORTH_WEST: ((0, 0), (0.5, 0)),
    TileDirections.NORTH_EAST: ((0.5, 0), (1, 0)),
    TileDirections.EAST: ((1, 0), (1, 1)),
    TileDirections.SOUTH_EAST: ((1, 1), (0.5, 1)),
    TileDirections.SOUTH_WEST: ((0.5, 1), (0, 1)),
}


def scene_position(column: int, row: int) -> tuple[float, int]:
    """
    Converts a map position to a scene position, the position of the upper, left corner of the tile.

    Args:
        column: Column of the tile.
        row: Row of the tile.

    Returns:
        The scene position (x, y).
    """
    return column + (row % 2) / 2, row


def tile_edge(column: int, row: int, direction: TileDirections) -> tuple[tuple[float, float], tuple[float, float]]:
    """
    Return the edge of a tile that it shares with its neighbor in a direction.

    Because each second row is shifted by one half, the upper and lower sides of a tile are each split in two halves
    that border two different tiles, while the left and right sides border one tile each. The edge runs clockwise
    around the tile, so the tile lies to its right.

    Args:
        column: Column of the tile.
        row: Row of the tile.
        direction: Direction of the neighbor.

    Returns:
        Start and end point of the edge as scene positions (x, y).
    """
    start, end = _TILE_EDGES[direction]
    sx, sy = scene_position(column, row)
    return (sx + start[0], sy + start[1]), (sx + end[0], sy + end[1])


class StaggeredGrid:
    """
    A staggered grid of a certain size.
    """

    def __init__(self, columns: int, rows: int) -> None:
        """
        Initialize the instance.

        Args:
            columns: Number of columns.
            rows: Number of rows.
        """
        self.columns = columns
        self.rows = rows

    def contains(self, column: int, row: int) -> bool:
        """
        Whether there is a tile at a map position.

        Args:
            column: Column of the position.
            row: Row of the position.

        Returns:
            True if the position is inside the grid.
        """
        return 0 <= column < self.columns and 0 <= row < self.rows

    def map_position(self, x: float, y: float) -> tuple[int, int]:
        """
        Converts a scene position to a map position.

        Args:
            x: Horizontal scene position.
            y: Vertical scene position.

        Returns:
            Column and row of the tile there, (-1, -1) outside of the grid.
        """
        row = math.floor(y)
        column = math.floor(x - (row % 2) / 2)
        if not self.contains(column, row):
            return -1, -1
        return column, row

    def neighbor_position(self, column: int, row: int, direction: TileDirections) -> list[int] | None:
        """
        Return the position of the next tile in a direction.

        Args:
            column: Column of the tile.
            row: Row of the tile.
            direction: Direction of the neighbor.

        Returns:
            Position [column, row] of the neighbor or None if it would be outside of the grid.
        """
        columns_from_even_row, columns_from_odd_row, rows = _NEIGHBOR_OFFSETS[direction]
        neighbor = [column + (columns_from_even_row if row % 2 == 0 else columns_from_odd_row), row + rows]
        return neighbor if self.contains(*neighbor) else None

    def neighbored_tiles(self, column: int, row: int) -> list[list[int]]:
        """
        Return the neighbored tiles in all directions. Tiles at the edge of the grid have fewer neighbors.

        Args:
            column: Column of the tile.
            row: Row of the tile.

        Returns:
            Neighbored tiles [column, row] inside the grid.
        """
        neighbors = (self.neighbor_position(column, row, direction) for direction in TileDirections)
        return [neighbor for neighbor in neighbors if neighbor is not None]
