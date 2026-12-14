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
from functools import partial

from PySide6 import QtCore, QtGui, QtWidgets

from imperialism_remake.base import tools
from imperialism_remake.client.graphics.minimap_nation_item import MiniMapNationItem
from imperialism_remake.lib import qt, utils
from imperialism_remake.server import messages

logger: logging.Logger = logging.getLogger(__name__)


class SinglePlayerScenarioPreview(QtWidgets.QWidget):
    """
    Displays the preview of a single player scenario in the game lobby.

    If a nation is selected the nation_selected signal is emitted with the nation name.
    """

    #: signal, emitted if a nation is selected and the start button is pressed
    nation_selected = QtCore.Signal(int)

    def __init__(self, preview: messages.ScenarioPreview) -> None:
        """
        Show the preview of a scenario or saved game.

        Args:
            preview: The preview as received from the server.
        """
        super().__init__()

        self.preview = preview
        self.selected_nation = None

        # sort nations by name
        nations = [(nation.name, nation.id) for nation in preview.nations]
        nations = sorted(nations)  # by first element, which is the name
        nation_names, self.nation_ids = zip(*nations)

        # fill the widget with useful stuff
        layout = QtWidgets.QGridLayout(self)

        # selection list for nations
        self.nations_list = QtWidgets.QListWidget()
        # self.nations_list.setFixedWidth(200)
        self.nations_list.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection)
        self.nations_list.itemSelectionChanged.connect(self.nations_list_selection_changed)
        self.nations_list.addItems(nation_names)
        self.nations_list.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # 10px extra
        self.nations_list.setFixedWidth(self.nations_list.sizeHintForColumn(0) +
                                        2 * self.nations_list.frameWidth() + 17 + 10)
        # TODO use app.style().pixelMetric(QtWidgets.QStyle.PixelMetric.PM_ScrollBarExtent)
        layout.addWidget(qt.wrap_in_groupbox(self.nations_list, 'Nations'), 0, 0)

        # map view (no scroll bars)
        self.map_scene = QtWidgets.QGraphicsScene()
        self.map_view = qt.FitSceneInViewGraphicsView(self.map_scene)
        self.map_view.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.map_view.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        #       self.map_view.setSizePolicy(QtWidgets.QSizePolicy.Policy.MinimumExpanding, QtWidgets.QSizePolicy.Policy.MinimumExpanding)
        #       self.map_view.setFixedSize(100, 100)
        layout.addWidget(qt.wrap_in_groupbox(self.map_view, 'Map'), 0, 1)

        # scenario description
        self.description = QtWidgets.QPlainTextEdit()
        self.description.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.description.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.description.setReadOnly(True)
        self.description.setPlainText(preview.description)
        height = self.description.fontMetrics().lineSpacing() * 4  # 4 lines high
        self.description.setFixedHeight(height)
        layout.addWidget(qt.wrap_in_groupbox(self.description, 'Description'), 1, 0, 1, 2)  # goes over two columns

        # nation description
        self.nation_info = QtWidgets.QPlainTextEdit()
        self.nation_info.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.nation_info.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.nation_info.setReadOnly(True)
        height = self.nation_info.fontMetrics().lineSpacing() * 6  # 6 lines high
        self.nation_info.setFixedHeight(height)
        layout.addWidget(qt.wrap_in_groupbox(self.nation_info, 'Nation Info'), 2, 0, 1, 2)

        # stretching of the elements
        layout.setRowStretch(0, 1)  # nation list and map get all the available height
        layout.setColumnStretch(1, 1)  # map gets all the available width

        # add the start button
        toolbar = QtWidgets.QToolBar()
        toolbar.addAction(qt.create_action(tools.load_ui_icon('icon.confirm.png'), 'Start selected scenario', toolbar,
                                           trigger_connection=self.start_scenario_clicked))
        layout.addWidget(toolbar, 3, 0, 1, 2, alignment=QtCore.Qt.AlignmentFlag.AlignRight)

        # draw the map
        columns = preview.map_columns
        rows = preview.map_rows
        self.map_scene.setSceneRect(0, 0, columns, rows)

        # fill the ground layer with a neutral color
        item = self.map_scene.addRect(0, 0, columns, rows)
        item.setBrush(QtCore.Qt.GlobalColor.lightGray)
        item.setPen(qt.TRANSPARENT_PEN)
        item.setZValue(0)

        # for all nations
        for nation in preview.nations:
            nation_id = nation.id

            # get nation color
            color = QtGui.QColor()
            color.setNamedColor(nation.color)

            # get nation name
            nation_name = nation.name

            # get nation outline
            path = QtGui.QPainterPath()
            # TODO traversing everything is quite slow go only once and add to paths
            for column in range(0, columns):
                for row in range(0, rows):
                    if nation_id == preview.map[column + row * columns]:
                        path.addRect(column, row, 1, 1)
            path = path.simplified()

            item = MiniMapNationItem(path)
            # by id, because names need not be unique
            item.signaller.clicked.connect(
                partial(self.map_selected_nation, utils.index_of_element(self.nation_ids, nation_id)))
            #           item.signaller.entered.connect(partial(self.change_map_name, nation_name))
            #           item.signaller.left.connect(partial(self.change_map_name, ''))
            brush = QtGui.QBrush(color)
            item.setBrush(brush)

            item.setToolTip(nation_name)

            pen = QtGui.QPen()
            pen.setWidth(2)
            pen.setCosmetic(True)
            item.setPen(pen)

            self.map_scene.addItem(item)
        #           item = self.map_scene.addPath(path, brush=brush) # will use the default pen for outline

    def change_map_name(self, nation_name, event) -> None:
        """
        Display of hoovered nation name.

        Args:
            nation_name: Value used for nation name.
            event: Event handled by this method.
        """
        # TODO not looking nice so far. Improve, display somewhere else (not in the scene).
        self.map_name_item.setText(nation_name)

    def map_selected_nation(self, nation_row, event) -> None:
        """
        Clicked on a nation in the map. Just selects the corresponding row in the nation table.

        Args:
            nation_row: Value used for nation row.
            event: Event handled by this method.
        """
        self.nations_list.setCurrentRow(nation_row)

    def nations_list_selection_changed(self) -> None:
        """
        A nation was selected in the nations table, fill nation description and set it selected.
        """
        row = self.nations_list.currentRow()
        nation_id = self.nation_ids[row]
        #       self.selected_nation = self.preview['nations'][nation_id][constants.NationProperty.NAME]
        self.selected_nation = nation_id
        nation_description = next(nation.description for nation in self.preview.nations if nation.id == nation_id)
        self.nation_info.setPlainText(nation_description)

    def start_scenario_clicked(self) -> None:
        """
        Start scenario button is clicked. Only react if a nation is already selected.
        """
        if self.selected_nation is not None:
            self.nation_selected.emit(self.selected_nation)
