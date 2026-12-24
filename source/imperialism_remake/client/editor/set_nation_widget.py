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
Assign a nation to a scenario province.
"""

import logging

from PySide6 import QtWidgets

from imperialism_remake.domain import enums
from imperialism_remake.lib.common import sequences
from imperialism_remake.lib.gui import layouts

logger: logging.Logger = logging.getLogger(__name__)


class SetNationWidget(QtWidgets.QWidget):
    """
    Modify nation properties dialog
    """

    def __init__(self, editor_scenario, main_map, row, column, nation, province) -> None:
        """
        Initialize the instance.

        Args:
            editor_scenario: Value used for editor scenario.
            main_map: Value used for main map.
            row: Value used for row.
            column: Value used for column.
            nation: Current nation of the tile or None.
            province: Current province of the tile or None.
        """
        super().__init__()

        logger.debug(f'__init__ at {row}, {column}')

        self.editor_scenario = editor_scenario

        self._main_map = main_map
        self._row = row
        self._column = column

        widget_layout = QtWidgets.QVBoxLayout(self)

        # nation selection combo box
        label = QtWidgets.QLabel('Choose')
        self.nation_combobox = QtWidgets.QComboBox()
        self.nation_combobox.setFixedWidth(200)
        self.nation_combobox.setPlaceholderText('None')
        # only emitted for user input, opening the dialog does not change the tile
        self.nation_combobox.activated.connect(self.nation_chosen)
        widget_layout.addWidget(layouts.wrap_in_groupbox(layouts.wrap_in_boxlayout((label, self.nation_combobox)), 'Nations'))

        # nation info panel
        layout = QtWidgets.QVBoxLayout()

        # color
        self.color_picker = QtWidgets.QPushButton()
        self.color_picker.setFixedSize(24, 24)
        layout.addLayout(layouts.wrap_in_boxlayout((QtWidgets.QLabel('Color'), self.color_picker)))

        # all provinces
        self.provinces_combobox = QtWidgets.QComboBox()
        self.provinces_combobox.setFixedWidth(300)
        self.provinces_combobox.activated.connect(self.province_chosen)
        self.number_provinces_label = QtWidgets.QLabel()
        layout.addLayout(layouts.wrap_in_boxlayout((self.number_provinces_label, self.provinces_combobox)))

        widget_layout.addWidget(layouts.wrap_in_groupbox(layout, 'Info'))

        # vertical stretch
        widget_layout.addStretch()

        # reset content
        self.reset_content()

        # show the current nation and province of the tile, nothing is selected without them
        self._shown_nation_index = -1
        if nation is not None:
            self._show_nation(sequences.index_of_element(self.nations, nation))
            provinces = self.editor_scenario.scenario.provinces_of_nation(nation)
            self.provinces_combobox.setCurrentIndex(sequences.index_of_element(provinces, province))

    def reset_content(self) -> None:
        """
        With data.
        """
        logger.debug('reset_content')

        # get all nation ids
        nations = self.editor_scenario.scenario.nations()
        # get names for all nations
        name_of_nation = [(self.editor_scenario.scenario.nation_property(nation, enums.NationProperty.NAME), nation)
                          for nation in nations]
        if name_of_nation:
            name_of_nation = sorted(name_of_nation)  # by first element, which is the name
            nation_names, self.nations = zip(*name_of_nation)
        else:
            nation_names = []
            self.nations = []

        self.nation_combobox.clear()
        self.nation_combobox.addItems(nation_names)
        self.nation_combobox.setCurrentIndex(-1)

    def _show_nation(self, index: int) -> None:
        """
        Show a nation and its provinces, without changing the tile.

        Args:
            index: Position in the list of nations.
        """
        self._shown_nation_index = index
        self.nation_combobox.setCurrentIndex(index)
        nation = self.nations[index]

        # color
        color_name = self.editor_scenario.scenario.nation_property(nation, enums.NationProperty.COLOR)
        self.color_picker.setStyleSheet('QPushButton { background-color: ' + color_name + '; }')

        provinces = self.editor_scenario.scenario.provinces_of_nation(nation)
        provinces_names = [self.editor_scenario.scenario.province_property(p, enums.ProvinceProperty.NAME)
                           for p in provinces]
        self.number_provinces_label.setText('Provinces ({})'.format(len(provinces)))
        self.provinces_combobox.clear()
        self.provinces_combobox.addItems(provinces_names)

    def nation_chosen(self, index: int) -> None:
        """
        The user chose a nation. The tile is added to its first province; if it has none, the tile stays as it is.
        Choosing the same nation again changes nothing.

        Args:
            index: Position in the list of nations.
        """
        logger.debug('nation_chosen index:%s', index)

        if index == self._shown_nation_index:
            return
        self._show_nation(index)
        if self.provinces_combobox.count():
            self.province_chosen(0)

    def province_chosen(self, index: int) -> None:
        """
        The user chose a province. The tile is added to it.

        Args:
            index: Position in the list of provinces of the shown nation.
        """
        logger.debug('province_chosen index:%s', index)

        provinces = self.editor_scenario.scenario.provinces_of_nation(self.nations[self._shown_nation_index])
        self._main_map.change_nation_tile(self._row, self._column, provinces[index])
