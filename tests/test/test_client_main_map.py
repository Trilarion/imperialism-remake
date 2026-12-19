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
from PySide6 import QtGui, QtWidgets

from imperialism_remake.base import constants
from imperialism_remake.client.common.main_map import MainMap
from imperialism_remake.client.utils.scene_utils import tile_edge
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


def _edge_points(column, row, direction, inset=0) -> set[tuple[float, float]]:
    """
    Return the end points of an edge of a tile.
    """
    return {(point.x(), point.y()) for point in tile_edge(column, row, direction, inset)}


@pytest.mark.parametrize('row', [1, 2])
def test_tile_edge_is_shared_with_the_neighbor_in_that_direction(row) -> None:
    server_scenario = ServerScenario(ServerScenarioBase())
    server_scenario.create_empty_map(4, 4)

    for direction in D:
        column, neighbor_row = server_scenario.neighbor_position(1, row, direction)
        assert _edge_points(1, row, direction) == _edge_points(column, neighbor_row, _OPPOSITE[direction])


def test_tile_edges_of_even_and_odd_rows() -> None:
    assert _edge_points(1, 0, D.WEST) == {(T, 0), (T, T)}
    assert _edge_points(1, 0, D.NORTH_EAST) == {(1.5 * T, 0), (2 * T, 0)}
    assert _edge_points(1, 1, D.SOUTH_WEST) == {(1.5 * T, 2 * T), (2 * T, 2 * T)}
    assert _edge_points(1, 1, D.EAST, 2) == {(2.5 * T - 2, T), (2.5 * T - 2, 2 * T)}
    assert _edge_points(1, 1, D.NORTH_WEST, 2) == {(1.5 * T, T + 2), (2 * T, T + 2)}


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


def _borders(server_scenario) -> dict[str, list[set[tuple[float, float]]]]:
    """
    Draw the borders and return the drawn edges by pen color name.
    """
    main_map = MainMap(types.SimpleNamespace(server_scenario=server_scenario), None)
    main_map._draw_province_and_nation_borders()
    main_map._draw_province_and_nation_borders()
    assert len(main_map.scene.items()) == len(main_map._borders)

    borders = {}
    for item in main_map._borders:
        path = item.path()
        elements = [path.elementAt(index) for index in range(path.elementCount())]
        edges = [{(start.x, start.y), (end.x, end.y)} for start, end in zip(elements[::2], elements[1::2])]
        assert all(element.isMoveTo() for element in elements[::2])
        borders[item.pen().color().name()] = edges
    return borders


def test_borders_run_between_provinces_and_nations_only(qapp) -> None:
    server_scenario = _border_scenario(4, 3, [
        (0, [(column, row) for column in (0, 1) for row in range(3)]),
        (0, [(2, row) for row in range(3)]),
        (1, [(3, row) for row in range(3)])])

    borders = _borders(server_scenario)

    # three vertical edges and two half edges where the odd row is shifted, no border at the map edge
    assert len(borders['#000000']) == 5
    assert all(2 * T <= x <= 2.5 * T for edge in borders['#000000'] for x, _ in edge)
    assert len(borders['#ff0000']) == len(borders['#0000ff']) == 5
    # both nations draw their border within their own tiles
    assert _edge_points(2, 0, D.EAST, 2) in borders['#ff0000']
    assert _edge_points(3, 0, D.WEST, 2) in borders['#0000ff']


def test_nation_border_runs_along_the_coast(qapp) -> None:
    server_scenario = _border_scenario(2, 1, [(0, [(0, 0)])])

    borders = _borders(server_scenario)

    assert borders['#000000'] == []
    assert borders['#ff0000'] == [_edge_points(0, 0, D.EAST, 2)]


def test_province_without_nation_is_outlined(qapp) -> None:
    server_scenario = _border_scenario(3, 1, [(0, [(0, 0)]), (None, [(1, 0)])])

    borders = _borders(server_scenario)

    assert sorted(borders['#000000'], key=sorted) == sorted([_edge_points(1, 0, D.WEST), _edge_points(1, 0, D.EAST)],
                                                            key=sorted)
    assert borders['#ff0000'] == [_edge_points(0, 0, D.EAST, 2)]
