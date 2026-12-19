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
Game specific path locations for artwork, music, ...
Only static values here.
"""

import logging
import os
import shutil
import typing
from enum import unique

from PySide6 import QtCore

from imperialism_remake import version
from imperialism_remake.base import switches
from imperialism_remake.lib import utils

logger: logging.Logger = logging.getLogger(__name__)


def extend(path, *parts):
    """
    Uses os.path.join to join parts of a path. Also checks for existence and raises an error
    if the path is not existing.

    Args:
        path: Value used for path.
        *parts: Value used for parts.

    Returns:
        Result produced by this operation.

    Raises:
        RuntimeError: Raised when the operation cannot complete.
    """
    extended = os.path.join(path, *parts)
    if switches.FILE_EXISTENCE_CHECK and not os.path.exists(extended):
        raise RuntimeError('constructed path {} does not exist'.format(extended))
    return os.path.abspath(os.path.realpath(extended))


# TODO track used resources by the program

#: base folders (do not directly contain data)
SOURCE_FOLDER = os.path.join(os.path.dirname(__file__), os.path.pardir)
DATA_FOLDER = extend(SOURCE_FOLDER, 'data')
ARTWORK_FOLDER = extend(DATA_FOLDER, 'artwork')

#: scenarios (save games)
SCENARIO_FOLDER = extend(DATA_FOLDER, 'scenarios')
CORE_SCENARIO_FOLDER = extend(SCENARIO_FOLDER, 'core')
SCENARIO_RULESET_FOLDER = extend(SCENARIO_FOLDER, 'rules')
SCENARIO_RULESET_STANDARD_FILE = extend(SCENARIO_RULESET_FOLDER, 'standard.rules')
SCENARIO_CLIENT_FOLDER = extend(SCENARIO_FOLDER, 'client')
SCENARIO_CLIENT_STANDARD_FILE = extend(SCENARIO_CLIENT_FOLDER, 'standard.config')
# Saved_Scenario_Folder = extend(SCENARIO_FOLDER, 'saved')

#: music related folders
MUSIC_FOLDER = extend(ARTWORK_FOLDER, 'music')
SOUNDTRACK_FOLDER = extend(MUSIC_FOLDER, 'soundtrack')
SOUNDTRACK_JSON_FILE = extend(SOUNDTRACK_FOLDER, 'soundtrack.json')
SOUNDTRACK_INFO_FILE = SOUNDTRACK_JSON_FILE

#: graphics related folders
GRAPHICS_FOLDER = extend(ARTWORK_FOLDER, 'graphics')
GRAPHICS_UI_FOLDER = extend(GRAPHICS_FOLDER, 'ui')
START_SCREEN_MAP_FILE = extend(GRAPHICS_UI_FOLDER, 'start.overlay.json')
GRAPHICS_MAP_FOLDER = extend(GRAPHICS_FOLDER, 'map')
GRAPHICS_MAP_ICON_FOLDER = extend(GRAPHICS_MAP_FOLDER, 'cursors')
GRAPHICS_TERRAINS_FOLDER = extend(GRAPHICS_MAP_FOLDER, 'terrains')
GRAPHICS_TERRAIN_RESOURCES_FOLDER = extend(GRAPHICS_MAP_FOLDER, 'resources')
GRAPHICS_WORKFORCE_FOLDER = extend(GRAPHICS_MAP_FOLDER, 'workforce')
GRAPHICS_STRUCTURE_FOLDER = extend(GRAPHICS_MAP_FOLDER, 'structures')

#: special locations
DOCUMENTATION_BASE_FOLDER = extend(DATA_FOLDER, 'manual')
DOCUMENTATION_INDEX_FILE = extend(DOCUMENTATION_BASE_FOLDER, 'index.html')
DOCUMENTATION_TUTORIAL_FILE = extend(DOCUMENTATION_BASE_FOLDER, 'tutorial.html')
DOCUMENTATION_PREFERENCES_FILE = extend(DOCUMENTATION_BASE_FOLDER, 'ui', 'preferences.html')
GLOBAL_STYLESHEET_FILE = extend(GRAPHICS_UI_FOLDER, 'style.css')

# other specific constants

#: network communication
NETWORK_PORT = 42932

#: minimal screen resolution
MINIMAL_SCREEN_SIZE = (1024, 768)

TILE_SIZE = 80
WORKFORCE_SIZE = [48, 60]

PANEL_VIEW_WIDTH = 300


# options

@unique
class Option(utils.AutoNumberedEnum):
    """
    Options as automatically numbered enum. The members of it are then the Options.
    """
    default: typing.Any

    LOCALSERVER_OPEN = ()
    # local server accepts outside connections
    LOCALSERVER_NAME = ()
    LOCALCLIENT_NAME = ()
    MAINWINDOW_BOUNDS = ()
    MAINWINDOW_MAXIMIZED = ()  # bool
    MAINWINDOW_FULLSCREEN = ()
    MAINWINDOW_FULLSCREEN_SUPPORTED = ()  # is full screen supported

    # soundtrack
    SOUNDTRACK_MUTE = ()  # bool
    SOUNDTRACK_VOLUME = ()  # int from 0 to 100


OPTIONS = list(Option)
Options = OPTIONS

#: default values for the Options
Option.LOCALSERVER_OPEN.default = False
Option.LOCALSERVER_NAME.default = 'Alice'
Option.LOCALCLIENT_NAME.default = 'Bob'
Option.MAINWINDOW_MAXIMIZED.default = False
# no bounds
Option.MAINWINDOW_BOUNDS.default = None
# we start full screen (can be unset by the program for some linux desktop environments)
Option.MAINWINDOW_FULLSCREEN.default = True
# we assume it is until we detect it isn't
Option.MAINWINDOW_FULLSCREEN_SUPPORTED.default = True
Option.SOUNDTRACK_MUTE.default = False
Option.SOUNDTRACK_VOLUME.default = 50


@unique
class C(utils.AutoNumberedEnum):
    """
    Predefined channels for network communication.
    """

    GENERAL = ()
    CHAT = ()
    SYSTEM = ()
    LOBBY = ()
    GAME = ()


@unique
class M(utils.AutoNumberedEnum):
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


@unique
class TileDirections(utils.AutoNumberedEnum):
    """
    Six directions for six neighbored tiles in clockwise order.
    """
    WEST = ()
    NORTH_WEST = ()
    NORTH_EAST = ()
    EAST = ()
    SOUTH_EAST = ()
    SOUTH_WEST = ()

    def __init__(self) -> None:
        """
        Initialize the instance.
        """
        self.default = None


# TODO are all these properties in use (how to find out)
@unique
class ScenarioProperty(utils.AutoNumberedEnum):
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
class NationProperty(utils.AutoNumberedEnum):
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
class ProvinceProperty(utils.AutoNumberedEnum):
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


class ClientConfiguration:
    """
    Key names for scenario client configuration properties.
    """
    OVERVIEW_WIDTH = 'overview.width'


@unique
class OverviewMapMode(utils.AutoNumberedEnum):
    """
    Overview map modes.
    """
    POLITICAL = ()
    # local server accepts outside connections
    GEOGRAPHICAL = ()


def get_user_directory() -> str:
    """
    Determines the location of the user folder.

    This is Qt's application configuration location (`QStandardPaths.AppConfigLocation`) for
    the application name in `version.APPLICATION_NAME`. No organization name is set, so the
    folder is not nested in an organization folder (for example
    `%LOCALAPPDATA%/Imperialism Remake` on Windows and `~/.config/Imperialism Remake` on Linux).

    Returns:
        Absolute path of the user folder (it is not created).

    Raises:
        RuntimeError: Raised when Qt cannot provide a location.
    """

    # the location depends on the application name, which is also required in processes
    # without a QApplication (for example the server process)
    QtCore.QCoreApplication.setApplicationName(version.APPLICATION_NAME)
    location = QtCore.QStandardPaths.writableLocation(QtCore.QStandardPaths.StandardLocation.AppConfigLocation)
    if not location:
        raise RuntimeError('Qt provides no application configuration location.')
    return os.path.abspath(location)


def get_legacy_user_directories() -> list[str]:
    """
    Determines the locations earlier versions used as user folder, most likely first.

    Returns:
        Absolute paths of the former user folders (they might not exist).
    """

    home = os.path.expanduser('~')
    legacy_folders = []
    if os.name == 'posix':
        config_basedir = os.getenv('XDG_CONFIG_HOME', os.path.join(home, '.config'))
        legacy_folders.append(os.path.join(config_basedir, 'imperialism_remake'))
    else:
        legacy_folders.append(os.path.join(os.getenv('USERPROFILE', home), 'Imperialism Remake User Data'))
        legacy_folders.append(os.path.join(home, 'Imperialism Remake User Data'))
    return [os.path.abspath(folder) for folder in dict.fromkeys(legacy_folders)]


def migrate_legacy_user_directory(user_folder: str) -> str | None:
    """
    Copies a former user folder to the user folder, if the latter does not exist yet.

    The former folder is left untouched. A failed copy is removed again, so that it is retried at
    the next start.

    Args:
        user_folder: Absolute path of the (new) user folder.

    Returns:
        Path of the former folder that was copied, or None if nothing was copied.
    """

    if os.path.exists(user_folder):
        return None
    for legacy_folder in get_legacy_user_directories():
        if legacy_folder != os.path.abspath(user_folder) and os.path.isdir(legacy_folder):
            try:
                shutil.copytree(legacy_folder, user_folder)
            except OSError:
                shutil.rmtree(user_folder, ignore_errors=True)
                logger.exception('could not copy former user folder %s to %s', legacy_folder, user_folder)
                return None
            return legacy_folder
    return None
