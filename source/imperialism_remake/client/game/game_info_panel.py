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
The information panel of the game.
"""

import logging

from PySide6 import QtWidgets

from imperialism_remake.client.game.unit_buttons_widget import UnitButtonsWidget
from imperialism_remake.client.map.generic_scenario import GenericScenario
from imperialism_remake.client.map.info_panel import InfoPanel

logger: logging.Logger = logging.getLogger(__name__)


class GameInfoPanel(InfoPanel):
    """
    Shows also the selected unit with its buttons and the assets of the nation of the player.
    """

    def __init__(self, scenario: GenericScenario) -> None:
        """
        Layout.

        Args:
            scenario: The scenario.
        """
        super().__init__(scenario)

        self._unit_buttons_widget = UnitButtonsWidget(self.scenario)
        self._layout.insertWidget(0, self._unit_buttons_widget)
        self._unit_buttons_widget.hide()

        # above the stretch at the end of the panel for all screens
        self.selected_object_label = QtWidgets.QLabel()
        self._layout.insertWidget(self._layout.count() - 1, self.selected_object_label)

        self.nation_asset_label = QtWidgets.QLabel()
        self._layout.addWidget(self.nation_asset_label)

    def get_unit_buttons_widget(self) -> UnitButtonsWidget:
        """
        Return the buttons for the selected unit.

        Returns:
            The widget with the buttons.
        """
        return self._unit_buttons_widget

    def update_selected_object_info(self, name) -> None:
        """
        Update selected object info.

        Args:
            name: Value used for name.
        """
        if name is None:
            self.selected_object_label.setText('')
        else:
            self.selected_object_label.setText('<br>Selected: {}'.format(name))

    def refresh_nation_asset_info(self) -> None:
        """
        Perform the refresh nation asset info operation.
        """
        server_scenario = self.scenario.server_scenario
        rules = server_scenario.rules
        asset = server_scenario.get_nation_asset(server_scenario.get_player_nation())

        asset_text = self._print_data(asset.get_raw_resources(), rules.raw_resource)
        asset_text += self._print_data(asset.get_materials(), rules.material)
        asset_text += self._print_data(asset.get_goods(), rules.good)
        self.nation_asset_label.setText(asset_text)

    @staticmethod
    def _print_data(amounts, get_setting) -> str:
        """
        Format amounts with the names of their kinds, three per line.

        Args:
            amounts: Amounts by kind (a raw resource, material or good).
            get_setting: Function returning the rules of a kind.

        Returns:
            The text.
        """
        asset_text = '<br>==='
        for i, (kind, amount) in enumerate(amounts.items()):
            if i % 3 == 0:
                asset_text += '<br>'
            asset_text += '{}: {} '.format(get_setting(kind).name, amount)
        return asset_text

    def show_unit_buttons(self, workforce) -> None:
        """
        Show unit buttons.

        Args:
            workforce: Value used for workforce.
        """
        logger.debug('show_unit_buttons, workforce type: %s', workforce.get_type())
        self._unit_buttons_widget.show()

    def hide_unit_buttons(self, workforce) -> None:
        """
        Hide unit buttons.

        Args:
            workforce: Value used for workforce.
        """
        logger.debug('hide_unit_buttons, workforce type: %s', workforce.get_type())
        self._unit_buttons_widget.hide()
