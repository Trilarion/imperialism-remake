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
Outlines of regions that consist of tiles with horizontal and vertical edges.
"""


def inset_outlines(edges, inset: float) -> list[tuple[list[tuple[float, float]], bool]]:
    """
    Join the edges around a region into continuous outlines and move them into the region.

    The edges must run with the region to their right and be horizontal or vertical. On a staggered grid at every corner
    exactly three tiles meet, so an outline continues with exactly one edge at each point. Outlines are closed, unless
    they end where edges are left out, for example at the map edge.

    Args:
        edges: Edges as start and end point (x, y).
        inset: Distance by which the outlines are moved into the region.

    Returns:
        The outlines, each with its corner points and whether it is closed. The last point of a closed outline is not
        repeated.
    """
    outlines = []
    for points, closed in _chain_edges(edges):
        points = _without_straight_points(points, closed)
        outlines.append((_move_to_the_right(points, closed, inset), closed))
    return outlines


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
