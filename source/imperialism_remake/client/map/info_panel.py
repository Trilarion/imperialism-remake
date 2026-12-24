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
Display contextual game information in reusable panels.
"""

import logging

from PySide6 import QtWidgets, QtCore

from imperialism_remake.client.map.generic_scenario import GenericScenario
from imperialism_remake.domain import enums
from imperialism_remake.domain.enums import ProspectorResourceState, TerrainResourceType, TerrainType

logger: logging.Logger = logging.getLogger(__name__)


class InfoPanel(QtWidgets.QWidget):
    """
    Shows information about the tile and the worker under the mouse.
    """

    def __init__(self, generic_scenario: GenericScenario) -> None:
        """
        Layout.

        Args:
            generic_scenario: Value used for generic scenario.
        """
        super().__init__()

        logger.debug('__init__')

        self.generic_scenario = generic_scenario

        self.setObjectName('info-box-widget')
        self._layout = QtWidgets.QVBoxLayout(self)

        self.tile_label = QtWidgets.QLabel()
        self.tile_label.setTextFormat(QtCore.Qt.TextFormat.RichText)
        self._layout.addWidget(self.tile_label)

        self.resource_label = QtWidgets.QLabel()
        self.resource_label.setTextFormat(QtCore.Qt.TextFormat.RichText)
        self._layout.addWidget(self.resource_label)

        self.province_label = QtWidgets.QLabel()
        self._layout.addWidget(self.province_label)

        self.nation_label = QtWidgets.QLabel()
        self._layout.addWidget(self.nation_label)

        self.workforce_label = QtWidgets.QLabel()
        self._layout.addWidget(self.workforce_label)

        self._layout.addStretch()

    def update_tile_info(self, column, row) -> None:
        """
        Displays data of a new tile (hovered or clicked in the main map).

        Args:
            column: The tile column.
            row: The tile row.
        """
        text = 'Position ({}, {})'.format(column, row)

        terrain = self.generic_scenario.scenario.terrain_at(column, row)
        terrain_name = self.generic_scenario.scenario.rules.terrain(TerrainType(terrain)).name
        text += '<br>Terrain: {}'.format(terrain_name)

        if terrain != TerrainType.SEA.value:
            nation = self.generic_scenario.scenario.nation_at(row, column)
            if nation is not None:
                name = self.generic_scenario.scenario.nation_property(nation, enums.NationProperty.NAME)
                text += '<br>Nation: {}'.format(name)

            province = self.generic_scenario.scenario.province_at(column, row)
            if province is not None:
                name = self.generic_scenario.scenario.province_property(province, enums.ProvinceProperty.NAME)
                text += '<br>Province: {}'.format(name)

        self._update_resource_info(column, row)

        self.tile_label.setText(text)

    def _update_resource_info(self, column, row) -> None:
        """
        Update resource info.

        Args:
            column: Value used for column.
            row: Value used for row.
        """
        resource = self.generic_scenario.scenario.terrain_resource_at(column, row)
        if resource > 0:
            resource_name = self.generic_scenario.scenario.rules.terrain_resource(
                TerrainResourceType(resource)).name
            resource_text = 'Resource: {}'.format(resource_name)
            self.resource_label.setText(resource_text)
        else:
            resource_text = ''
            player_nation = self.generic_scenario.scenario.get_player_nation()
            # 0 is a valid nation id
            if player_nation is not None:
                for prospector_resource_id, prospector_resource_state in self.generic_scenario.scenario.get_nation_prospector_resource_state(
                        player_nation, row, column).items():
                    if prospector_resource_state == ProspectorResourceState.REVEALED or prospector_resource_state == ProspectorResourceState.PROCESSED:
                        resource_name = self.generic_scenario.scenario.rules.terrain_resource(
                            TerrainResourceType(prospector_resource_id)).name
                        if resource_text == '':
                            resource_text = 'Resource: {}'.format(resource_name)
                        else:
                            resource_text += ', {}'.format(resource_name)

            self.resource_label.setText(resource_text)

    def update_workforce_info(self, name) -> None:
        """
        Update workforce info.

        Args:
            name: Value used for name.
        """
        if name is None:
            self.workforce_label.setText('')
        else:
            self.workforce_label.setText('<br>Worker: {}'.format(name))
