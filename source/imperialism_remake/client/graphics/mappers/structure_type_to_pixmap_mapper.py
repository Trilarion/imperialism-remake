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
Map structure types to their graphics.
"""

import logging

from PySide6 import QtCore, QtGui

from imperialism_remake.client.graphics.mappers.terrain_to_pixmap_mapper import TerrainToPixmapMapper
from imperialism_remake.client.shell import display
from imperialism_remake.config import paths

logger: logging.Logger = logging.getLogger(__name__)


class StructureTypeToPixmapMapper(TerrainToPixmapMapper):
    """
    Represent structure type to pixmap mapper.
    """
    def __init__(self, server_scenario) -> None:
        """
        Initialize the instance.

        Args:
            server_scenario: Value used for server scenario.
        """
        super().__init__(server_scenario.rules.structure_settings, paths.GRAPHICS_STRUCTURE_FOLDER)

    def _scaled(self, pixmap: QtGui.QPixmap) -> QtGui.QPixmap:
        """
        Scale a structure graphic to fit into a tile, without distorting it.

        Args:
            pixmap: The graphic as loaded.

        Returns:
            The graphic, as large as fits into a tile.
        """
        return pixmap.scaled(display.TILE_SIZE, display.TILE_SIZE, QtCore.Qt.AspectRatioMode.KeepAspectRatio,
                             QtCore.Qt.TransformationMode.SmoothTransformation)

    def get_pixmap_of_type(self, structure_type: int):
        """
        Return pixmap of type.

        Args:
            structure_type: Value used for structure type.

        Returns:
            Result produced by this operation.
        """
        if structure_type < 1 or structure_type > len(self.pixmaps):
            logger.warning('Tile type undefined: %s', structure_type)
            return None

        return self._get_pixmap_of_type(structure_type)
