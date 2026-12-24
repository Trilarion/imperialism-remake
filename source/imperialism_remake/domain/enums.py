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
Kinds of things in the game, as they are numbered in the rules and the scenario files, and the keys of a scenario.
"""

from enum import Enum, unique

from imperialism_remake.lib.common import auto_enum


class TerrainType(Enum):
    """
    Represent terrain type.
    """
    SEA = 0
    PLAIN = 1
    HILLS = 2
    MOUNTAINS = 3
    TUNDRA = 4
    SWAMP = 5
    DESERT = 6


class TerrainResourceType(Enum):
    """
    Represent terrain resource type.
    """
    GRAIN = 1
    ORCHARD = 2
    BUFFALO = 3
    COTTON = 4
    SHEEP = 5
    FOREST = 6
    SCRUBFOREST = 7
    OIL = 8
    COAL = 9
    ORE = 10
    HORSE = 11
    FISH = 12


class RawResourceType(Enum):
    """
    Represent raw resource type.
    """
    APPLE = 1
    WHEAT = 2
    MEAT = 3
    FISH = 4
    WOOD = 5
    OIL = 6
    ORE = 7
    COAL = 8
    MONEY = 9
    WOOL = 10
    COTTON = 11


class Materials(Enum):
    """
    Represent materials.
    """
    CANNED_FOOD = 1
    FABRIC = 2
    PAPER = 3
    STEEL = 4
    LUMBER = 5
    FUEL = 6


class Goods(Enum):
    """
    Represent goods.
    """
    CLOTHING = 1
    FURNITURE = 2
    HARDWARE = 3
    ARMAMENTS = 4


class StructureType(Enum):
    """
    Represent structure type.
    """
    WAREHOUSE = 1
    FARM_ELEVATOR = 2
    LOGGING = 3
    MINE = 4
    RANCH = 5


class TechnologyType(Enum):
    """
    Represent technology type.
    """
    ROAD_THROUGH_HILLS = 1
    ROAD_THROUGH_MOUNTAINS = 2
    ROAD_THROUGH_SWAMP = 3
    ROAD_THROUGH_PLAINS = 4
    ROAD_THROUGH_DESERT = 5
    ROAD_THROUGH_TUNDRA = 6
    PROSPECTOR_WORK_MOUNTAIN = 7
    PROSPECTOR_WORK_SWAMP = 8
    PROSPECTOR_WORK_HILLS = 9
    PROSPECTOR_WORK_DESERT = 10
    PROSPECTOR_WORK_TUNDRA = 11
    FORESTER_FOREST_LEVEL1 = 12
    FORESTER_FOREST_LEVEL2 = 13
    FORESTER_FOREST_LEVEL3 = 14
    FARMER_ORCHARD_LEVEL1 = 15
    FARMER_ORCHARD_LEVEL2 = 16
    FARMER_ORCHARD_LEVEL3 = 17
    FARMER_GRAIN_LEVEL1 = 18
    FARMER_GRAIN_LEVEL2 = 19
    FARMER_GRAIN_LEVEL3 = 20
    FARMER_COTTON_LEVEL1 = 21
    FARMER_COTTON_LEVEL2 = 22
    FARMER_COTTON_LEVEL3 = 23
    MINER_MINE_LEVEL1 = 24
    MINER_MINE_LEVEL2 = 25
    MINER_MINE_LEVEL3 = 26
    DRILLER_DERRICK_LEVEL1 = 27
    DRILLER_DERRICK_LEVEL2 = 28
    DRILLER_DERRICK_LEVEL3 = 29
    RANCHER_LIVESTOCK_LEVEL1 = 30
    RANCHER_LIVESTOCK_LEVEL2 = 31
    RANCHER_LIVESTOCK_LEVEL3 = 32
    RANCHER_WOOL_LEVEL1 = 33
    RANCHER_WOOL_LEVEL2 = 34
    RANCHER_WOOL_LEVEL3 = 35


class WorkforceType(Enum):
    """
    Represent workforce type.
    """
    ENGINEER = 0
    PROSPECTOR = 1
    FORESTER = 2
    FARMER = 3
    MINER = 4
    RANCHER = 5
    DRILLER = 6


class WorkforceAction(Enum):
    """
    Represent workforce action.
    """
    DUTY_ACTION = 0
    DISBAND = 1
    MOVE = 2
    STAND = 3
    SLEEP = 4
    DONE = 5
    EDITOR = 6


class ProspectorResourceState(Enum):
    """
    Represent prospector resource state.
    """
    HIDDEN = 1
    REVEALED = 2
    NOT_FOUND = 3
    PROCESSED = 4


# TODO are all these properties in use (how to find out)
@unique
class ScenarioProperty(auto_enum.AutoNumberedEnum):
    """
    Keys for general properties of a scenario.
    """

    TITLE = ()
    DESCRIPTION = ()
    MAP_COLUMNS = ()
    MAP_ROWS = ()
    RIVERS = ()
    RULES = ()
    GAME_YEAR_RANGE = ()
    PLAYER_NATION = ()
    #: True once the server has placed the starting workers of the rules
    STARTING_WORKFORCES_PLACED = ()


@unique
class NationProperty(auto_enum.AutoNumberedEnum):
    """
    Keys for nation properties of a scenario.
    """
    PROVINCES = ()
    COLOR = ()
    NAME = ()
    DESCRIPTION = ()
    CAPITAL_PROVINCE = ()
    ASSETS = ()
    PROSPECTOR_RESOURCE_STATE = ()


@unique
class ProvinceProperty(auto_enum.AutoNumberedEnum):
    """
    Keys for properties of provinces.
    """
    TILES = ()
    NAME = ()
    NATION = ()
    TOWN_LOCATION = ()
