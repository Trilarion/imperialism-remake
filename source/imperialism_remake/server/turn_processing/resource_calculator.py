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
Provide resource calculator functionality.
"""

from imperialism_remake.server.models.raw_resource_type import RawResourceType
from imperialism_remake.server.models.structure_type import StructureType
from imperialism_remake.server.models.terrain_resource_type import TerrainResourceType


class ResourceCalculator:
    """
    Represent resource calculator.
    """
    def __init__(self, server_scenario, nation_id, old_roads, old_structures) -> None:
        """
        Initialize the instance.

        Args:
            server_scenario: Value used for server scenario.
            nation_id: Value used for nation id.
            old_roads: Value used for old roads.
            old_structures: Value used for old structures.
        """
        self._server_scenario = server_scenario
        self._nation_id = nation_id
        self._old_roads = old_roads
        self._old_structures = old_structures
        self._capital_col, self._capital_row = self._server_scenario.get_capital_position(self._nation_id)
        self._own_tiles = self._server_scenario.tiles_of_nation(self._nation_id)

        self._produced_raw_resources = {}

        self._collectable_raw_resources = [TerrainResourceType.BUFFALO.value, TerrainResourceType.HORSE.value,
                                           TerrainResourceType.SHEEP.value, TerrainResourceType.SCRUBFOREST.value,
                                           TerrainResourceType.GRAIN.value, TerrainResourceType.ORCHARD.value,
                                           TerrainResourceType.FOREST.value, TerrainResourceType.COTTON.value,
                                           TerrainResourceType.FISH.value]

    def calculate(self) -> None:
        """
        Perform the calculate operation.
        """
        self._calculate_produced_raw_resources()

    def _collectable_neighbored_tiles(self, column: int, row: int) -> list[list[int]]:
        """
        Return the neighbors of a tile from which the nation collects: its own tiles and fishing grounds. These are at
        sea, which belongs to nobody.

        Args:
            column: Column of the tile.
            row: Row of the tile.

        Returns:
            The tiles [column, row].
        """
        return [tile for tile in self._server_scenario.neighbored_tiles(column, row)
                if tuple(tile) in self._own_tiles or self._is_fishing_ground(*tile)]

    def _is_fishing_ground(self, column: int, row: int) -> bool:
        """
        Return whether a tile is sea with fish. Other resources at sea, for example left over from former land, do not
        count.

        Args:
            column: Column of the tile.
            row: Row of the tile.

        Returns:
            Whether the tile is a fishing ground.
        """
        return not self._server_scenario.is_land_at(column, row) \
            and self._server_scenario.get_raw_resource_type(row, column) == RawResourceType.FISH

    def _calculate_produced_raw_resources(self) -> None:
        """
        Calculate produced raw resources.
        """
        forward_road_hash_map = {}
        backward_road_hash_map = {}
        for start, stop in self._old_roads:
            # only roads on own land connect, so warehouses on foreign land are never reached
            if (start[1], start[0]) not in self._own_tiles or (stop[1], stop[0]) not in self._own_tiles:
                continue

            if start not in forward_road_hash_map:
                forward_road_hash_map[start] = [stop]
            else:
                forward_road_hash_map[start].append(stop)

            if stop not in backward_road_hash_map:
                backward_road_hash_map[stop] = [start]
            else:
                backward_road_hash_map[stop].append(start)

        def __get_wh_structure(structures, position):
            """
            Return wh structure.

            Args:
                structures: Value used for structures.
                position: Value used for position.

            Returns:
                Result produced by this operation.
            """
            if position[0] in structures and position[1] in structures[position[0]]:
                for structure in structures[position[0]][position[1]]:
                    if structure.get_type() == StructureType.WAREHOUSE:
                        return structure
            return None

        def __get_not_wh_structure(structures, position):
            """
            Return not wh structure.

            Args:
                structures: Value used for structures.
                position: Value used for position.

            Returns:
                Result produced by this operation.
            """
            if position[0] in structures and position[1] in structures[position[0]]:
                for structure in structures[position[0]][position[1]]:
                    if structure.get_type() != StructureType.WAREHOUSE:
                        return structure
            return None

        def __add_neighbor_not_wh_structures(capital_reachable_structures, row, col) -> None:
            """
            Add neighbor not wh structures.

            Args:
                capital_reachable_structures: Value used for capital reachable structures.
                row: Value used for row.
                col: Value used for col.
            """
            for neighbour_tile_col, neighbour_tile_row in self._collectable_neighbored_tiles(col, row):
                __add_not_wh_structure(capital_reachable_structures, neighbour_tile_row, neighbour_tile_col)

        def __add_not_wh_structure(capital_reachable_structures, row, col) -> None:
            """
            Add not wh structure.

            Args:
                capital_reachable_structures: Value used for capital reachable structures.
                row: Value used for row.
                col: Value used for col.
            """
            not_wh = __get_not_wh_structure(self._old_structures, (row, col))
            if not_wh is not None:
                capital_reachable_structures.add(not_wh)

        capital_reachable_warehouses = []
        queue = [(self._capital_row, self._capital_col)]
        visited = set()
        visited.add((self._capital_row, self._capital_col))
        while len(queue) > 0:
            road_part = queue.pop()
            # every tile is visited only once, so every warehouse is collected only once
            warehouse = __get_wh_structure(self._old_structures, road_part)
            if warehouse is not None:
                capital_reachable_warehouses.append(warehouse)
            if road_part in forward_road_hash_map:
                for road_other_part in forward_road_hash_map[road_part]:
                    if road_other_part not in visited:
                        queue.insert(0, road_other_part)
                        visited.add(road_other_part)
            if road_part in backward_road_hash_map:
                for road_other_part in backward_road_hash_map[road_part]:
                    if road_other_part not in visited:
                        queue.insert(0, road_other_part)
                        visited.add(road_other_part)

        # collect reources using structures
        capital_reachable_structures = set()
        for wh in capital_reachable_warehouses:
            row, col = wh.get_position()
            __add_not_wh_structure(capital_reachable_structures, row, col)
            __add_neighbor_not_wh_structures(capital_reachable_structures, row, col)

        __add_neighbor_not_wh_structures(capital_reachable_structures,
                                         self._capital_row, self._capital_col)

        for structure in capital_reachable_structures:
            raw_resource_type = structure.get_raw_resource_type()
            if raw_resource_type not in self._produced_raw_resources:
                self._produced_raw_resources[raw_resource_type] = 0
            self._produced_raw_resources[raw_resource_type] += structure.get_level()

        # collect resources with no structures
        # a set, because a tile in the area of several warehouses or the capital delivers only once
        reachable_terrain_resources = set()
        for wh in capital_reachable_warehouses:
            row, col = wh.get_position()
            terrain_resource = self._server_scenario.terrain_resource_at(col, row)
            if terrain_resource in self._collectable_raw_resources:
                reachable_terrain_resources.add((row, col))
            for neighbour_tile_col, neighbour_tile_row in self._collectable_neighbored_tiles(col, row):
                terrain_resource = self._server_scenario.terrain_resource_at(neighbour_tile_col, neighbour_tile_row)
                if terrain_resource in self._collectable_raw_resources:
                    reachable_terrain_resources.add((neighbour_tile_row, neighbour_tile_col))

        for neighbour_tile_col, neighbour_tile_row in self._collectable_neighbored_tiles(self._capital_col,
                                                                                          self._capital_row):
            terrain_resource = self._server_scenario.terrain_resource_at(neighbour_tile_col, neighbour_tile_row)
            if terrain_resource in self._collectable_raw_resources:
                reachable_terrain_resources.add((neighbour_tile_row, neighbour_tile_col))

        for position in reachable_terrain_resources:
            raw_resource_type = self._server_scenario.get_raw_resource_type(position[0], position[1])
            if raw_resource_type is not None:
                if raw_resource_type not in self._produced_raw_resources:
                    self._produced_raw_resources[raw_resource_type] = 0
                self._produced_raw_resources[raw_resource_type] += 1

    def update_raw_resources(self, raw_resources) -> None:
        """
        Update raw resources.

        Args:
            raw_resources: Value used for raw resources.
        """
        for name, raw_resource in self._produced_raw_resources.items():
            raw_resources[name] += raw_resource
