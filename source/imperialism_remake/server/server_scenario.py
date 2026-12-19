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
import collections
import copy
import logging
import math
import typing
import uuid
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
from imperialism_remake.server.models.terrain_resource_type import TerrainResourceType
from imperialism_remake.server.models.terrain_type import TerrainType
from imperialism_remake.server.models.workforce import Workforce

logger: logging.Logger = logging.getLogger(__name__)

#: errors of an unknown scenario id, a file that cannot be read or written or is not a valid scenario archive
SCENARIO_ERRORS = (ValueError, KeyError, IndexError, OSError, zipfile.BadZipFile, zlib.error)

#: color of nations without one, differs from the light gray background of the political maps
DEFAULT_NATION_COLOR = '#808080'

#: first and last year of a game in scenarios that do not define them
DEFAULT_GAME_YEAR_RANGE = (1814, 1914)


# rivers are a plain list of tile lists that is searched linearly, which is fast enough for the few rivers of a map

class ServerScenario:
    """
    Has several dictionaries (properties, provinces, nations) and a list (map) defining everything.

    * _properties is a dictionary with keys from constants.ScenarioProperties
    * _provinces is a dictionary with
    * _nations is a
    * _maps is a dictionary of different maps (terrain, resource)
      each map is a linear list, the map size is a scenario property
    * rules are the rules of the game (ScenarioRules)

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

    @property
    def rules(self) -> ScenarioRules | None:
        """
        Return the rules of the game.

        Returns:
            The rules, None if the scenario has none yet.
        """
        return self._scenario_base.rules

    def load_rules(self) -> None:
        """
        Load the ruleset that the scenario names (ScenarioProperty.RULES) from the folder of rulesets.
        """
        rule_file = constants.extend(constants.SCENARIO_RULESET_FOLDER, self[constants.ScenarioProperty.RULES])
        self._scenario_base.rules = ScenarioRules.from_file(rule_file)

    def update_scenario_base(self, scenario_base) -> None:
        """
        Update scenario base.

        Args:
            scenario_base: Value used for scenario base.
        """
        self._scenario_base = scenario_base

    def is_technology_available(self, tech_type: TechnologyType) -> bool:
        """
        Return whether a technology is available. All nations have the starting technologies of the rules.

        Args:
            tech_type: The technology.

        Returns:
            True if it is available.
        """
        return tech_type in self.rules.starting_technologies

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

        Raises:
            SCENARIO_ERRORS: If the file cannot be read, is not a valid and consistent scenario archive or
                names no rules.
        """
        logger.debug('from_file file: %s', file_path)

        server_scenario = ServerScenario(ServerScenarioBase())

        archive = scenario_archive.ScenarioArchive.read(file_path)
        archive.check_consistency()
        properties, maps, provinces, nations = archive.to_runtime()
        server_scenario.get_scenario_base().properties = properties
        server_scenario.get_scenario_base().maps = maps
        server_scenario.get_scenario_base().provinces = provinces
        server_scenario.get_scenario_base().nations = nations
        # files saved after their player nation was removed can still name it
        server_scenario._forget_unknown_player_nation()

        # read rule file
        if constants.ScenarioProperty.RULES not in properties:
            raise ValueError('The scenario {!r} names no rules.'.format(file_path))
        server_scenario.load_rules()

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

    def has_road(self, start: typing.Sequence[int], stop: typing.Sequence[int]) -> bool:
        """
        Return whether a road section connects two tiles, in whichever direction it is stored.

        Args:
            start: One tile (row, column) of the section.
            stop: The other tile (row, column) of the section.

        Returns:
            Whether the section exists.
        """
        start, stop = tuple(start), tuple(stop)
        roads = self._scenario_base.maps[ServerScenarioBase.ROAD]
        return (start, stop) in roads or (stop, start) in roads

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

    def is_land_at(self, column, row) -> bool:
        """
        Return whether a position is a land tile of the map.

        Args:
            column: Column position
            row: Row position

        Returns:
            True for land, False for sea and positions outside of the map.
        """
        properties = self._scenario_base.properties
        if not (0 <= column < properties[constants.ScenarioProperty.MAP_COLUMNS]
                and 0 <= row < properties[constants.ScenarioProperty.MAP_ROWS]):
            return False
        return self.terrain_at(column, row) != TerrainType.SEA.value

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

    def get_raw_resource_type(self, row, column) -> RawResourceType | None:
        """
        Return the raw resource that the terrain resource of a tile yields.

        Args:
            row: Row of the tile.
            column: Column of the tile.

        Returns:
            The raw resource, None if the tile has no terrain resource.
        """
        terrain_resource = self.terrain_resource_at(column, row)
        if terrain_resource == 0:
            return None
        return self.rules.terrain_resource(TerrainResourceType(terrain_resource)).raw_resource_type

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
            # north-west, even rows start left of odd rows
            if row > 0 and (row % 2 == 1 or column > 0):
                if row % 2 == 0:
                    # even rows (0, 2, 4, ..)
                    return [column - 1, row - 1]
                else:
                    # odd rows (1, 3, 5, ..)
                    return [column, row - 1]
            else:
                return None
        elif direction is constants.TileDirections.NORTH_EAST:
            # north-east, odd rows end right of even rows
            if row > 0 and (
                    row % 2 == 0 or column < self._scenario_base.properties[constants.ScenarioProperty.MAP_COLUMNS] - 1):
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
            # south-east, odd rows end right of even rows
            if row < self._scenario_base.properties[constants.ScenarioProperty.MAP_ROWS] - 1 and (
                    row % 2 == 0 or column < self._scenario_base.properties[constants.ScenarioProperty.MAP_COLUMNS] - 1):
                if row % 2 == 0:
                    # even rows (0, 2, 4, ..)
                    return [column, row + 1]
                else:
                    # odd rows (1, 3, 5, ..)
                    return [column + 1, row + 1]
            else:
                return None
        elif direction is constants.TileDirections.SOUTH_WEST:
            # south-west, even rows start left of odd rows
            if row < self._scenario_base.properties[constants.ScenarioProperty.MAP_ROWS] - 1 and (
                    row % 2 == 1 or column > 0):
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
        Return the neighbored tiles in all directions (see neighbor_position()). Tiles at the edge of the map have fewer
        neighbors.

        Args:
            column: Column of the tile.
            row: Row of the tile.

        Returns:
            Neighbored tiles [column, row] inside the map.
        """
        neighbors = (self.neighbor_position(column, row, direction) for direction in constants.TileDirections)
        return [neighbor for neighbor in neighbors if neighbor is not None]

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
        Given a key, returns a scenario property. One can only obtain properties that have been set before, except for
        the description and the range of game years, which have defaults.

        Args:
            key: The key

        Returns:
            The value

        Raises:
            RuntimeError: If the property is absent and has no default.
        """
        if key not in self._scenario_base.properties:
            # new scenarios do not have these properties, the defaults are not stored
            if key == constants.ScenarioProperty.DESCRIPTION:
                return ''
            if key == constants.ScenarioProperty.GAME_YEAR_RANGE:
                return DEFAULT_GAME_YEAR_RANGE
            raise RuntimeError('Unknown property {}.'.format(key))
        return self._scenario_base.properties[key]

    @staticmethod
    def _unused_id(elements: dict[int, dict]) -> int:
        """
        Return an id for a new province or nation. The number of elements is not suitable, because removing elements
        leaves gaps in the ids.

        Args:
            elements: The existing provinces or nations by id.

        Returns:
            The id after the highest existing one.
        """
        return max(elements, default=-1) + 1

    def add_province(self) -> int:
        """
        Creates a new (nation-less) province and returns the id of it.

        Returns:
            Result produced by this operation.
        """
        province = self._unused_id(self._scenario_base.provinces)

        logger.debug('add_province province:%s', province)

        self._scenario_base.provinces[province] = {
            constants.ProvinceProperty.TILES: [],
            constants.ProvinceProperty.NATION: None
        }
        return province

    def remove_province(self, province) -> None:
        """
        Removes a province. Call from editor. This has irreversible and very far reaching consequences. If it was the
        capital province of a nation, the nation has no capital province afterwards.

        Args:
            province: Province

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        logger.debug('remove_province province:%s', province)

        if province not in self._scenario_base.provinces:
            raise RuntimeError('Unknown province {}.'.format(province))

        self._remove_province_from_nations(province)

        # delete province
        del self._scenario_base.provinces[province]

    def _remove_province_from_nations(self, province) -> None:
        """
        Remove all references of nations to a province, including as their capital. A province without a nation has
        none.

        Args:
            province: Province
        """
        for nation in self._scenario_base.nations.values():
            if province in nation[constants.NationProperty.PROVINCES]:
                nation[constants.NationProperty.PROVINCES].remove(province)
            if nation.get(constants.NationProperty.CAPITAL_PROVINCE) == province:
                del nation[constants.NationProperty.CAPITAL_PROVINCE]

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
        Moves a tile to a province. If the town of its previous province was there, that province has no town
        afterwards. Nothing changes if the tile already belongs to the province or the province does not exist.

        Args:
            province: The new province.
            position: The tile [column, row].
        """
        logger.debug('add_province_map_tile province:%s, position:%s', province, position)

        if province in self._scenario_base.provinces:
            previous_province = self.province_at(position[0], position[1])
            if previous_province == province:
                return
            self.remove_province_map_tile(previous_province, position)
            self._scenario_base.provinces[province][constants.ProvinceProperty.TILES].append(position)

    def remove_province_map_tile(self, province, position) -> None:
        """
        Removes a tile from a province. If its town was there, the province has no town afterwards.

        Args:
            province: The province.
            position: The tile [column, row].
        """
        logger.debug('remove_province_map_tile province:%s, position:%s', province, position)

        if province in self._scenario_base.provinces and position in self._scenario_base.provinces[province][
            constants.ProvinceProperty.TILES]:
            self._scenario_base.provinces[province][constants.ProvinceProperty.TILES].remove(position)
            if self.town_location(province) == position:
                del self._scenario_base.provinces[province][constants.ProvinceProperty.TOWN_LOCATION]

    def nation_of_province(self, province) -> int | None:
        """
        Return the nation a province belongs to.

        Args:
            province: The province.

        Returns:
            The nation, None if the province does not exist or belongs to no nation.
        """
        return self._scenario_base.provinces.get(province, {}).get(constants.ProvinceProperty.NATION)

    def town_location(self, province) -> list[int] | None:
        """
        Return where the town of a province is.

        Args:
            province: The province.

        Returns:
            The tile [column, row], None if the province does not exist or has no town.
        """
        return self._scenario_base.provinces.get(province, {}).get(constants.ProvinceProperty.TOWN_LOCATION)

    def set_town(self, province, column: int, row: int) -> None:
        """
        Place the town of a province. It replaces the previous town, each province has only one.

        Args:
            province: The province.
            column: Column of the tile.
            row: Row of the tile.

        Raises:
            RuntimeError: If the province does not exist.
            ValueError: If the tile does not belong to the province or is sea.
        """
        position = [column, row]
        if position not in self.province_property(province, constants.ProvinceProperty.TILES):
            raise ValueError('Tile {} does not belong to province {}.'.format(position, province))
        if self.terrain_at(column, row) == TerrainType.SEA.value:
            raise ValueError('Tile {} is sea.'.format(position))
        self.set_province_property(province, constants.ProvinceProperty.TOWN_LOCATION, position)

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

        # linear search over all provinces, a tile to province index would be faster but must follow every tile change
        position = [column, row]
        for province in self._scenario_base.provinces:
            if position in self._scenario_base.provinces[province][constants.ProvinceProperty.TILES]:
                return province
        return None

    def transfer_province_to_nation(self, province, nation) -> None:
        """
        Moves a province to a nation. If it was the capital province of its previous nation, that nation has no capital
        province afterwards. Nothing changes if the province already belongs to the nation.

        Args:
            province: Value used for province.
            nation: Value used for nation.

        Raises:
            RuntimeError: If the province or the nation does not exist.
        """
        logger.debug('transfer_province_to_nation province:%s, nation:%s', province, nation)

        if province not in self._scenario_base.provinces:
            raise RuntimeError('Unknown province {}.'.format(province))
        if nation not in self._scenario_base.nations:
            raise RuntimeError('Unknown nation {}.'.format(nation))
        if self._scenario_base.provinces[province].get(constants.ProvinceProperty.NATION) == nation:
            return

        self._remove_province_from_nations(province)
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

    def tiles_of_nation(self, nation) -> set[tuple[int, int]]:
        """
        Return all tiles of a nation. To check many tiles this is faster than nation_at.

        Args:
            nation: The nation.

        Returns:
            Tiles (column, row) of all provinces of the nation.
        """
        return {tuple(tile) for province in self.provinces_of_nation(nation)
                for tile in self.province_property(province, constants.ProvinceProperty.TILES)}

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
        nation = self._unused_id(self._scenario_base.nations)

        logger.debug('add_nation nation:%s', nation)

        self._scenario_base.nations[nation] = {
            constants.NationProperty.PROVINCES: [],
        }
        return nation

    def remove_nation(self, nation) -> None:
        """
        Removes a nation. Call from editor. This has irreversible and very far reaching consequences. If it was the
        nation of the player, the scenario has no player nation afterwards.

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
        self._forget_unknown_player_nation()

    def _forget_unknown_player_nation(self) -> None:
        """
        Remove the player nation if there is no such nation. Scenarios without a player nation are allowed.
        """
        if self.get_player_nation() not in self._scenario_base.nations:
            self._scenario_base.properties.pop(constants.ScenarioProperty.PLAYER_NATION, None)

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
        Gets a nation property. Only for nations that exist. Absent properties have defaults, except for the provinces.

        Args:
            nation_key: Id of the nation.
            property_key: The property (constants.NationProperty).

        Returns:
            The value or the default of an absent property. The capital province is None if the nation has none.

        Raises:
            RuntimeError: If the nation does not exist or the property is absent and has no default.
        """
        logger.debug('nation_property nation_key:%s, property_key:%s', nation_key, property_key)

        try:
            nation = self._scenario_base.nations[nation_key]
        except KeyError:
            raise RuntimeError('Unknown nation "{}" (known nations: {}).'
                               .format(nation_key, ", ".join([str(key) for key in self._scenario_base.nations])))
        # these properties can be absent: scenarios need not store them, new nations do not have them and clients do not
        # get those of other nations
        if constants.NationProperty.ASSETS not in nation:
            nation[constants.NationProperty.ASSETS] = NationAsset(nation_key)
        if constants.NationProperty.PROSPECTOR_RESOURCE_STATE not in nation:
            nation[constants.NationProperty.PROSPECTOR_RESOURCE_STATE] = {}
        if property_key in nation:
            return nation[property_key]
        # these defaults are not stored, so that saving a scenario does not add them
        defaults = {
            constants.NationProperty.COLOR: DEFAULT_NATION_COLOR,
            constants.NationProperty.NAME: 'Nation {}'.format(nation_key),
            constants.NationProperty.DESCRIPTION: '',
            constants.NationProperty.CAPITAL_PROVINCE: None
        }
        try:
            return defaults[property_key]
        except KeyError:
            raise RuntimeError('Unknown nation property "{}" (known properties: {}).'
                               .format(property_key, ", ".join([str(key) for key in nation])))

    def nations_without_capital(self) -> list[int]:
        """
        Find the incomplete nations, that is those without a capital or whose capital has no town.

        Returns:
            Ids of the nations.
        """
        nations = []
        for nation in self.nations():
            capital = self.nation_property(nation, constants.NationProperty.CAPITAL_PROVINCE)
            if self.town_location(capital) is None:
                nations.append(nation)
        return nations

    def check_capitals(self) -> None:
        """
        Check that every nation has a capital with a town. Only then the scenario can be saved and played, also if
        players choose other nations.

        Raises:
            ValueError: If a nation has no capital or its capital has no town.
        """
        nations = self.nations_without_capital()
        if nations:
            names = ['{} ({})'.format(self.nation_property(nation, constants.NationProperty.NAME), nation)
                     for nation in nations]
            raise ValueError('Nations without a capital with a town: {}.'.format(', '.join(names)))

    def place_starting_workforces(self) -> None:
        """
        Give every nation without workers the starting workers of the rules. They are placed on the land tiles of the
        nation next to the town of its capital. This is done only once per game, so nations that lost all their workers
        do not get new ones when a saved game is loaded. All nations need a capital with a town (see check_capitals).
        """
        if self._scenario_base.properties.get(constants.ScenarioProperty.STARTING_WORKFORCES_PLACED):
            return
        self._scenario_base.properties[constants.ScenarioProperty.STARTING_WORKFORCES_PLACED] = True

        workforce_types = self.rules.starting_workforces
        for nation in self.nations():
            asset = self.get_nation_asset(nation)
            if asset.get_workforces():
                continue
            tiles = self._land_tiles_near_capital(nation, len(workforce_types))
            if len(tiles) < len(workforce_types):
                logger.warning('nation %s has land for only %s of %s starting workers', nation, len(tiles),
                               len(workforce_types))
            for workforce_type, (column, row) in zip(workforce_types, tiles):
                asset.add_or_update_workforce(Workforce(uuid.uuid4(), row, column, nation, workforce_type))

    def _land_tiles_near_capital(self, nation, count: int) -> list[tuple[int, int]]:
        """
        Find the land tiles of a nation that are closest to the town of its capital, without the tile of the town.
        Distances are measured across sea and other nations too, so land on other islands is found.

        Args:
            nation: The nation, it needs a capital with a town.
            count: The maximal number of tiles.

        Returns:
            Up to count tiles (column, row), the closest first.
        """
        own_tiles = self.tiles_of_nation(nation)
        town = tuple(self.town_location(self.nation_property(nation, constants.NationProperty.CAPITAL_PROVINCE)))

        found = []
        seen = {town}
        to_visit = collections.deque([town])
        while to_visit and len(found) < count:
            for neighbor in map(tuple, self.neighbored_tiles(*to_visit.popleft())):
                if neighbor not in seen:
                    seen.add(neighbor)
                    to_visit.append(neighbor)
                    if neighbor in own_tiles and self.is_land_at(*neighbor):
                        found.append(neighbor)
        return found[:count]

    def get_capital_position(self, nation_id):
        """
        Return capital position.

        Args:
            nation_id: Value used for nation id.

        Returns:
            Result produced by this operation.

        Raises:
            RuntimeError: If the nation does not exist or has no capital or the capital has no town.
        """
        logger.debug('get_capital_position nation_id:%s', nation_id)
        province_id = self.nation_property(nation_id, constants.NationProperty.CAPITAL_PROVINCE)
        if province_id is None:
            raise RuntimeError('Nation {} has no capital.'.format(nation_id))
        column, row = self.province_property(province_id, constants.ProvinceProperty.TOWN_LOCATION)
        logger.debug('get_capital_position column:%s, row:%s', column, row)
        return column, row

    def is_capital_at(self, row: int, column: int) -> bool:
        """
        Return whether the town of the capital of any nation is on a tile.

        Args:
            row: Row of the tile.
            column: Column of the tile.

        Returns:
            Whether the tile is a capital.
        """
        for nation in self.nations():
            town = self.town_location(self.nation_property(nation, constants.NationProperty.CAPITAL_PROVINCE))
            if town is not None and tuple(town) == (column, row):
                return True
        return False

    def save(self, file_name) -> None:
        """
        Saves/serializes all internal variables into a zipped archive. If that fails, an existing file is not changed.

        Args:
            file_name: Value used for file name.

        Raises:
            ValueError: If a nation has no capital or its capital has no town.
            OSError: If the file cannot be written.
        """
        logger.debug('save file_name:%s', file_name)

        self.check_capitals()

        self.to_archive().write(file_name)

    def to_archive(self) -> scenario_archive.ScenarioArchive:
        """
        Convert the scenario to the content of a scenario file. The rules are not part of it.

        Returns:
            The content, independent of later changes of the scenario.
        """
        return scenario_archive.ScenarioArchive.from_runtime(self._scenario_base.properties, self._scenario_base.maps,
                                                             self._scenario_base.provinces,
                                                             self._scenario_base.nations)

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
        invisible = {setting.id.value: setting.invisible for setting in self.rules.terrain_resources_settings}
        resources = scenario_base_for_nation.maps[ServerScenarioBase.RESOURCE]
        for i, terrain_resource in enumerate(resources):
            if terrain_resource != 0 and invisible[terrain_resource]:
                resources[i] = 0
        return scenario_base_for_nation
