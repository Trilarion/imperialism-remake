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
The main game screen.
"""

import logging

from PySide6 import QtGui, QtCore, QtWidgets

from imperialism_remake.client.game.game_info_panel import GameInfoPanel
from imperialism_remake.client.game.game_scenario import GameScenario
from imperialism_remake.client.game.game_selected_object import GameSelectedObject
from imperialism_remake.client.game.order_buttons_widget import OrderButtonsWidget
from imperialism_remake.client.game.order_screens.game_generic_order_screen import GameGenericOrderScreen
from imperialism_remake.client.game.turn_end_widget import TurnEndWidget
from imperialism_remake.client.game.turn_manager import TurnManager
from imperialism_remake.client.map.generic_screen import GenericScreen
from imperialism_remake.client.map.main_map import MainMap
from imperialism_remake.client.map.workforce_animated_widget import WorkforceAnimatedWidget
from imperialism_remake.client.shell import display, icons
from imperialism_remake.client.shell.application import Application
from imperialism_remake.domain.orders import TurnResult
from imperialism_remake.domain.workers.workforce_factory import WorkforceFactory
from imperialism_remake.lib.gui import widgets

logger: logging.Logger = logging.getLogger(__name__)


class GameMainScreen(GenericScreen):
    """
    The whole screen (layout of single elements and interactions.
    """

    def __init__(self, client: Application, server_base_scenario, selected_nation) -> None:
        """
        Initialize the instance.

        Args:
            client: The running application.
            server_base_scenario: Value used for server base scenario.
            selected_nation: Value used for selected nation.
        """
        logger.debug('__init__ server_base_scenario:%s, selected_nation:%s', server_base_scenario, selected_nation)

        self._selected_nation = selected_nation
        # file the game is being saved to before leaving, empty if the player does not want to leave
        self._leave_after_saving_to = ''
        # whether the map was centered on the capital
        self._centered = False
        self.game_scenario = GameScenario()

        self._main_map = MainMap(self.game_scenario, selected_nation)

        super().__init__(client, self.game_scenario, self._main_map, GameInfoPanel(self.game_scenario))
        self._layout.addWidget(self._toolbar, 0, 0, 1, 2)
        self._layout.addWidget(self._mini_map, 1, 0)

        self.game_scenario.init(server_base_scenario)

        self._selected_object = GameSelectedObject(self._info_panel)

        self._default_cursor = self.main_map.viewport().cursor()

        self._main_map.mouse_press_event.connect(self._main_map_mouse_press_event)
        self._main_map.mouse_move_event.connect(self._main_map_mouse_move_event)

        self._turn_manager = TurnManager(client.connection, self.game_scenario, selected_nation)
        self._turn_manager.event_turn_completed.connect(self._event_turn_completed)

        turn_end_widget = TurnEndWidget(self._turn_manager)
        order_buttons_widget = OrderButtonsWidget(self.game_scenario)
        order_buttons_widget.order_screen_opened.connect(self._show_order_screen)

        self._layout.addWidget(order_buttons_widget, 2, 0)
        self._layout.addWidget(self._info_panel, 3, 0)
        self._layout.addWidget(turn_end_widget, 4, 0)
        self._layout.addWidget(self.main_map, 1, 1, 4, 1)
        self._layout.setRowStretch(3, 1)  # the info box will take all vertical space left
        self._layout.setColumnStretch(1, 1)  # the main map will take all horizontal space left

        self._workforce_widgets = {}

        a = widgets.create_action(icons.load_ui_icon('icon.scenario.load.svg'), 'Load scenario', self,
                                  self.load_scenario_dialog)
        self._toolbar.addAction(a)
        a = widgets.create_action(icons.load_ui_icon('icon.scenario.save.svg'), 'Save scenario', self,
                                  self.save_scenario_dialog)
        self._toolbar.addAction(a)

        self._add_help_and_exit_buttons(client, 'playing-a-game')

        self._add_workforces()

        self._info_panel.refresh_nation_asset_info()

        self._selected_object.set_workforce_widgets_getter(lambda: self._workforce_widgets)

        logger.debug('__init__ finished')

    def showEvent(self, event: QtGui.QShowEvent) -> None:  # noqa: N802
        """
        Center the map on the capital when the screen is shown for the first time.

        Args:
            event: The event.
        """
        super().showEvent(event)
        if not self._centered:
            self._centered = True
            # the map gets its final size only after this event
            QtCore.QTimer.singleShot(0, self, self._center_on_capital)

    def _center_on_capital(self) -> None:
        """
        Center the map on the capital of the player and show the visible part in the mini map.
        """
        self.main_map.center_on_tile(*self.game_scenario.scenario.get_capital_position(self._selected_nation))
        self._mini_map.activate_tracker(self.main_map.visible_rect())

    def _exit(self) -> None:
        """
        Ask whether to save the game before leaving it. If so, the screen is left when the server confirms that the game
        is saved (see saving_finished).
        """
        buttons = QtWidgets.QMessageBox.StandardButton
        answer = QtWidgets.QMessageBox.question(self, 'Leave game',
                                                'Do you want to save the game before leaving it?\n'
                                                'Orders of the current turn are not saved.',
                                                buttons.Save | buttons.Discard | buttons.Cancel, buttons.Save)
        self._leave_after_saving_to = ''
        if answer == buttons.Save:
            self._leave_after_saving_to = self.save_scenario_dialog()
        elif answer == buttons.Discard:
            super()._exit()

    def _load_scenario(self, file_name: str) -> None:
        """
        Ask the server to load a saved game. The client confirms it once the server has loaded it.

        Args:
            file_name: The file.
        """
        self._client.load_saved_game(file_name)

    def _save_scenario(self, file_name: str) -> None:
        """
        Ask the server to save the game. The client tells the player the result when the server answers.

        Args:
            file_name: The file.
        """
        self._client.connection.request_game_to_save(file_name)

    def _show_order_screen(self, order_screen: GameGenericOrderScreen) -> None:
        """
        Show a screen for orders until it is closed.

        Args:
            order_screen: The screen.
        """
        order_screen.closed.connect(self._order_screen_closed)
        self._client.widget_switcher.show(order_screen)

    def _order_screen_closed(self) -> None:
        """
        Return to this screen.
        """
        self._client.widget_switcher.switch(self)

    def saving_finished(self, file_name: str, saved: bool) -> None:
        """
        The server answered a request to save the game. If the player wanted to leave after saving, leave now, but stay
        if the game could not be saved.

        Args:
            file_name: The file of the request.
            saved: Whether the game was saved.
        """
        if not self._leave_after_saving_to or file_name != self._leave_after_saving_to:
            return
        self._leave_after_saving_to = ''
        if saved:
            super()._exit()

    def _main_map_mouse_press_event(self, main_map, event: QtGui.QMouseEvent) -> None:
        """
        Handle the main map mouse press event.

        Args:
            main_map: Value used for main map.
            event: Event handled by this method.
        """
        scene_position = main_map.mapToScene(event.pos()) / display.TILE_SIZE
        column, row = self.game_scenario.scenario.map_position(scene_position.x(), scene_position.y())

        logger.debug("_main_map_mouse_press_event x:%s, y:%s, button:%s, row:%s, col:%s", event.x(), event.y(),
                     event.button(), row,
                     column)

        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            logger.debug("_main_map_mouse_press_event reset selected object and select other if it is there")
            self._selected_object.deselect_widget_object_rather_than(row, column)

        elif event.button() == QtCore.Qt.MouseButton.RightButton:
            logger.debug("_main_map_mouse_press_event do duty action or nothing")

            # the selected worker refuses tiles that are busy with another worker
            if self._selected_object.is_selected():
                self._selected_object.do_action(row, column)

    def _main_map_mouse_move_event(self, column: int, row: int) -> None:
        """
        Handle the main map mouse move event.

        Args:
            column: Value used for column.
            row: Value used for row.
        """
        self._update_cursor(row, column)

    def _update_cursor(self, row: int, column: int) -> None:
        """
        Update cursor.

        Args:
            row: Value used for row.
            column: Value used for column.
        """
        if self._selected_object.is_selected():
            cursor = self._selected_object.get_workforce_to_action_cursor(row, column)

            if cursor is None:
                self._set_default_cursor()
            elif cursor != self.main_map.viewport().cursor():
                logger.debug("_update_cursor cursor changed cur_curs:%s, cursor:%s, row:%s, column:%s",
                             hex(id(self.main_map.viewport().cursor())), hex(id(cursor)), row, column)
                self.main_map.viewport().setCursor(cursor)
        elif self._default_cursor != self.main_map.viewport().cursor():
            self._set_default_cursor()

    def _set_default_cursor(self) -> None:
        """
        Set default cursor.
        """
        logger.debug("_set_default_cursor set default cursor")
        self.main_map.viewport().setCursor(self._default_cursor)

    def _selected_widget_object_event(self, widget_object: WorkforceAnimatedWidget) -> None:
        """
        Handle the selected widget object event.

        Args:
            widget_object: Value used for widget object.
        """
        self._set_default_cursor()

        self._selected_object.select_widget_object(widget_object)

        row, col = widget_object.get_workforce().get_current_position()
        logger.debug("_selected_widget_object_event object type:%s, row:%s, col :%s",
                     widget_object.get_workforce().get_type(), row, col)

    def _deselected_widget_object_event(self, widget_object: WorkforceAnimatedWidget) -> None:
        """
        Handle the deselected widget object event.

        Args:
            widget_object: Value used for widget object.
        """
        logger.debug("_deselected_widget_object_event object type:%s", widget_object.get_workforce().get_type())
        self._set_default_cursor()

    def _event_turn_completed(self, turn_result: TurnResult) -> None:
        """
        Perform the event turn completed operation.

        Args:
            turn_result: Value used for turn result.
        """
        logger.debug("_event_turn_completed")

        for k, wf_widget in self._workforce_widgets.items():
            wf_widget.destroy()
            del wf_widget
        self._workforce_widgets = {}

        self.game_scenario.scenario.update_scenario_base(turn_result.get_scenario_base())

        self._add_workforces()

        self._main_map.partial_redraw()

        self._info_panel.refresh_nation_asset_info()

    def _add_workforces(self) -> None:
        """
        Add workforces.
        """
        for nation in self.game_scenario.scenario.nations():
            for k, workforce in self.game_scenario.scenario.get_nation_asset(nation).get_workforces().items():
                new_workforce = WorkforceFactory.create_new_workforce(self.game_scenario.scenario,
                                                                      self._turn_manager.get_turn_planned(),
                                                                      workforce)
                r, c = new_workforce.get_current_position()
                new_workforce_widget = WorkforceAnimatedWidget(self._main_map, new_workforce)
                new_workforce_widget.plan_action(r, c, new_workforce.get_action())

                new_workforce_widget.hovered.connect(self._info_panel.update_workforce_info)
                new_workforce_widget.event_widget_selected.connect(self._selected_widget_object_event)
                new_workforce_widget.event_widget_deselected.connect(self._deselected_widget_object_event)

                self._workforce_widgets[new_workforce_widget.get_workforce().get_id()] = new_workforce_widget

    def deleteLater(self) -> None:
        """
        Delete later.
        """
        logger.debug('deleteLater')

        self._turn_manager.destroy()
        super().deleteLater()
