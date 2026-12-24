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
Provide shared behavior for generic client screens.
"""

import logging
from functools import partial

from PySide6 import QtCore, QtGui, QtWidgets

from imperialism_remake.client.map.info_panel import InfoPanel
from imperialism_remake.client.map.main_map import MainMap
from imperialism_remake.client.map.mini_map import MiniMap
from imperialism_remake.client.shell import icons
from imperialism_remake.client.shell.application import Application
from imperialism_remake.config import paths
from imperialism_remake.lib.gui import widgets

logger: logging.Logger = logging.getLogger(__name__)


class GenericScreen(QtWidgets.QWidget):
    """
    The screen the contains the whole scenario editor. Is copied into the application main window if the user
    clicks on the editor pixmap in the client main screen.
    """

    def __init__(self, client: Application, generic_scenario, main_map: MainMap, info_panel: InfoPanel) -> None:
        """
        Create and setup all the elements.

        Args:
            client: The running application.
            generic_scenario: Value used for generic scenario.
            main_map: Value used for main map.
            info_panel: Shows information about the tile under the mouse.
        """
        super().__init__()

        logger.debug('__init__')

        # store the client
        self._client = client

        self.generic_scenario = generic_scenario

        # toolbar on top of the window
        self._toolbar = QtWidgets.QToolBar()
        self._toolbar.setIconSize(QtCore.QSize(32, 32))

        # info box widget
        self._info_panel = info_panel

        # main map
        self.main_map = main_map
        self.main_map.mouse_move_event.connect(self._info_panel.update_tile_info)

        # mini map
        self._mini_map = MiniMap(self.generic_scenario)
        self._mini_map.roi_changed.connect(self.main_map.set_center_position)

        # connect to scenario
        self.generic_scenario.scenario_changed.connect(self.scenario_changed)

        # layout of widgets and toolbar
        self._layout = QtWidgets.QGridLayout(self)

    def _add_help_and_exit_buttons(self, client: Application, help_section: str) -> None:
        """
        Add help and exit buttons.

        Args:
            client: The running application.
            help_section: Id of the section of the tutorial that the help button shows.
        """
        # spacer
        spacer = QtWidgets.QWidget()
        spacer.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Expanding)
        self._toolbar.addWidget(spacer)

        self._toolbar.addSeparator()

        clock = widgets.ClockLabel()
        self._toolbar.addWidget(clock)

        # help and exit action
        a = QtGui.QAction(icons.load_ui_icon('icon.help.svg'), 'Show help', self)
        a.triggered.connect(partial(client.show_help_browser, path=paths.DOCUMENTATION_TUTORIAL_FILE,
                                    section=help_section))
        self._toolbar.addAction(a)

        a = QtGui.QAction(icons.load_ui_icon('icon.back_to_startscreen.svg'), 'Exit to main menu', self)
        a.triggered.connect(self._exit)
        self._toolbar.addAction(a)

    def _exit(self) -> None:
        """
        Leave this screen for the start screen.
        """
        self._client.switch_to_start_screen()

    def scenario_changed(self) -> None:
        """
        Update the GUI in the right order.
        """

        logger.debug('scenario_changed')

        # first repaint the map
        self.main_map.redraw()

        # repaint the overview
        self._mini_map.redraw()

        # show the tracker rectangle in the overview with the right size
        self._mini_map.activate_tracker(self.main_map.visible_rect())

    def load_scenario_dialog(self) -> None:
        """
        Show the load a scenario dialog. Then loads it if the user has selected one.
        """
        logger.debug("load_scenario_dialog")

        # noinspection PyCallByClass
        file_name = QtWidgets.QFileDialog.getOpenFileName(self, 'Load Scenario', paths.SCENARIO_FOLDER,
                                                          'Scenario Files (*.scenario)')[0]
        if file_name:
            self._load_scenario(file_name)

    def _load_scenario(self, file_name: str) -> None:
        """
        Load the chosen scenario file. Reporting a failure is up to the screen or scenario that loads.

        Args:
            file_name: The file.
        """
        self.generic_scenario.load(file_name)

    def save_scenario_dialog(self) -> str:
        """
        Show the save a scenario dialog. Then saves it.

        Returns:
            The chosen file, empty if the user chose none.
        """
        logger.debug("save_scenario_dialog")

        # noinspection PyCallByClass
        file_name = QtWidgets.QFileDialog.getSaveFileName(self, 'Save Scenario', paths.SCENARIO_FOLDER,
                                                          'Scenario Files (*.scenario)')[0]
        if file_name:
            self._save_scenario(file_name)
        return file_name

    def _save_scenario(self, file_name: str) -> None:
        """
        Save the scenario to the chosen file. Reporting the result is up to the screen or scenario that saves.

        Args:
            file_name: The file.
        """
        self.generic_scenario.save(file_name)
