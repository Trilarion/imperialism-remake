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
Defines a scenario, can be loaded and saved. Should only be known to the server, never to the client (which is a
thin client).
"""
import copy
import logging
import math
import typing
import zipfile
import zlib

from imperialism_remake.base import constants
from imperialism_remake.base.constants import NationProperty
from imperialism_remake.server.models.nation_asset import NationAsset
from imperialism_remake.server.models.prospector_resource_state import ProspectorResourceState
from imperialism_remake.server.models import scenario_archive
from imperialism_remake.server.models.raw_resource_type import RawResourceType
from imperialism_remake.server.models.scenario_rules import ScenarioRules
from imperialism_remake.server.models.server_scenario_base import ServerScenarioBase
from imperialism_remake.server.models.structure import Structure
from imperialism_remake.server.models.technology_type import TechnologyType

logger: logging.Logger = logging.getLogger(__name__)

#: errors of an unknown scenario id, a file that cannot be read or written or is not a valid scenario archive
SCENARIO_ERRORS = (ValueError, KeyError, IndexError, OSError, zipfile.BadZipFile, zlib.error)


# TODO rivers are implemented inefficiently

class ServerScenario:
    """
    Has several dictionaries (properties, provinces, nations) and a list (map) defining everything.

    * _properties is a dictionary with keys from constants.ScenarioProperties
    * _provinces is a dictionary with
    * _nations is a
    * _maps is a dictionary of different maps (terrain, resource)
      each map is a linear list, the map size is a scenario property
    * _rules is a dictionary of rules properties

    Notes:
    * See also constants.ScenarioProperties, constants.NationProperties, constants.ProvinceProperties
    * Each province has nation id stored.
    * Each nation has province ids stored.
    """

    def __init__(self, scenario_base) -> None:
        """
        Initialize the instance.

        Args:
            scenario_base: Value used for scenario base.
        """
        logger.debug("__init__")
        self._scenario_base = scenario_base

    def get_scenario_base(self):
        """
        Return scenario base.

        Returns:
            Result produced by this operation.
        """
        return self._scenario_base

    def update_scenario_base(self, scenario_base) -> None:
        """
        Update scenario base.

        Args:
            scenario_base: Value used for scenario base.
        """
        self._scenario_base = scenario_base

    def is_technology_available(self, tech_type: TechnologyType) -> bool:
        """
        Return whether technology available.

        Args:
            tech_type: Value used for tech type.

        Returns:
            Result produced by this operation.
        """
        return tech_type in self._scenario_base.available_technologies

    def set_player_nation(self, player_nation) -> None:
        """
        Set player nation.

        Args:
            player_nation: Value used for player nation.
        """
        self._scenario_base.properties[constants.ScenarioProperty.PLAYER_NATION] = player_nation

    def get_player_nation(self):
        """
        Return player nation.

        Returns:
            Result produced by this operation.
        """
        if constants.ScenarioProperty.PLAYER_NATION in self._scenario_base.properties:
            return self._scenario_base.properties[constants.ScenarioProperty.PLAYER_NATION]
        else:
            return None

    @staticmethod
    def from_file(file_path):
        """
        Load/deserialize all internal variables from a zipped archive

        Args:
            file_path: Value used for file path.

        Returns:
            Result produced by this operation.
        """
        # TODO what if not a valid scenario file, we should raise an error then

        logger.debug('from_file file: %s', file_path)

        server_scenario = ServerScenario(ServerScenarioBase())

        properties, maps, provinces, nations = scenario_archive.ScenarioArchive.read(file_path).to_runtime()
        server_scenario.get_scenario_base().properties = properties
        server_scenario.get_scenario_base().maps = maps
        server_scenario.get_scenario_base().provinces = provinces
        # TODO check all ids are smaller then len()

        server_scenario.get_scenario_base().nations = nations
        # TODO check all ids are smaller then len()

        # read rule file
        # TODO how to specify which rules file apply
        rule_file = constants.extend(constants.SCENARIO_RULESET_FOLDER,
                                     server_scenario[constants.ScenarioProperty.RULES])
        server_scenario.get_scenario_base().rules = ScenarioRules.from_file(
            rule_file
        ).to_runtime_data()

        if ServerScenarioBase.ROAD not in server_scenario._scenario_base.maps:
            server_scenario._scenario_base.maps[ServerScenarioBase.ROAD] = []

        if ServerScenarioBase.STRUCTURE not in server_scenario._scenario_base.maps:
            server_scenario._scenario_base.maps[ServerScenarioBase.STRUCTURE] = {}

        return server_scenario

    def create_empty_map(self, columns, rows) -> None:
        """
        Given a size, constructs a map (list of two sub lists with each the number of tiles entries) which is 0.

        Args:
            columns: Number of columns.
            rows: Number of rows.
        """

        logger.debug('create_empty_map columns:%s, rows:%s', columns, rows)

        self._scenario_base.properties[constants.ScenarioProperty.MAP_COLUMNS] = columns
        self._scenario_base.properties[constants.ScenarioProperty.MAP_ROWS] = rows
        number_tiles = columns * rows
        self._scenario_base.maps[ServerScenarioBase.TERRAIN] = [0] * number_tiles
        self._scenario_base.maps[ServerScenarioBase.RESOURCE] = [0] * number_tiles

        self._scenario_base.maps[ServerScenarioBase.ROAD] = []
        self._scenario_base.maps[ServerScenarioBase.STRUCTURE] = {}

    def add_river(self, name: str, tiles: list[list[int]]) -> None:
        """
        Add a named river composed of map tile coordinates.

        Args:
            name: River name.
            tiles: Ordered tile coordinates, each stored as a column and row.
        """
        logger.debug('add_river name:%s, tiles:%s', name, tiles)

        river = {'name': name, 'tiles': tiles}
        self._scenario_base.properties[constants.ScenarioProperty.RIVERS].extend([river])

    def get_rivers(self) -> list[dict[str, str | list[list[int]]]]:
        """
        Return rivers.

        Returns:
            River entries with a name and a sequence of tile coordinates.
        """
        return self._scenario_base.properties[constants.ScenarioProperty.RIVERS]

    def add_road(self, start: typing.Sequence[int], stop: typing.Sequence[int]) -> None:
        """
        Add a road section unless the same section already exists in either direction.

        Road sections are stored as tuples, so that equal sections compare equal and their tiles can be used as
        dictionary keys, whatever sequence type the caller passes.

        Args:
            start: Starting tile (row, column).
            stop: Ending tile (row, column).
        """
        start, stop = tuple(start), tuple(stop)
        roads = self._scenario_base.maps[ServerScenarioBase.ROAD]
        if (start, stop) not in roads and (stop, start) not in roads:
            logger.debug('add_road section start:%s, stop:%s', start, stop)
            roads.append((start, stop))
        else:
            logger.debug('add_road section start:%s, stop:%s already in roads. Skip.', start, stop)

    def remove_road(self, start: typing.Sequence[int], stop: typing.Sequence[int]) -> bool:
        """
        Remove a road section, in whichever direction it is stored.

        Args:
            start: One tile (row, column) of the section.
            stop: The other tile (row, column) of the section.

        Returns:
            Whether a section was removed.
        """
        start, stop = tuple(start), tuple(stop)
        roads = self._scenario_base.maps[ServerScenarioBase.ROAD]
        for section in ((start, stop), (stop, start)):
            if section in roads:
                roads.remove(section)
                logger.debug('remove_road section start:%s, stop:%s', start, stop)
                return True
        return False

    def is_on_road(self, row: int, column: int) -> bool:
        """
        Return whether a tile is the start or end of any road section.

        Args:
            row: Row of the tile.
            column: Column of the tile.

        Returns:
            Whether the tile is on a road.
        """
        tile = (row, column)
        return any(tile in section for section in self._scenario_base.maps[ServerScenarioBase.ROAD])

    def get_roads(self) -> list[tuple[tuple[int, int], tuple[int, int]]]:
        """
        Return roads.

        Returns:
            Road sections, each a pair of tiles (row, column).
        """
        return self._scenario_base.maps[ServerScenarioBase.ROAD]

    def add_structure(self, row: int, col: int, structure: Structure) -> None:
        """
        Adds structure

        Args:
            row: Value used for row.
            col: Value used for col.
            structure: Value used for structure.
        """
        logger.debug('add_structure r:%s, c:%s', row, col)
        if row not in self._scenario_base.maps[ServerScenarioBase.STRUCTURE]:
            self._scenario_base.maps[ServerScenarioBase.STRUCTURE][row] = {}
        if col not in self._scenario_base.maps[ServerScenarioBase.STRUCTURE][row]:
            self._scenario_base.maps[ServerScenarioBase.STRUCTURE][row][col] = []

        self._scenario_base.maps[ServerScenarioBase.STRUCTURE][row][col].append(structure)

    def get_structures_at(self, row: int, col: int) -> list[Structure] | None:
        """
        Return the structures at a map coordinate, if any are present.

        Args:
            row: Tile row.
            col: Tile column.

        Returns:
            Structures at the coordinate, or ``None`` if it has no entry.
        """
        if row not in self._scenario_base.maps[ServerScenarioBase.STRUCTURE]:
            return None
        if col not in self._scenario_base.maps[ServerScenarioBase.STRUCTURE][row]:
            return None

        return self._scenario_base.maps[ServerScenarioBase.STRUCTURE][row][col]

    def get_structures(self) -> dict[int, dict[int, list[Structure]]]:
        """
        Return structures grouped by row and column.

        Returns:
            Structure lists indexed by tile row and column.
        """
        return self._scenario_base.maps[ServerScenarioBase.STRUCTURE]

    def get_nation_asset(self, nation) -> NationAsset:
        """
        Return nation asset.

        Args:
            nation: Value used for nation.

        Returns:
            Result produced by this operation.
        """
        return self.nation_property(nation, constants.NationProperty.ASSETS)

    def set_nation_asset(self, nation, asset) -> None:
        """
        Set the asset value stored in a nation's properties.

        Args:
            nation: Nation whose asset value will be updated.
            asset: New asset value.
        """
        return self.set_nation_property(nation, constants.NationProperty.ASSETS, asset)

    def set_terrain_at(self, column, row, terrain) -> None:
        """
        Sets the terrain at a given position. Here, no check is performed for valid terrain.

        Args:
            column: Column position
            row: Row position
            terrain: Terrain value
        """
        logger.debug('set_terrain_at column:%s, row:%s, terrain:%s', column, row, terrain)

        self._scenario_base.maps[ServerScenarioBase.TERRAIN][self._map_index(column, row)] = terrain

    def terrain_at(self, column, row):
        """
        Returns the terrain at a given position of the map.

        Args:
            column: Column position
            row: Row position

        Returns:
            Terrain value
        """
        return self._scenario_base.maps[ServerScenarioBase.TERRAIN][self._map_index(column, row)]

    def terrain_name(self, terrain):
        """
        Get a special property from the rules.

        Args:
            terrain: Value used for terrain.

        Returns:
            Result produced by this operation.
        """
        # TODO move this to a special rules class. Only have rules() and setRules() here.
        return self._scenario_base.rules['terrain_settings'][terrain]['name']

    def terrain_resource_name(self, terrain):
        """
        Get a special property from the rules.

        Args:
            terrain: Value used for terrain.

        Returns:
            Result produced by this operation.
        """
        # TODO move this to a special rules class. Only have rules() and setRules() here.
        return self._scenario_base.rules['terrain_resources_settings'][terrain]['name']

    def set_terrain_resource_at(self, column, row, resource) -> None:
        """
        Sets the resource value at a given position. No check is performed for valid resources.

        Args:
            column: Column position
            row: Row position
            resource: Resource value
        """
        logger.debug('set_resource_at column:%s, row:%s, resource:%s', column, row, resource)
        self._scenario_base.maps[ServerScenarioBase.RESOURCE][self._map_index(column, row)] = resource

    def terrain_resource_at(self, column, row):
        """
        Returns the resource value at a given position of the map.

        Args:
            column: Column position
            row: Row position

        Returns:
            Resource value
        """
        return self._scenario_base.maps[ServerScenarioBase.RESOURCE][self._map_index(column, row)]

    def raw_resource_name(self, resource_type_value):
        """
        Get a special property from the rules.

        Args:
            resource_type_value: Value used for resource type value.

        Returns:
            Result produced by this operation.
        """
        # TODO move this to a special rules class. Only have rules() and setRules() here.
        return self._scenario_base.rules['raw_resources_settings'][resource_type_value]['name']

    def get_raw_resource_type(self, row, column) -> RawResourceType:
        """
        Return raw resource type.

        Args:
            row: Value used for row.
            column: Value used for column.

        Returns:
            Result produced by this operation.
        """
        terrain_resource = self.terrain_resource_at(column, row)
        if terrain_resource in self.get_terrain_resources_settings():
            terrain_resource_description = self.get_terrain_resources_settings()[terrain_resource]
            if terrain_resource_description is not None and 'raw_resource_type' in terrain_resource_description:
                return terrain_resource_description['raw_resource_type']
        return None

    def material_name(self, material):
        """
        Get a special property from the rules.

        Args:
            material: Value used for material.

        Returns:
            Result produced by this operation.
        """
        # TODO move this to a special rules class. Only have rules() and setRules() here.
        return self._scenario_base.rules['material_settings'][material]['name']

    def good_name(self, good):
        """
        Get a special property from the rules.

        Args:
            good: Value used for good.

        Returns:
            Result produced by this operation.
        """
        # TODO move this to a special rules class. Only have rules() and setRules() here.
        return self._scenario_base.rules['goods_settings'][good]['name']

    def set_nation_prospector_resource_state(self, nation_key, row, column, terrain_resource,
                                             state: ProspectorResourceState) -> None:
        """
        Set nation prospector resource state.

        Args:
            nation_key: Value used for nation key.
            row: Value used for row.
            column: Value used for column.
            terrain_resource: Value used for terrain resource.
            state: Value used for state.
        """
        nation = self._scenario_base.nations[nation_key]
        if constants.NationProperty.PROSPECTOR_RESOURCE_STATE not in nation:
            nation[constants.NationProperty.PROSPECTOR_RESOURCE_STATE] = {}

        if row not in nation[constants.NationProperty.PROSPECTOR_RESOURCE_STATE]:
            nation[constants.NationProperty.PROSPECTOR_RESOURCE_STATE][row] = {}

        nation[constants.NationProperty.PROSPECTOR_RESOURCE_STATE][row][column] = {terrain_resource: state}

    def get_nation_prospector_resource_state(self, nation_key, row, column):
        """
        Return nation prospector resource state.

        Args:
            nation_key: Value used for nation key.
            row: Value used for row.
            column: Value used for column.

        Returns:
            Result produced by this operation.
        """
        nation = self._scenario_base.nations[nation_key]
        if constants.NationProperty.PROSPECTOR_RESOURCE_STATE not in nation:
            return {0: ProspectorResourceState.HIDDEN}
        if row not in nation[constants.NationProperty.PROSPECTOR_RESOURCE_STATE]:
            return {0: ProspectorResourceState.HIDDEN}
        if column not in nation[constants.NationProperty.PROSPECTOR_RESOURCE_STATE][row]:
            return {0: ProspectorResourceState.HIDDEN}
        return nation[constants.NationProperty.PROSPECTOR_RESOURCE_STATE][row][column]

    @staticmethod
    def scene_position(column, row):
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

    def map_position(self, x, y):
        """
        Converts a scene position to a map position (or return (-1,-1) if outside of the possible coordinates.

        A scene position is the position in the QGraphicsScene containing the map view and normalized by
        the tile size. The reason this conversion is done here is that the knowledge about the direction of the
        shift of each second row is kept only here at the scenario and not spread out.

        Each second row is shifted right (positive) by one half, starting with the second.

        Args:
            x: Value used for x.
            y: Value used for y.

        Returns:
            Result produced by this operation.
        """
        row = math.floor(y)
        column = math.floor(x - (row % 2) / 2)
        if row < 0 or row >= self._scenario_base.properties[
            constants.ScenarioProperty.MAP_ROWS] or column < 0 or column >= \
                self._scenario_base.properties[constants.ScenarioProperty.MAP_COLUMNS]:
            return -1, -1
        return column, row

    def _map_index(self, column, row):
        """
        Internal function. Calculates the index in the linear map for a given 2D position (first row, then column)?

        Args:
            column: Value used for column.
            row: Value used for row.

        Returns:
            Result produced by this operation.
        """
        index = row * self._scenario_base.properties[constants.ScenarioProperty.MAP_COLUMNS] + column
        return index

    def neighbor_position(self, column, row, direction):
        """
        Given a position (column, row) and a direction (see constants.TileDirections) return the position of the
        next neighbour tile in that direction given our staggered tile layout where the second and all other odd
        rows are shifted half a tile to the right (positive). Returns None if we would be outside of the map area.

        Args:
            column: Value used for column.
            row: Value used for row.
            direction: Value used for direction.

        Returns:
            Result produced by this operation.
        """
        if direction is constants.TileDirections.WEST:
            # west
            if column > 0:
                return [column - 1, row]
            else:
                return None
        elif direction is constants.TileDirections.NORTH_WEST:
            # north-west
            if row > 0:
                if row % 2 == 0:
                    # even rows (0, 2, 4, ..)
                    return [column - 1, row - 1]
                else:
                    # odd rows (1, 3, 5, ..)
                    return [column, row - 1]
            else:
                return None
        elif direction is constants.TileDirections.NORTH_EAST:
            # north-east
            if row > 0:
                if row % 2 == 0:
                    # even rows (0, 2, 4, ..)
                    return [column, row - 1]
                else:
                    # odd rows (1, 3, 5, ..)
                    return [column + 1, row - 1]
            else:
                return None
        elif direction is constants.TileDirections.EAST:
            # east
            if column < self._scenario_base.properties[constants.ScenarioProperty.MAP_COLUMNS] - 1:
                return [column + 1, row]
            else:
                return None
        elif direction is constants.TileDirections.SOUTH_EAST:
            # south-east
            if row < self._scenario_base.properties[constants.ScenarioProperty.MAP_ROWS] - 1:
                if row % 2 == 0:
                    # even rows (0, 2, 4, ..)
                    return [column, row + 1]
                else:
                    # odd rows (1, 3, 5, ..)
                    return [column + 1, row + 1]
            else:
                return None
        elif direction is constants.TileDirections.SOUTH_WEST:
            # south-west
            if row < self._scenario_base.properties[constants.ScenarioProperty.MAP_ROWS] - 1:
                if row % 2 == 0:
                    # even rows (0, 2, 4, ..)
                    return [column - 1, row + 1]
                else:
                    # odd rows (1, 3, 5, ..)
                    return [column, row + 1]
            else:
                return None

    def neighbored_tiles(self, column, row):
        """
        For all directions, get all neighbored tiles. Just executes neighbor_position() for all possible
        TileDirections

        Args:
            column: Value used for column.
            row: Value used for row.

        Returns:
            Result produced by this operation.
        """
        tiles = []
        for direction in constants.TileDirections:
            tiles.append(self.neighbor_position(column, row, direction))
        return tiles

    def __setitem__(self, key, value) -> None:
        """
        Given a key and a value, sets a scenario property.

        Args:
            key: Value used for key.
            value: Value used for value.

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        if key not in constants.ScenarioProperty.__members__.values():
            raise RuntimeError('Not a valid ScenarioProperty: {}.'.format(key))
        self._scenario_base.properties[key] = value

    def __getitem__(self, key):
        """
        Given a key, returns a scenario property. One can only obtain properties that have been set before.

        Args:
            key: The key

        Returns:
            The value

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        if key not in self._scenario_base.properties:
            raise RuntimeError('Unknown property {}.'.format(key))
        return self._scenario_base.properties[key]

    def add_province(self) -> int:
        """
        Creates a new (nation-less) province and returns the id of it.

        Returns:
            Result produced by this operation.
        """
        province = len(
            self._scenario_base.provinces)  # this always works because we check after loading the integrity of the keys

        logger.debug('add_province province:%s', province)

        # TODO unless we delete provinces, some more checks might be good here (like first non-used)
        self._scenario_base.provinces[province] = {
            constants.ProvinceProperty.TILES: [],
            constants.ProvinceProperty.NATION: None
        }
        return province

    def remove_province(self, province) -> None:
        """
        Removes a province. Call from editor. This has irreversible and very far reaching consequences.

        Args:
            province: Province

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        logger.debug('remove_province province:%s', province)

        if province not in self._scenario_base.provinces:
            raise RuntimeError('Unknown province {}.'.format(province))

        # delete reference to province in nation
        nation = self._scenario_base.provinces[province][constants.ProvinceProperty.NATION]
        self._scenario_base.nations[nation][constants.NationProperty.PROVINCES].remove(province)

        # delete province
        del self._scenario_base.provinces[province]

    def set_province_property(self, province, key, value) -> None:
        """
        Sets a province property.

        Args:
            province: Value used for province.
            key: Value used for key.
            value: Value used for value.

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        # logger.debug('set_province_property province:%s, key:%s, value:%s', province, key, value)

        if province not in self._scenario_base.provinces:
            raise RuntimeError('Unknown province {}.'.format(province))
        if key not in constants.ProvinceProperty.__members__.values():
            raise RuntimeError('Not a valid ProvinceProperty: {}.'.format(key))
        self._scenario_base.provinces[province][key] = value

    def province_property(self, province, key):
        """
        Gets a province property. One can only obtain properties that have been set before and only for provinces
        that exist.

        Args:
            province: Value used for province.
            key: Value used for key.

        Returns:
            Result produced by this operation.

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        # logger.debug('province_property province:%s, key:%s', province, key)

        if province in self._scenario_base.provinces and key in self._scenario_base.provinces[province]:
            return self._scenario_base.provinces[province][key]
        else:
            raise RuntimeError('Unknown province {} or property {}.'.format(province, key))

    def change_province_map_tile(self, province, position) -> None:
        """
        Adds a position to a province.

        Args:
            province: Value used for province.
            position: Value used for position.

        Returns:
            Result produced by this operation.
        """
        logger.debug('add_province_map_tile province:%s, position:%s', province, position)

        if province in self._scenario_base.provinces:
            # todo remove from proper province
            self.remove_province_map_tile(self.province_at(position[0], position[1]), position)
            self._scenario_base.provinces[province][constants.ProvinceProperty.TILES].append(position)

    def remove_province_map_tile(self, province, position) -> None:
        """
        Adds a position to a province.

        Args:
            province: Value used for province.
            position: Value used for position.

        Returns:
            Result produced by this operation.
        """
        logger.debug('remove_province_map_tile province:%s, position:%s', province, position)

        if province in self._scenario_base.provinces and position in self._scenario_base.provinces[province][
            constants.ProvinceProperty.TILES]:
            self._scenario_base.provinces[province][constants.ProvinceProperty.TILES].remove(position)

    def provinces(self):
        """
        Return a list of ids for all provinces. A province is just an id for us.

        Returns:
            Result produced by this operation.
        """
        return self._scenario_base.provinces.keys()

    def provinces_of_nation(self, nation):
        """
        Return ids for all provinces in a nation.

        Args:
            nation: Value used for nation.

        Returns:
            Result produced by this operation.

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        logger.debug('provinces_of_nation nation:%s', nation)

        # TODO not needed, replace
        if nation in self._scenario_base.nations:
            return self._scenario_base.nations[nation][constants.NationProperty.PROVINCES]
        else:
            raise RuntimeError('Unknown nation {}.'.format(nation))

    def province_at(self, column, row):
        """
        Given a position (column, row) returns the province.

        Args:
            column: Map column
            row: Map row

        Returns:
            Province
        """
        # logger.debug('province_at column:%s, row:%s', column, row)

        #  TODO speed up by having a reference in the map. (see also programmers.SE question)
        position = [column, row]
        for province in self._scenario_base.provinces:
            if position in self._scenario_base.provinces[province][constants.ProvinceProperty.TILES]:
                return province
        return None

    def transfer_province_to_nation(self, province, nation) -> None:
        """
        Moves a province to a nation.

        Args:
            province: Value used for province.
            nation: Value used for nation.
        """
        logger.debug('transfer_province_to_nation province:%s, nation:%s', province, nation)

        # TODO this is not right yet
        # wire it in both ways
        self._scenario_base.nations[nation][constants.NationProperty.PROVINCES].append(province)
        self._scenario_base.provinces[province][constants.ProvinceProperty.NATION] = nation

    def nation_at(self, row, col):
        """
        Perform the nation at operation.

        Args:
            row: Value used for row.
            col: Value used for col.

        Returns:
            Result produced by this operation.
        """
        for nation in self.nations():
            provinces = self.provinces_of_nation(nation)
            for province in provinces:
                if [col, row] in self.province_property(province, constants.ProvinceProperty.TILES):
                    return nation
        return None

    def nations(self):
        """
        Return a list of ids for all nations. A nation is just an id for us.

        Returns:
            Result produced by this operation.
        """
        return self._scenario_base.nations.keys()

    def add_nation(self) -> int:
        """
        Add a new nation and returns it.

        Returns:
            Result produced by this operation.
        """
        nation = len(
            self._scenario_base.nations)  # this always gives a new unique number because we check after loading

        logger.debug('add_nation nation:%s', nation)

        # TODO as long as we do not delete nations, some more checks here might be good
        self._scenario_base.nations[nation] = {
            constants.NationProperty.PROVINCES: [],
        }
        return nation

    def remove_nation(self, nation) -> None:
        """
        Removes a nation. Call from editor. This has irreversible and very far reaching consequences.

        Args:
            nation: Nation

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        logger.debug('remove_nation nation:%s', nation)

        if nation not in self._scenario_base.nations:
            raise RuntimeError('Unknown nation {}.'.format(nation))

        # delete reference to nation in provinces
        for province in self._scenario_base.nations[nation][constants.NationProperty.PROVINCES]:
            self.set_province_property(province, constants.ProvinceProperty.NATION, None)

        # delete nation
        del self._scenario_base.nations[nation]

    def set_nation_property(self, nation, key, value) -> None:
        """
        Set nation property.

        Args:
            nation: Value used for nation.
            key: Value used for key.
            value: Value used for value.

        Returns:
            Result produced by this operation.

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        logger.debug('set_nation_property nation:%s, key:%s, value:%s', nation, key, value)

        if nation not in self._scenario_base.nations:
            raise RuntimeError('Unknown nation {}.'.format(nation))
        if key not in constants.NationProperty.__members__.values():
            raise RuntimeError('Not a valid NationProperty: {}.'.format(key))

        self._scenario_base.nations[nation][key] = value

    def nation_property(self, nation_key, property_key):
        """
        Gets a nation property. One can only obtain properties that have been set before and only for nations
        that exist.

        Args:
            nation_key: Value used for nation key.
            property_key: Value used for property key.

        Returns:
            Result produced by this operation.

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        logger.debug('nation_property nation_key:%s, property_key:%s', nation_key, property_key)

        try:
            nation = self._scenario_base.nations[nation_key]
        except KeyError:
            raise RuntimeError('Unknown nation "{}" (known nations: {}).'
                               .format(nation_key, ", ".join([str(key) for key in self._scenario_base.nations])))
        # TODO remove this once scenario is saved with this property
        if constants.NationProperty.ASSETS not in nation:
            nation[constants.NationProperty.ASSETS] = NationAsset(nation_key)
        if constants.NationProperty.PROSPECTOR_RESOURCE_STATE not in nation:
            nation[constants.NationProperty.PROSPECTOR_RESOURCE_STATE] = {}
        # end of TODO
        try:
            return nation[property_key]
        except KeyError:
            raise RuntimeError('Unknown nation property "{}" (known properties: {}).'
                               .format(property_key, ", ".join([str(key) for key in nation])))

    def get_capital_position(self, nation_id):
        """
        Return capital position.

        Args:
            nation_id: Value used for nation id.

        Returns:
            Result produced by this operation.
        """
        logger.debug('get_capital_position nation_id:%s', nation_id)
        province_id = self.nation_property(nation_id, constants.NationProperty.CAPITAL_PROVINCE)
        column, row = self.province_property(province_id, constants.ProvinceProperty.TOWN_LOCATION)
        logger.debug('get_capital_position column:%s, row:%s', column, row)
        return column, row

    def save(self, file_name) -> None:
        """
        Saves/serializes all internal variables into a zipped archive.

        Args:
            file_name: Value used for file name.
        """
        logger.debug('save file_name:%s', file_name)

        scenario_archive.ScenarioArchive.from_runtime(self._scenario_base.properties, self._scenario_base.maps,
                                                      self._scenario_base.provinces,
                                                      self._scenario_base.nations).write(file_name)

        # rules are never updated by this mechanism

    def get_terrain_settings(self):
        """
        Return terrain settings.

        Returns:
            Result produced by this operation.
        """
        return self._scenario_base.rules['terrain_settings']

    def get_terrain_resources_settings(self):
        """
        Return terrain resources settings.

        Returns:
            Result produced by this operation.
        """
        return self._scenario_base.rules['terrain_resources_settings']

    def get_raw_resources_settings(self):
        """
        Return raw resources settings.

        Returns:
            Result produced by this operation.
        """
        return self._scenario_base.rules['raw_resources_settings']

    def get_workforce_settings(self):
        """
        Return workforce settings.

        Returns:
            Result produced by this operation.
        """
        return self._scenario_base.rules['workforce_settings']

    def get_workforce_action_cursor_settings(self):
        """
        Return workforce action cursor settings.

        Returns:
            Result produced by this operation.
        """
        return self._scenario_base.rules['workforce_action_cursors']

    def get_structure_settings(self):
        """
        Return structure settings.

        Returns:
            Result produced by this operation.
        """
        return self._scenario_base.rules['structure_settings']

    def get_scenario_base_for_nation(self, nation_id):
        """
        Return scenario base for nation.

        Args:
            nation_id: Value used for nation id.

        Returns:
            Result produced by this operation.
        """
        scenario_base_for_nation = copy.deepcopy(self.get_scenario_base())
        # other nations' assets and prospector results are secret
        for key, nation in scenario_base_for_nation.nations.items():
            if key != nation_id:
                nation.pop(NationProperty.ASSETS, None)
                nation.pop(NationProperty.PROSPECTOR_RESOURCE_STATE, None)

        # make prospector resources invisible on map for a client
        for i, terrain_resource_on_map in enumerate(scenario_base_for_nation.maps[ServerScenarioBase.RESOURCE]):
            if terrain_resource_on_map != 0:
                terrain_resource_description = self.get_terrain_resources_settings()[terrain_resource_on_map]
                if terrain_resource_description is not None and 'invisible' in terrain_resource_description:
                    if terrain_resource_description['invisible']:
                        scenario_base_for_nation.maps[ServerScenarioBase.RESOURCE][i] = 0
        return scenario_base_for_nation
