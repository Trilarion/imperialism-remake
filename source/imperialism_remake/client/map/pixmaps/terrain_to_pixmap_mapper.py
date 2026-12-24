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
Map terrain values to their graphics.
"""

import logging

from PySide6 import QtGui

from imperialism_remake.client.shell import display
from imperialism_remake.config import paths

logger: logging.Logger = logging.getLogger(__name__)


class TerrainToPixmapMapper:
    """
    Represent terrain to pixmap mapper.
    """
    def __init__(self, settings, folder) -> None:
        """
        Initialize the instance.

        Args:
            settings: Rules records with an id and a texture file name.
            folder: Folder of the textures.
        """
        super().__init__()

        self.pixmaps = {}
        for setting in settings:
            pixmap = QtGui.QPixmap(paths.extend(folder, setting.texture_filename))
            self.pixmaps[setting.id.value] = self._scaled(pixmap)

    def _scaled(self, pixmap: QtGui.QPixmap) -> QtGui.QPixmap:
        """
        Scale a texture to the size of a tile.

        Args:
            pixmap: The texture as loaded.

        Returns:
            The texture with the size of a tile.
        """
        return pixmap.scaled(display.TILE_SIZE, display.TILE_SIZE)

    def _get_pixmap_of_type(self, texture_type: int):
        """
        Return pixmap of type.

        Args:
            texture_type: Value used for texture type.

        Returns:
            Result produced by this operation.
        """
        return self.pixmaps[texture_type]
