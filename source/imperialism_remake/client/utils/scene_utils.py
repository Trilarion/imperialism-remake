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

#: for each direction the edge of a tile towards that neighbor as start and end point, clockwise around the tile,
#: relative to the upper, left corner of the tile and normalized by the tile size
_TILE_EDGES = {
    constants.TileDirections.WEST: ((0, 1), (0, 0)),
    constants.TileDirections.NORTH_WEST: ((0, 0), (0.5, 0)),
    constants.TileDirections.NORTH_EAST: ((0.5, 0), (1, 0)),
    constants.TileDirections.EAST: ((1, 0), (1, 1)),
    constants.TileDirections.SOUTH_EAST: ((1, 1), (0.5, 1)),
    constants.TileDirections.SOUTH_WEST: ((0.5, 1), (0, 1)),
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


def tile_edge(column: int, row: int, direction: constants.TileDirections) -> tuple[tuple[float, float],
                                                                                   tuple[float, float]]:
    """
    Return the edge of a map tile that it shares with its neighbor in a direction, in scene coordinates.

    Because each second row is shifted by one half (see scene_position()), the upper and lower sides of a tile are
    each split in two halves that border two different tiles, while the left and right sides border one tile each.
    The edge runs clockwise around the tile, so the tile lies to its right.

    Args:
        column: Column of the tile.
        row: Row of the tile.
        direction: Direction of the neighbor, see constants.TileDirections.

    Returns:
        Start and end point (x, y) of the edge.
    """
    start, end = _TILE_EDGES[direction]
    sx, sy = scene_position(column, row)
    return (((sx + start[0]) * constants.TILE_SIZE, (sy + start[1]) * constants.TILE_SIZE),
            ((sx + end[0]) * constants.TILE_SIZE, (sy + end[1]) * constants.TILE_SIZE))


def outline_path(edges, inset: float) -> QtGui.QPainterPath:
    """
    Join the edges around a region into continuous outlines and move them into the region.

    The edges must run with the region to their right, as tile_edge() returns them, and be horizontal or vertical.
    At every corner of the staggered map exactly three tiles meet, so an outline continues with exactly one edge at
    each point. Outlines are closed, unless they end where edges are left out, for example at the map edge. Drawn with
    a miter join, the moved outlines of neighboring regions meet without gaps or overlaps.

    Args:
        edges: Edges as start and end point (x, y).
        inset: Distance by which the outlines are moved into the region.

    Returns:
        A path with one subpath for each outline.
    """
    path = QtGui.QPainterPath()
    for points, closed in _chain_edges(edges):
        points = _without_straight_points(points, closed)
        moved = _move_to_the_right(points, closed, inset)
        path.moveTo(*moved[0])
        for point in moved[1:]:
            path.lineTo(*point)
        if closed:
            path.closeSubpath()
    return path


def _chain_edges(edges) -> list[tuple[list[tuple[float, float]], bool]]:
    """
    Join edges where one ends and the next starts.

    Args:
        edges: Edges as start and end point (x, y).

    Returns:
        Outlines as points and whether they are closed. The last point of a closed outline is not repeated.
    """
    following = {}
    for start, end in edges:
        following.setdefault(start, []).append(end)
    ends = {end for _, end in edges}

    outlines = []
    # open outlines start where no edge ends, all remaining edges form closed outlines
    for first in [start for start in following if start not in ends] + list(following):
        while following.get(first):
            points = [first]
            closed = False
            while following.get(points[-1]):
                point = following[points[-1]].pop()
                if point == first:
                    closed = True
                    break
                points.append(point)
            outlines.append((points, closed))
    return outlines


def _without_straight_points(points: list[tuple[float, float]], closed: bool) -> list[tuple[float, float]]:
    """
    Remove the points of an outline where it continues in the same direction.

    Args:
        points: Points of the outline.
        closed: Whether the outline is closed.

    Returns:
        The corners of the outline, and for an open outline its ends.
    """
    def is_straight(before, point, after) -> bool:
        """
        Whether an outline continues through a point in the same direction.
        """
        return _direction(before, point) == _direction(point, after)

    count = len(points)
    if closed:
        return [point for index, point in enumerate(points)
                if not is_straight(points[index - 1], point, points[(index + 1) % count])]
    return [points[0]] + [points[index] for index in range(1, count - 1)
                          if not is_straight(points[index - 1], points[index], points[index + 1])] + [points[-1]]


def _move_to_the_right(points: list[tuple[float, float]], closed: bool, inset: float) -> list[tuple[float, float]]:
    """
    Move the corners of an outline of horizontal and vertical lines to the right, keeping the lines straight.

    Args:
        points: Corners of the outline.
        closed: Whether the outline is closed.
        inset: Distance by which the lines are moved.

    Returns:
        The moved corners.
    """
    count = len(points)
    moved = []
    for index, (x, y) in enumerate(points):
        directions = []
        if closed or index > 0:
            directions.append(_direction(points[index - 1], points[index]))
        if closed or index < count - 1:
            directions.append(_direction(points[index], points[(index + 1) % count]))
        # the right side of (dx, dy) is (-dy, dx), because the y axis of the scene points down
        moved.append((x - inset * sum(dy for _, dy in directions), y + inset * sum(dx for dx, _ in directions)))
    return moved


def _direction(start: tuple[float, float], end: tuple[float, float]) -> tuple[int, int]:
    """
    Return the direction of a horizontal or vertical line as a unit vector.
    """
    return (end[0] > start[0]) - (end[0] < start[0]), (end[1] > start[1]) - (end[1] < start[1])
