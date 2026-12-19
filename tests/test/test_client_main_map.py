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
Tests for the structure and river layers of the main map.
"""

import types
import uuid

from PySide6 import QtGui, QtWidgets

from imperialism_remake.client.common.main_map import MainMap
from imperialism_remake.server.models.structure import Structure
from imperialism_remake.server.models.structure_type import StructureType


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
