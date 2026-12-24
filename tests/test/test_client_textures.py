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
Tests that everything on the map has a picture.
"""

import pytest
from PySide6 import QtGui

from imperialism_remake.client.map.pixmaps import textures
from imperialism_remake.config import paths
from imperialism_remake.domain.rules import ScenarioRules


@pytest.mark.parametrize('settings, file_names, folder', [
    ('terrain_settings', textures.TERRAINS, paths.GRAPHICS_TERRAINS_FOLDER),
    ('terrain_resources_settings', textures.TERRAIN_RESOURCES, paths.GRAPHICS_TERRAIN_RESOURCES_FOLDER),
    ('structure_settings', textures.STRUCTURES, paths.GRAPHICS_STRUCTURE_FOLDER),
    ('workforce_settings', textures.WORKERS_STANDING, paths.GRAPHICS_WORKFORCE_FOLDER),
    ('workforce_settings', textures.WORKERS_ON_DUTY, paths.GRAPHICS_WORKFORCE_FOLDER),
    ('workforce_settings', textures.WORK_CURSORS, paths.GRAPHICS_MAP_ICON_FOLDER)])
def test_everything_in_the_rules_has_a_picture(qapp, settings, file_names, folder) -> None:
    """
    Every type in the standard rules has a file name, and the file is a picture.
    """
    rules = ScenarioRules.from_file(paths.SCENARIO_RULESET_STANDARD_FILE)

    assert {setting.id for setting in getattr(rules, settings)} == set(file_names)
    for file_name in file_names.values():
        assert not QtGui.QPixmap(paths.extend(folder, file_name)).isNull(), file_name


@pytest.mark.parametrize('file_name', [textures.MOVE_CURSOR, textures.NOT_ALLOWED_CURSOR])
def test_common_cursors_exist(qapp, file_name) -> None:
    """
    The cursors shared by all workers are pictures.
    """
    assert not QtGui.QPixmap(paths.extend(paths.GRAPHICS_MAP_ICON_FOLDER, file_name)).isNull()
