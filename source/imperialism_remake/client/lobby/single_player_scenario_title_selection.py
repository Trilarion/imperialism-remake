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
Game lobby. Place for starting/loading games.
"""

import logging

from PySide6 import QtCore, QtWidgets

from imperialism_remake.server import messages

logger: logging.Logger = logging.getLogger(__name__)


class SinglePlayerScenarioTitleSelection(QtWidgets.QGroupBox):
    """
    Displays a widget with all available scenario titles for starting new single player scenarios.
    """

    #: signal, emitted if a title is selected.
    title_selected = QtCore.Signal(str)

    # TODO if the height is higher than the window we may have to enable scroll bars, not now with one scenario though

    def __init__(self, scenario_list: messages.ScenarioList) -> None:
        """
        Show the titles in the order of the list.

        Args:
            scenario_list: The available scenarios as received from the server.
        """
        super().__init__()
        self.setTitle('Select Scenario')
        self.layout = QtWidgets.QVBoxLayout(self)

        scenario_titles = [entry.title for entry in scenario_list.scenarios]
        # the ids of the scenarios, in the same order as the titles
        self.scenario_files = [entry.scenario for entry in scenario_list.scenarios]

        # create list widget
        self.list = QtWidgets.QListWidget()
        self.list.itemSelectionChanged.connect(self.selection_changed)
        self.list.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection)
        self.list.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.addItems(scenario_titles)
        # set height size fixed to content
        self.list.setFixedHeight(self.list.sizeHintForRow(0) * self.list.count() + 2 * self.list.frameWidth())

        self.layout.addWidget(self.list)

    def selection_changed(self) -> None:
        """
        A scenario title has been selected in the list.
        """
        # get selected file
        row = self.list.currentRow()  # only useful if QListWidget does not sort by itself
        scenario_file = self.scenario_files[row]
        # emit title selected signal
        self.title_selected.emit(scenario_file)
