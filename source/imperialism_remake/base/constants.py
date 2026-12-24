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
Identifiers shared by client and server: network port, channels and message types, and the keys of a scenario.
"""

from enum import unique

from imperialism_remake.lib.common import auto_enum

#: network communication
NETWORK_PORT = 42932


@unique
class C(auto_enum.AutoNumberedEnum):
    """
    Predefined channels for network communication.
    """

    GENERAL = ()
    CHAT = ()
    SYSTEM = ()
    LOBBY = ()
    GAME = ()


@unique
class M(auto_enum.AutoNumberedEnum):
    """
    Predefined network message types.
    """

    SYSTEM_SHUTDOWN = ()
    SYSTEM_MONITOR_UPDATE = ()

    CHAT_SUBSCRIBE = ()
    CHAT_UNSUBSCRIBE = ()
    CHAT_LOG = ()
    CHAT_MESSAGE = ()

    GENERAL_NAME = ()

    LOBBY_SCENARIO_CORE_LIST = ()
    LOBBY_SCENARIO_PREVIEW = ()
    LOBBY_SCENARIO_PREVIEW_REFUSED = ()
    LOBBY_CONNECTED_CLIENTS = ()

    GAME_TURN_PROCESS_REQUEST = ()
    GAME_TURN_PROCESS_RESPONSE = ()
    GAME_SAVE_REQUEST = ()
    GAME_SAVE_RESPONSE = ()
    GAME_SAVE_REFUSED = ()
    GAME_LOAD_REQUEST = ()
    GAME_LOAD_RESPONSE = ()
    GAME_LOAD_REFUSED = ()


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


#: name of properties file in a zipped scenario file
SCENARIO_FILE_PROPERTIES = 'scenario-properties'
#: name of maps file in a zipped scenario file
SCENARIO_FILE_MAPS = 'maps'
#: name of provinces file in a zipped scenario file
SCENARIO_FILE_PROVINCES = 'provinces'
#: name of nations file in a zipped scenario file
SCENARIO_FILE_NATIONS = 'nations'
