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
Edit nation properties in the scenario editor.
"""

import logging

from PySide6 import QtWidgets, QtGui

from imperialism_remake.base import constants
from imperialism_remake.client.editor import name_input
from imperialism_remake.client.shell import icons
from imperialism_remake.lib.common import sequences
from imperialism_remake.lib.gui import layouts, widgets

logger: logging.Logger = logging.getLogger(__name__)


class NationPropertiesWidget(QtWidgets.QWidget):
    """
    Modify nation properties dialog
    """

    def __init__(self, scenario, main_map, initial_nation=None) -> None:
        """
        Initialize the instance.

        Args:
            scenario: Value used for scenario.
            main_map: Value used for main map.
            initial_nation: Value used for initial nation.
        """
        super().__init__()

        logger.debug('__init__ initial_nation:%s', initial_nation)

        self.scenario = scenario

        self._main_map = main_map

        widget_layout = QtWidgets.QVBoxLayout(self)

        # toolbar
        toolbar = QtWidgets.QToolBar()
        a = widgets.create_action(icons.load_ui_icon('icon.add.svg'), 'Add nation', toolbar, self.add_nation)
        toolbar.addAction(a)
        self.remove_action = widgets.create_action(icons.load_ui_icon('icon.delete.svg'), 'Remove nation', toolbar,
                                                   self.remove_nation)
        toolbar.addAction(self.remove_action)
        widget_layout.addLayout(layouts.wrap_in_boxlayout(toolbar))

        # nation selection combo box
        label = QtWidgets.QLabel('Choose')
        self.nation_combobox = QtWidgets.QComboBox()
        self.nation_combobox.setFixedWidth(200)
        self.nation_combobox.currentIndexChanged.connect(self.nation_selected)
        widget_layout.addWidget(layouts.wrap_in_groupbox(layouts.wrap_in_boxlayout((label, self.nation_combobox)), 'Nations'))

        # nation info panel
        layout = QtWidgets.QVBoxLayout()

        # description
        self.description_edit = QtWidgets.QLineEdit()
        self.description_edit.setFixedWidth(300)
        # only emitted for user input, not if a nation is selected
        self.description_edit.textEdited.connect(self.description_edited)
        layout.addLayout(layouts.wrap_in_boxlayout((QtWidgets.QLabel('Description'), self.description_edit)))

        # color
        self.color_picker = QtWidgets.QPushButton()
        self.color_picker.setFixedSize(24, 24)
        self.color_picker.clicked.connect(self.show_color_picker)
        layout.addLayout(layouts.wrap_in_boxlayout((QtWidgets.QLabel('Color'), self.color_picker)))

        # capital province
        self.capital_combobox = QtWidgets.QComboBox()
        self.capital_combobox.setFixedWidth(300)
        self.capital_combobox.setPlaceholderText('None')
        # only emitted for user input, not if a nation is selected
        self.capital_combobox.activated.connect(self.capital_chosen)
        layout.addLayout(layouts.wrap_in_boxlayout((QtWidgets.QLabel('Capital'), self.capital_combobox)))

        # all provinces
        self.provinces_combobox = QtWidgets.QComboBox()
        self.provinces_combobox.setFixedWidth(300)
        self.number_provinces_label = QtWidgets.QLabel()
        layout.addLayout(layouts.wrap_in_boxlayout((self.number_provinces_label, self.provinces_combobox)))

        widget_layout.addWidget(layouts.wrap_in_groupbox(layout, 'Info'))

        # vertical stretch
        widget_layout.addStretch()

        # reset content, without nations no nation is selected
        self._clear_info()
        self.reset_content()

        # select initial nation if given
        if initial_nation is not None:
            index = sequences.index_of_element(self.nations, initial_nation)
            self.nation_combobox.setCurrentIndex(index)

    def show_color_picker(self) -> None:
        """
        Selects a color
        """
        logger.debug('show_color_picker')

        new_color = QtWidgets.QColorDialog.getColor(self.color, parent=self)
        # isValid() returns True if dialog wasn't cancelled
        if new_color.isValid():
            index = self.nation_combobox.currentIndex()
            nation = self.nations[index]
            self.scenario.server_scenario.set_nation_property(nation, constants.NationProperty.COLOR, new_color.name())

            self.nation_selected(index)

    def reset_content(self) -> None:
        """
        With data.
        """
        logger.debug('reset_content')

        # get all nation ids
        nations = self.scenario.server_scenario.nations()
        # get names for all nations
        name_of_nation = [(self.scenario.server_scenario.nation_property(nation, constants.NationProperty.NAME), nation)
                          for nation in nations]
        if name_of_nation:
            name_of_nation = sorted(name_of_nation)  # by first element, which is the name
            nation_names, self.nations = zip(*name_of_nation)
        else:
            nation_names = []
            self.nations = []

        self.nation_combobox.clear()
        self.nation_combobox.addItems(nation_names)

    def nation_selected(self, index) -> None:
        """
        A nation is selected

        Args:
            index: Position in the list of nations, -1 if no nation is selected.
        """
        logger.debug('nation_selected index:%s', index)

        if index < 0:
            self._clear_info()
            return

        nation = self.nations[index]
        self.description_edit.setText(self.scenario.server_scenario.nation_property(nation,
                                      constants.NationProperty.DESCRIPTION))

        # color
        color_name = self.scenario.server_scenario.nation_property(nation, constants.NationProperty.COLOR)
        self.color = QtGui.QColor(color_name)
        self.color_picker.setStyleSheet('QPushButton { background-color: ' + color_name + '; }')

        provinces = self.scenario.server_scenario.nation_property(nation, constants.NationProperty.PROVINCES)
        provinces_names = [self.scenario.server_scenario.province_property(p, constants.ProvinceProperty.NAME)
                           for p in provinces]
        self.number_provinces_label.setText('Provinces ({})'.format(len(provinces)))
        self.provinces_combobox.clear()
        self.provinces_combobox.addItems(provinces_names)

        # only provinces of the nation can be its capital
        self.capital_combobox.clear()
        for province, name in zip(provinces, provinces_names):
            if self.scenario.server_scenario.town_location(province) is None:
                name += ' (no town)'
            self.capital_combobox.addItem(name, province)
        capital = self.scenario.server_scenario.nation_property(nation, constants.NationProperty.CAPITAL_PROVINCE)
        self.capital_combobox.setCurrentIndex(-1 if capital is None else self.capital_combobox.findData(capital))

        self._set_editable(True)

    def description_edited(self, text: str) -> None:
        """
        The user changed the description, store it.

        Args:
            text: The new description.
        """
        nation = self.nations[self.nation_combobox.currentIndex()]
        self.scenario.server_scenario.set_nation_property(nation, constants.NationProperty.DESCRIPTION, text)

    def capital_chosen(self, index: int) -> None:
        """
        The user chose a capital, store it.

        Args:
            index: Position in the list of provinces.
        """
        nation = self.nations[self.nation_combobox.currentIndex()]
        self.scenario.server_scenario.set_nation_property(nation, constants.NationProperty.CAPITAL_PROVINCE,
                                                          self.capital_combobox.itemData(index))

    def _clear_info(self) -> None:
        """
        Show no nation properties and allow no changes, because no nation is selected.
        """
        self._set_editable(False)
        self.description_edit.clear()
        self.capital_combobox.clear()
        self.color_picker.setStyleSheet('')
        self.number_provinces_label.clear()
        self.provinces_combobox.clear()

    def _set_editable(self, editable: bool) -> None:
        """
        Allow or prevent changing and removing the selected nation.

        Args:
            editable: Whether a nation is selected.
        """
        for item in (self.remove_action, self.description_edit, self.color_picker, self.capital_combobox):
            item.setEnabled(editable)

    def add_nation(self) -> None:
        """
        Adds a nation with a name chosen by the user and selects it.
        """
        logger.debug('add_nation')

        server_scenario = self.scenario.server_scenario
        existing_names = [server_scenario.nation_property(nation, constants.NationProperty.NAME)
                          for nation in server_scenario.nations()]
        name = name_input.ask_for_new_name(self, 'Add Nation', existing_names)
        if name is not None:
            nation = server_scenario.add_nation()
            server_scenario.set_nation_property(nation, constants.NationProperty.NAME, name)

            # reset content
            self.reset_content()
            self.nation_combobox.setCurrentIndex(sequences.index_of_element(self.nations, nation))

    def remove_nation(self) -> None:
        """
        Removes a nation.
        """
        logger.debug('remove_nation')

        index = self.nation_combobox.currentIndex()
        name = self.nation_combobox.currentText()
        answer = QtWidgets.QMessageBox.question(self, 'Warning', 'Remove {}'.format(name),
                                                QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No,
                                                QtWidgets.QMessageBox.StandardButton.Yes)
        if answer == QtWidgets.QMessageBox.StandardButton.Yes:
            nation = self.nations[index]

            # there is no going back on this one
            self.scenario.server_scenario.remove_nation(nation)

            # reset content
            self.reset_content()
