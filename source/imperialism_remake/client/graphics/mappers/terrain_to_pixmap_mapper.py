# Imperialism remake
# Copyright (C) The remake team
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

Map terrain values to their graphics.

Copyright (c) 2026 The Imperialism Remake team
"""

import logging

from PySide6 import QtGui

from imperialism_remake.base import constants

logger: logging.Logger = logging.getLogger(__name__)


class TerrainToPixmapMapper:
    """
    Represent terrain to pixmap mapper.
    """
    def __init__(self, settings, folder, property_filename) -> None:
        """
        Initialize the instance.

        Args:
            settings: Value used for settings.
            folder: Value used for folder.
            property_filename: Value used for property filename.
        """
        super().__init__()

        self.pixmaps = {}
        for texture_type in settings:
            pixmap = QtGui.QPixmap(constants.extend(folder, settings[texture_type][property_filename]))
            self.pixmaps[texture_type] = pixmap.scaled(constants.TILE_SIZE, constants.TILE_SIZE)

    def _get_pixmap_of_type(self, texture_type: int):
        """
        Return pixmap of type.

        Args:
            texture_type: Value used for texture type.

        Returns:
            Result produced by this operation.
        """
        return self.pixmaps[texture_type]
