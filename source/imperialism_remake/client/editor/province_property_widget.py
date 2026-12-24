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
Edit province properties in the scenario editor.
"""

import logging

from PySide6 import QtWidgets

from imperialism_remake.base import constants
from imperialism_remake.client.editor import name_input
from imperialism_remake.client.shell import icons
from imperialism_remake.lib.common import sequences
from imperialism_remake.lib.gui import layouts, widgets

logger: logging.Logger = logging.getLogger(__name__)


class ProvincePropertiesWidget(QtWidgets.QWidget):
    """
    Modify provinces properties dialog.
    """

    def __init__(self, scenario, initial_province=None) -> None:
        """
        Initialize the instance.

        Args:
            scenario: Value used for scenario.
            initial_province: Value used for initial province.
        """
        super().__init__()

        self.scenario = scenario

        widget_layout = QtWidgets.QVBoxLayout(self)

        # toolbar
        toolbar = QtWidgets.QToolBar()
        a = widgets.create_action(icons.load_ui_icon('icon.add.svg'), 'Add province', toolbar, self.add_province)
        toolbar.addAction(a)
        self.remove_action = widgets.create_action(icons.load_ui_icon('icon.delete.svg'), 'Remove province', toolbar,
                                                   self.remove_province)
        toolbar.addAction(self.remove_action)
        widget_layout.addLayout(layouts.wrap_in_boxlayout(toolbar))

        # provinces selection combo box
        label = QtWidgets.QLabel('Choose')
        self.provinces_combobox = QtWidgets.QComboBox()
        self.provinces_combobox.setFixedWidth(200)
        self.provinces_combobox.currentIndexChanged.connect(self.province_combobox_index_changed)
        widget_layout.addWidget(layouts.wrap_in_groupbox(layouts.wrap_in_boxlayout((label, self.provinces_combobox)),
                                                         constants.SCENARIO_FILE_PROVINCES))

        # province info panel
        layout = QtWidgets.QVBoxLayout()

        # nation
        self.nation_combobox = QtWidgets.QComboBox()
        self.nation_combobox.setFixedWidth(200)
        self.nation_combobox.setPlaceholderText('None')
        server_scenario = self.scenario.server_scenario
        nations = [(server_scenario.nation_property(nation, constants.NationProperty.NAME), nation)
                   for nation in server_scenario.nations()]
        for name, nation in sorted(nations):  # by first element, which is the name
            self.nation_combobox.addItem(name, nation)
        # only emitted for user input, not if a province is selected
        self.nation_combobox.activated.connect(self.nation_chosen)
        layout.addLayout(layouts.wrap_in_boxlayout((QtWidgets.QLabel('Nation'), self.nation_combobox)))

        widget_layout.addWidget(layouts.wrap_in_groupbox(layout, 'Info'))

        # vertical stretch
        widget_layout.addStretch()

        # reset content, without provinces no province is selected
        self.province_combobox_index_changed(-1)
        self.reset_content()

        # if province is given, select it
        if initial_province is not None:
            index = sequences.index_of_element(self.provinces, initial_province)
            self.provinces_combobox.setCurrentIndex(index)

    def reset_content(self) -> None:
        """
        Resets the content.
        """
        logger.debug('reset_content')

        # get all province ids
        provinces = self.scenario.server_scenario.provinces()
        # get names for all provinces
        name_of_province = [
            (self.scenario.server_scenario.province_property(province, constants.ProvinceProperty.NAME), province)
            for province in provinces]
        if name_of_province:
            name_of_province = sorted(name_of_province)  # by first element, which is the name
            province_names, self.provinces = zip(*name_of_province)
        else:
            province_names = []
            self.provinces = []
        self.provinces_combobox.clear()
        self.provinces_combobox.addItems(province_names)

    def province_combobox_index_changed(self, index) -> None:
        """
        A province is selected, show its nation.

        Args:
            index: Position in the list of provinces, -1 if no province is selected.
        """
        logger.debug('province_combobox_index_changed index:%s', index)

        self.remove_action.setEnabled(index >= 0)
        self.nation_combobox.setEnabled(index >= 0)
        nation = None
        if index >= 0:
            nation = self.scenario.server_scenario.nation_of_province(self.provinces[index])
        self.nation_combobox.setCurrentIndex(-1 if nation is None else self.nation_combobox.findData(nation))

    def nation_chosen(self, index: int) -> None:
        """
        The user chose a nation, the selected province belongs to it now.

        Args:
            index: Position in the list of nations.
        """
        province = self.provinces[self.provinces_combobox.currentIndex()]
        self.scenario.server_scenario.transfer_province_to_nation(province, self.nation_combobox.itemData(index))

    def add_province(self) -> None:
        """
        Adds a province with a name chosen by the user and selects it.
        """
        logger.debug('add_province')

        server_scenario = self.scenario.server_scenario
        existing_names = [server_scenario.province_property(province, constants.ProvinceProperty.NAME)
                          for province in server_scenario.provinces()]
        name = name_input.ask_for_new_name(self, 'Add Province', existing_names)
        if name is not None:
            province = server_scenario.add_province()
            server_scenario.set_province_property(province, constants.ProvinceProperty.NAME, name)

            # reset content
            self.reset_content()
            self.provinces_combobox.setCurrentIndex(sequences.index_of_element(self.provinces, province))

    def remove_province(self) -> None:
        """
        Removes a province.
        """
        logger.debug('remove_province')

        index = self.provinces_combobox.currentIndex()
        name = self.provinces_combobox.currentText()
        answer = QtWidgets.QMessageBox.question(self, 'Warning', 'Remove {}'.format(name),
                                                QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No,
                                                QtWidgets.QMessageBox.StandardButton.Yes)
        if answer == QtWidgets.QMessageBox.StandardButton.Yes:
            province = self.provinces[index]
            self.scenario.server_scenario.remove_province(province)  # there is no going back on this one

            # reset content
            self.reset_content()
