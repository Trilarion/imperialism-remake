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
The rules for changing the map of a scenario by hand, as in the scenario editor. They keep the terrain, resources,
provinces, rivers and roads of a tile consistent.
"""

import random

from imperialism_remake.domain.enums import TerrainResourceType, TerrainType
from imperialism_remake.domain.scenario import Scenario
from imperialism_remake.domain.scenario_data import River

#: the terrain on which each resource is found, fish is only found at sea (see set_fish)
TERRAIN_OF_RESOURCE: dict[TerrainResourceType, TerrainType] = {
    TerrainResourceType.ORE: TerrainType.HILLS,
    TerrainResourceType.COAL: TerrainType.HILLS,
    TerrainResourceType.COTTON: TerrainType.PLAIN,
    TerrainResourceType.FOREST: TerrainType.PLAIN,
    TerrainResourceType.ORCHARD: TerrainType.PLAIN,
    TerrainResourceType.GRAIN: TerrainType.PLAIN,
    TerrainResourceType.SCRUBFOREST: TerrainType.PLAIN,
    TerrainResourceType.SHEEP: TerrainType.HILLS,
    TerrainResourceType.OIL: TerrainType.SWAMP,
    TerrainResourceType.HORSE: TerrainType.PLAIN,
    TerrainResourceType.BUFFALO: TerrainType.PLAIN,
}


def set_terrain(scenario: Scenario, column: int, row: int, terrain: int) -> None:
    """
    Change the terrain of a tile. Sea does not belong to a province, and fish does not stay on land.

    Args:
        scenario: The scenario.
        column: Column of the tile.
        row: Row of the tile.
        terrain: The new terrain (value of a TerrainType).
    """
    scenario.set_terrain_at(column, row, terrain)
    if terrain == TerrainType.SEA.value:
        province = scenario.province_at(column, row)
        if province is not None:
            scenario.remove_province_map_tile(province, [column, row])
    elif has_fish(scenario, column, row):
        scenario.set_terrain_resource_at(column, row, 0)


def set_resource(scenario: Scenario, column: int, row: int, resource: int) -> None:
    """
    Change the resource of a land tile. The tile gets the terrain on which the resource is found.

    Args:
        scenario: The scenario.
        column: Column of the tile.
        row: Row of the tile.
        resource: The new resource (value of a TerrainResourceType), but not fish.

    Raises:
        ValueError: If the resource is unknown or not found on land.
    """
    terrain = TERRAIN_OF_RESOURCE.get(TerrainResourceType(resource))
    if terrain is None:
        raise ValueError('The resource {} is not found on land.'.format(resource))
    scenario.set_terrain_resource_at(column, row, resource)
    scenario.set_terrain_at(column, row, terrain.value)


def has_fish(scenario: Scenario, column: int, row: int) -> bool:
    """
    Return whether a tile has fish.

    Args:
        scenario: The scenario.
        column: Column of the tile.
        row: Row of the tile.

    Returns:
        Whether it has fish.
    """
    return scenario.terrain_resource_at(column, row) == TerrainResourceType.FISH.value


def set_fish(scenario: Scenario, column: int, row: int, fish: bool) -> None:
    """
    Add fish to a sea tile or remove it.

    Args:
        scenario: The scenario.
        column: Column of the tile.
        row: Row of the tile.
        fish: Whether the tile has fish afterwards.

    Raises:
        ValueError: If the tile is land.
    """
    if scenario.is_land_at(column, row):
        raise ValueError('There is no fish on land.')
    scenario.set_terrain_resource_at(column, row, TerrainResourceType.FISH.value if fish else 0)


def river_starting_at(scenario: Scenario, column: int, row: int) -> River | None:
    """
    Return the river that starts on a tile. Only there it can be shortened.

    Args:
        scenario: The scenario.
        column: Column of the tile.
        row: Row of the tile.

    Returns:
        The river (see Scenario.get_rivers), None if there is none.
    """
    return next((river for river in scenario.get_rivers() if river.tiles[:1] == [[column, row]]), None)


def river_to_extend(scenario: Scenario, column: int, row: int) -> River | None:
    """
    Return the river that can be extended to a tile: it starts on a neighbor and no river is on the tile.

    Args:
        scenario: The scenario.
        column: Column of the tile.
        row: Row of the tile.

    Returns:
        The river (see Scenario.get_rivers), None if there is none.
    """
    if _is_on_river(scenario, column, row):
        return None
    neighbors = scenario.neighbored_tiles(column, row)
    return next((river for river in scenario.get_rivers() if river.tiles and river.tiles[0] in neighbors), None)


def can_start_river(scenario: Scenario, column: int, row: int) -> bool:
    """
    Return whether a new river can flow from a tile into the sea: it is next to the sea and no river is on it.

    Args:
        scenario: The scenario.
        column: Column of the tile.
        row: Row of the tile.

    Returns:
        Whether a river can start there.
    """
    return not _is_on_river(scenario, column, row) and bool(_neighbored_sea_tiles(scenario, column, row))


def start_river(scenario: Scenario, column: int, row: int) -> None:
    """
    Add a river from a tile to one of the neighbored sea tiles, chosen at random.

    Args:
        scenario: The scenario.
        column: Column of the tile.
        row: Row of the tile, it is next to the sea.
    """
    scenario.add_river('Unknown', [[column, row], random.choice(_neighbored_sea_tiles(scenario, column, row))])


def extend_river(river: River, column: int, row: int) -> None:
    """
    Let a river start on another tile.

    Args:
        river: The river.
        column: Column of the new first tile.
        row: Row of the new first tile.
    """
    river.tiles.insert(0, [column, row])


def shorten_river(river: River) -> None:
    """
    Remove the first tile of a river. A river needs two tiles, so nothing remains of a river with only two.

    Args:
        river: The river.
    """
    if len(river.tiles) > 2:
        del river.tiles[0]
    else:
        river.tiles.clear()


def can_connect_road(scenario: Scenario, column: int, row: int) -> bool:
    """
    Return whether a road from a neighbor can be connected to a tile: a road or a town is there. Roads can thereby be
    started next to towns, extended, joined and closed into loops.

    Args:
        scenario: The scenario.
        column: Column of the tile.
        row: Row of the tile.

    Returns:
        Whether a road can be connected.
    """
    return scenario.is_on_road(row, column) \
        or scenario.town_location(scenario.province_at(column, row)) == [column, row]


def _is_on_river(scenario: Scenario, column: int, row: int) -> bool:
    """
    Return whether a river is on a tile.

    Args:
        scenario: The scenario.
        column: Column of the tile.
        row: Row of the tile.

    Returns:
        Whether there is one.
    """
    return any([column, row] in river.tiles for river in scenario.get_rivers())


def _neighbored_sea_tiles(scenario: Scenario, column: int, row: int) -> list[list[int]]:
    """
    Return the neighbors of a tile that are sea.

    Args:
        scenario: The scenario.
        column: Column of the tile.
        row: Row of the tile.

    Returns:
        The tiles [column, row].
    """
    return [tile for tile in scenario.neighbored_tiles(column, row) if not scenario.is_land_at(*tile)]
