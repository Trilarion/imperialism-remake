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
Locations of the files that come with the application: scenarios, rules, artwork and the manual.
"""

import os

#: whether extend() checks that the files exist (not needed if we are creating these files)
FILE_EXISTENCE_CHECK = False


def extend(path, *parts):
    """
    Join parts of a path.

    Args:
        path: First part of the path.
        *parts: More parts of the path.

    Returns:
        The absolute path.

    Raises:
        RuntimeError: Raised if FILE_EXISTENCE_CHECK is set and the path does not exist.
    """
    extended = os.path.join(path, *parts)
    if FILE_EXISTENCE_CHECK and not os.path.exists(extended):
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

#: music related folders
MUSIC_FOLDER = extend(ARTWORK_FOLDER, 'music')
SOUNDTRACK_FOLDER = extend(MUSIC_FOLDER, 'soundtrack')
SOUNDTRACK_JSON_FILE = extend(SOUNDTRACK_FOLDER, 'soundtrack.json')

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
