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
Tests for the staggered grid and the outlines of regions on it.
"""

import pytest

from imperialism_remake.lib.common import outlines, staggered_grid

D = staggered_grid.TileDirections


def test_map_position_inverts_scene_position() -> None:
    grid = staggered_grid.StaggeredGrid(3, 4)

    for row in range(4):
        for column in range(3):
            x, y = staggered_grid.scene_position(column, row)
            assert grid.map_position(x, y) == (column, row)
            assert grid.map_position(x + 0.99, y + 0.99) == (column, row)


@pytest.mark.parametrize('position', [(-0.1, 0), (0, -0.1), (3, 0), (0, 4), (0.4, 1)])
def test_map_position_outside_of_the_grid(position) -> None:
    """
    The odd rows start half a tile further right, so there is no tile left of that.
    """
    assert staggered_grid.StaggeredGrid(3, 4).map_position(*position) == (-1, -1)


@pytest.mark.parametrize('position, expected', [
    ((1, 2), [[0, 2], [0, 1], [1, 1], [2, 2], [1, 3], [0, 3]]),
    ((1, 1), [[0, 1], [1, 0], [2, 0], [2, 1], [2, 2], [1, 2]]),
])
def test_neighbors_are_in_the_order_of_the_directions(position, expected) -> None:
    grid = staggered_grid.StaggeredGrid(3, 4)

    assert grid.neighbored_tiles(*position) == expected
    assert [grid.neighbor_position(*position, direction) for direction in D] == expected


def test_neighbors_outside_of_the_grid() -> None:
    grid = staggered_grid.StaggeredGrid(3, 4)

    assert grid.neighbored_tiles(0, 0) == [[1, 0], [0, 1]]
    assert grid.neighbor_position(0, 0, D.WEST) is None


def test_inset_outline_of_a_tile() -> None:
    edges = [staggered_grid.tile_edge(1, 2, direction) for direction in D]

    ((points, closed),) = outlines.inset_outlines(edges, 0.25)

    assert closed
    assert sorted(points) == [(1.25, 2.25), (1.25, 2.75), (1.75, 2.25), (1.75, 2.75)]
