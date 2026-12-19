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
Tests for the structure, river and border layers of the main map.
"""

import types
import uuid

import pytest
from PySide6 import QtCore, QtGui, QtWidgets

from imperialism_remake.base import constants
from imperialism_remake.client.common.main_map import MainMap
from imperialism_remake.client.utils.scene_utils import outline_path, scene_position, tile_edge
from imperialism_remake.server.models.server_scenario_base import ServerScenarioBase
from imperialism_remake.server.models.structure import Structure
from imperialism_remake.server.models.structure_type import StructureType
from imperialism_remake.server.server_scenario import ServerScenario

T = constants.TILE_SIZE
D = constants.TileDirections
_OPPOSITE = {D.WEST: D.EAST, D.EAST: D.WEST, D.NORTH_WEST: D.SOUTH_EAST, D.SOUTH_EAST: D.NORTH_WEST,
             D.NORTH_EAST: D.SOUTH_WEST, D.SOUTH_WEST: D.NORTH_EAST}


def _main_map(structures=None, rivers=None) -> MainMap:
    """
    Return a main map on a scenario that only provides structures and rivers.
    """
    pixmap = QtGui.QPixmap(10, 10)
    server_scenario = types.SimpleNamespace(get_structures=lambda: structures or {}, get_rivers=lambda: rivers or [])
    mapper = types.SimpleNamespace(get_pixmap_of_type=lambda _: pixmap)
    scenario = types.SimpleNamespace(server_scenario=server_scenario,
                                     get_structure_type_to_pixmap_mapper=lambda: mapper)
    return MainMap(scenario, None)


def _pixmap_items(main_map: MainMap) -> list[QtWidgets.QGraphicsItem]:
    """
    Return the pixmap items of the scene of the main map.
    """
    return [item for item in main_map.scene.items() if isinstance(item, QtWidgets.QGraphicsPixmapItem)]


def test_drawing_structures_again_replaces_their_pixmaps(qapp) -> None:
    structure = Structure(uuid.uuid4(), 2, 3, list(StructureType)[0], None, 3)
    structures = {2: {3: [structure]}}
    main_map = _main_map(structures)

    main_map._draw_structures()
    main_map._draw_structures()

    assert len(main_map._structures) == 1
    assert len(_pixmap_items(main_map)) == 1

    structures.clear()
    main_map._draw_structures()

    assert main_map._structures == []
    assert _pixmap_items(main_map) == []


def test_river_through_its_first_tile_again_stays_connected(qapp) -> None:
    rivers = [{'name': 'loop', 'tiles': [[1, 1], [2, 1], [1, 1], [1, 2]]}]
    main_map = _main_map(rivers=rivers)

    main_map._draw_rivers()
    main_map._draw_rivers()

    assert len(main_map._rivers) == 1
    path = main_map._rivers[0].path()
    move_tos = [index for index in range(path.elementCount()) if path.elementAt(index).isMoveTo()]
    assert move_tos == [0]
    assert path.elementCount() == 4


@pytest.mark.parametrize('row', [1, 2])
def test_tile_edge_is_shared_with_the_neighbor_in_that_direction(row) -> None:
    server_scenario = ServerScenario(ServerScenarioBase())
    server_scenario.create_empty_map(4, 4)

    for direction in D:
        column, neighbor_row = server_scenario.neighbor_position(1, row, direction)
        start, end = tile_edge(1, row, direction)
        assert tile_edge(column, neighbor_row, _OPPOSITE[direction]) == (end, start)


@pytest.mark.parametrize('row', [0, 1])
def test_tile_edges_run_clockwise_around_the_tile(row) -> None:
    edges = [tile_edge(1, row, direction) for direction in D]

    assert all(edge[1] == following[0] for edge, following in zip(edges, edges[1:] + edges[:1]))
    x = (1 + row / 2) * T
    assert edges[0] == ((x, (row + 1) * T), (x, row * T))
    assert edges[2] == ((x + T / 2, row * T), (x + T, row * T))


def _subpaths(path: QtGui.QPainterPath) -> list[list[tuple[float, float]]]:
    """
    Return the points of each subpath of a path of straight lines.
    """
    subpaths = []
    for index in range(path.elementCount()):
        element = path.elementAt(index)
        assert element.isMoveTo() or element.isLineTo()
        if element.isMoveTo():
            subpaths.append([])
        subpaths[-1].append((element.x, element.y))
    return subpaths


def _corners(subpath: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """
    Return the corners of a closed subpath in tile units, starting with the smallest.
    """
    assert subpath[0] == subpath[-1]
    corners = [(x / T, y / T) for x, y in subpath[:-1]]
    first = corners.index(min(corners))
    return corners[first:] + corners[:first]


def _region_edges(tiles) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """
    Return the edges around tiles in the middle of a large map.
    """
    server_scenario = ServerScenario(ServerScenarioBase())
    server_scenario.create_empty_map(10, 10)
    return [tile_edge(column, row, direction) for column, row in tiles for direction in D
            if tuple(server_scenario.neighbor_position(column, row, direction)) not in tiles]


def test_outline_of_a_tile_has_four_corners() -> None:
    path = outline_path(_region_edges({(1, 2)}), 2)

    (subpath,) = _subpaths(path)
    assert [(x * T, y * T) for x, y in _corners(subpath)] == [(T + 2, 2 * T + 2), (2 * T - 2, 2 * T + 2),
                                                              (2 * T - 2, 3 * T - 2), (T + 2, 3 * T - 2)]


def test_outline_follows_the_shifted_rows() -> None:
    path = outline_path(_region_edges({(2, 2), (3, 2), (2, 3)}), 0)

    (subpath,) = _subpaths(path)
    assert _corners(subpath) == [(2, 2), (4, 2), (4, 3), (3.5, 3), (3.5, 4), (2.5, 4), (2.5, 3), (2, 3)]


def test_outline_is_open_where_edges_are_left_out() -> None:
    edges = [edge for edge in _region_edges({(1, 2)}) if edge != tile_edge(1, 2, D.WEST)]

    path = outline_path(edges, 2)

    assert _subpaths(path) == [[(T, 2 * T + 2), (2 * T - 2, 2 * T + 2), (2 * T - 2, 3 * T - 2), (T, 3 * T - 2)]]


def _border_scenario(columns, rows, provinces) -> ServerScenario:
    """
    Return a scenario with provinces given as (nation or None, tiles). Nations get the colors red, blue, ...
    """
    server_scenario = ServerScenario(ServerScenarioBase())
    server_scenario.create_empty_map(columns, rows)
    colors = ['#ff0000', '#0000ff']
    for nation in sorted({nation for nation, _ in provinces if nation is not None}):
        assert server_scenario.add_nation() == nation
        server_scenario.set_nation_property(nation, constants.NationProperty.COLOR, colors[nation])
    for nation, tiles in provinces:
        province = server_scenario.add_province()
        for tile in tiles:
            server_scenario.change_province_map_tile(province, list(tile))
        if nation is not None:
            server_scenario.transfer_province_to_nation(province, nation)
    return server_scenario


def _borders(server_scenario) -> dict[str, tuple[QtGui.QPainterPath, QtGui.QPen]]:
    """
    Draw the borders and return path and pen of the drawn items by pen color name.
    """
    main_map = MainMap(types.SimpleNamespace(server_scenario=server_scenario), None)
    main_map._draw_province_and_nation_borders()
    main_map._draw_province_and_nation_borders()
    assert len(main_map.scene.items()) == len(main_map._borders)
    return {item.pen().color().name(): (QtGui.QPainterPath(item.path()), QtGui.QPen(item.pen()))
            for item in main_map._borders}


def _reaches_into(border: tuple[QtGui.QPainterPath, QtGui.QPen], tiles) -> bool:
    """
    Whether the stroke of a border reaches into any of the tiles, not only touches them.
    """
    path, pen = border
    region = QtGui.QPainterPath()
    for column, row in tiles:
        x, y = scene_position(column, row)
        region.addRect(QtCore.QRectF(x * T, y * T, T, T).adjusted(0.01, 0.01, -0.01, -0.01))
    return QtGui.QPainterPathStroker(pen).createStroke(path).intersects(region)


def test_borders_run_between_provinces_and_nations_only(qapp) -> None:
    red = [(column, row) for column in (0, 1, 2) for row in range(3)]
    blue = [(3, row) for row in range(3)]
    server_scenario = _border_scenario(4, 3, [(0, red[:6]), (0, red[6:]), (1, blue)])

    borders = _borders(server_scenario)

    # three vertical edges and two half edges where the odd row is shifted, no border at the map edge
    provinces = _subpaths(borders['#000000'][0])
    assert len(provinces) == 5
    assert all(2 * T <= x <= 2.5 * T for subpath in provinces for x, _ in subpath)
    # one outline for each nation from the upper to the lower map edge
    for color in ('#ff0000', '#0000ff'):
        (subpath,) = _subpaths(borders[color][0])
        assert {subpath[0][1], subpath[-1][1]} == {0, 3 * T}
    # both nations draw their border within their own tiles, also at the corners
    assert not _reaches_into(borders['#ff0000'], blue)
    assert not _reaches_into(borders['#0000ff'], red)


def test_nation_border_runs_along_the_coast(qapp) -> None:
    server_scenario = _border_scenario(2, 1, [(0, [(0, 0)])])

    borders = _borders(server_scenario)

    assert _subpaths(borders['#000000'][0]) == []
    assert _subpaths(borders['#ff0000'][0]) == [[(T - 2, 0), (T - 2, T)]]


def test_province_without_nation_is_outlined(qapp) -> None:
    server_scenario = _border_scenario(3, 1, [(0, [(0, 0)]), (None, [(1, 0)])])

    borders = _borders(server_scenario)

    assert sorted(_subpaths(borders['#000000'][0])) == [[(T, T), (T, 0)], [(2 * T, 0), (2 * T, T)]]
    assert _subpaths(borders['#ff0000'][0]) == [[(T - 2, 0), (T - 2, T)]]
