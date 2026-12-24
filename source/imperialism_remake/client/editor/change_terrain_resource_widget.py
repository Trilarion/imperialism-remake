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
from functools import partial

from imperialism_remake.client.editor.change_texture_widget import ChangeTextureWidget
from imperialism_remake.domain import editing
from imperialism_remake.domain.enums import TerrainResourceType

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
        settings = [setting for setting in screen.editor_scenario.scenario.rules.terrain_resources_settings
                    if setting.id is not TerrainResourceType.FISH]
        super().__init__(screen.main_map, column, row, settings,
                         screen.editor_scenario.get_terrain_resource_to_pixmap_mapper(),
                         partial(editing.set_resource, screen.editor_scenario.scenario))

    def mousePressEvent(self, event) -> None:
        """
        Handle the mouse press event.

        Args:
            event: Event handled by this method.
        """
        logger.debug("mousePressEvent x:%s, y:%s", event.x(), event.y())

        self.change_texture_tile(event.x(), event.y())
