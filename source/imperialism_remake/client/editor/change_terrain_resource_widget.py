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
Edit terrain resources in the scenario editor.
"""

import logging

from imperialism_remake.client.editor.change_texture_widget import ChangeTextureWidget
from imperialism_remake.server.models.terrain_resource_type import TerrainResourceType
from imperialism_remake.server.models.terrain_type import TerrainType

logger: logging.Logger = logging.getLogger(__name__)


class ChangeTerrainResourceWidget(ChangeTextureWidget):
    """
    Represent change terrain resource widget.
    """
    def __init__(self, screen, column, row) -> None:
        """
        Initialize the instance.

        Args:
            screen: Value used for screen.
            column: Value used for column.
            row: Value used for row.
        """
        # fish is only found at sea and set with the context menu there
        settings = [setting for setting in screen.scenario.server_scenario.rules.terrain_resources_settings
                    if setting.id is not TerrainResourceType.FISH]
        super().__init__(screen.main_map, column, row, settings,
                         screen.scenario.get_terrain_resource_to_pixmap_mapper(),
                         self._custom_set_terrain_resource_at)
        self._screen = screen

    def mousePressEvent(self, event) -> None:
        """
        Handle the mouse press event.

        Args:
            event: Event handled by this method.
        """
        logger.debug("mousePressEvent x:%s, y:%s", event.x(), event.y())

        self.change_texture_tile(event.x(), event.y())

    def _custom_set_terrain_resource_at(self, column, row, resource) -> None:
        """
        Perform the custom set terrain resource at operation.

        Args:
            column: Value used for column.
            row: Value used for row.
            resource: Value used for resource.

        Raises:
            Exception: Raised when the operation cannot complete.
        """
        self._screen.scenario.server_scenario.set_terrain_resource_at(column, row, resource)

        if resource == TerrainResourceType.ORE.value:
            self._screen.scenario.server_scenario.set_terrain_at(column, row, TerrainType.HILLS.value)
        elif resource == TerrainResourceType.COAL.value:
            self._screen.scenario.server_scenario.set_terrain_at(column, row, TerrainType.HILLS.value)
        elif resource == TerrainResourceType.COTTON.value:
            self._screen.scenario.server_scenario.set_terrain_at(column, row, TerrainType.PLAIN.value)
        elif resource == TerrainResourceType.FOREST.value:
            self._screen.scenario.server_scenario.set_terrain_at(column, row, TerrainType.PLAIN.value)
        elif resource == TerrainResourceType.ORCHARD.value:
            self._screen.scenario.server_scenario.set_terrain_at(column, row, TerrainType.PLAIN.value)
        elif resource == TerrainResourceType.GRAIN.value:
            self._screen.scenario.server_scenario.set_terrain_at(column, row, TerrainType.PLAIN.value)
        elif resource == TerrainResourceType.SCRUBFOREST.value:
            self._screen.scenario.server_scenario.set_terrain_at(column, row, TerrainType.PLAIN.value)
        elif resource == TerrainResourceType.SHEEP.value:
            self._screen.scenario.server_scenario.set_terrain_at(column, row, TerrainType.HILLS.value)
        elif resource == TerrainResourceType.OIL.value:
            self._screen.scenario.server_scenario.set_terrain_at(column, row, TerrainType.SWAMP.value)
        elif resource == TerrainResourceType.HORSE.value:
            self._screen.scenario.server_scenario.set_terrain_at(column, row, TerrainType.PLAIN.value)
        elif resource == TerrainResourceType.BUFFALO.value:
            self._screen.scenario.server_scenario.set_terrain_at(column, row, TerrainType.PLAIN.value)
        else:
            raise Exception('Unknown resource:%s', resource)
