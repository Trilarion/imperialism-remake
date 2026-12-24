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
Animate workforce action cursors.
"""

import logging

from PySide6 import QtGui, QtCore

from imperialism_remake.client.map import scene_utils
from imperialism_remake.client.map.main_map import MainMap
from imperialism_remake.client.map.pixmaps.workforce_to_action_cursor_mapper import WorkforceToActionCursorMapper
from imperialism_remake.domain.enums import WorkforceAction
from imperialism_remake.domain.workers.workforce_common import WorkforceCommon
from imperialism_remake.lib.gui.blinking_animated_widget import BlinkingAnimatedWidget

logger: logging.Logger = logging.getLogger(__name__)


class WorkforceAnimatedWidget(BlinkingAnimatedWidget):
    """
    A worker on the map.
    """
    event_widget_selected = QtCore.Signal(object)
    event_widget_deselected = QtCore.Signal(object)
    #: emitted with the name of the worker when the mouse enters the widget and with None when it leaves it
    hovered = QtCore.Signal(object)

    def __init__(self, main_map: MainMap, workforce_common: WorkforceCommon) -> None:
        """
        Initialize the instance.

        Args:
            main_map: Value used for main map.
            workforce_common: Value used for workforce common.
        """
        super().__init__(main_map.generic_scenario.get_workforce_to_texture_mapper().get_pixmap_of_type(
            workforce_common.get_type().value,
            WorkforceAction.STAND))

        self.setMouseTracking(True)

        self.setStyleSheet("background-color: rgba(0,0,0,0%)")

        self.setWindowFlags(QtCore.Qt.WindowType.Popup | QtCore.Qt.WindowType.FramelessWindowHint)

        self._workforce_common = workforce_common
        self._generic_scenario = main_map.generic_scenario

        # do not store the scene: a worker holding the scene that owns it can crash when both are garbage-collected,
        # see docs/design/pyside6_bugs.md
        self._item = main_map.scene.addWidget(self)
        self._item.setZValue(10)

        pixmaps_duty_action = self._generic_scenario.get_workforce_to_texture_mapper().get_pixmap_of_type(
            self._workforce_common.get_type().value,
            WorkforceAction.DUTY_ACTION)
        self._add_animation_pixmaps(pixmaps_duty_action)

        self._workforce_to_action_icon_mapper = WorkforceToActionCursorMapper(main_map.generic_scenario.scenario)

    def destroy(self) -> None:
        """
        Perform the destroy operation.
        """
        logger.debug("destroy:%s", self._workforce_common.get_id())
        self._item.scene().removeItem(self._item)

    def _display(self) -> None:
        """
        Perform the display operation.
        """
        if self._workforce_common.get_action() == WorkforceAction.DUTY_ACTION or self._workforce_common.get_action() == WorkforceAction.MOVE:
            row, column = self._workforce_common.get_new_position()
        else:
            row, column = self._workforce_common.get_current_position()

        logger.debug("_display row:%s, col:%s", row, column)

        scene_utils.put_widget_in_tile_center(self, row, column)

        if self._workforce_common.get_action() == WorkforceAction.DUTY_ACTION:
            self.start_animation()
        else:
            self.stop_animation()

        # sleeping workers are gray, disbanded ones fade until the server removes them at the end of the turn
        if self._workforce_common.get_action() == WorkforceAction.SLEEP:
            self.start_gray()
        else:
            self.stop_gray()
        self.set_faded(self._workforce_common.get_action() == WorkforceAction.DISBAND)

    def plan_action(self, new_row: int, new_column: int, workforce_action: WorkforceAction) -> None:
        """
        Perform the plan action operation.

        Args:
            new_row: Value used for new row.
            new_column: Value used for new column.
            workforce_action: Value used for workforce action.
        """
        logger.debug("plan_action id:%s, type:%s, new_row:%s, new_column:%s, workforce_action:%s",
                     self._workforce_common.get_id(),
                     self._workforce_common.get_type(), new_row, new_column, workforce_action)

        if workforce_action != WorkforceAction.EDITOR:
            self._workforce_common.plan_action(new_row, new_column, workforce_action)

        self._display()

    def cancel_action(self) -> None:
        """
        Perform the cancel action operation.
        """
        logger.debug("cancel_action id:%s, type:%s", self._workforce_common.get_id(), self._workforce_common.get_type())

        self._workforce_common.cancel_action()

        self._display()

    def is_action_allowed(self, new_row: int, new_column: int, workforce_action: WorkforceAction) -> bool:
        """
        Return whether action allowed.

        Args:
            new_row: Value used for new row.
            new_column: Value used for new column.
            workforce_action: Value used for workforce action.

        Returns:
            Result produced by this operation.
        """
        return self._workforce_common.is_action_allowed(new_row, new_column, workforce_action)

    def get_workforce(self) -> WorkforceCommon:
        """
        Return workforce.

        Returns:
            Result produced by this operation.
        """
        return self._workforce_common

    def get_workforce_to_action_cursor(self, new_row: int, new_column: int) -> QtGui.QCursor:
        """
        Return workforce to action cursor.

        Args:
            new_row: Value used for new row.
            new_column: Value used for new column.

        Returns:
            Result produced by this operation.
        """
        if self.is_action_allowed(new_row, new_column, WorkforceAction.DUTY_ACTION):
            cursor = self._workforce_to_action_icon_mapper.get_cursor_of_type(
                self._workforce_common.get_type().value,
                WorkforceAction.DUTY_ACTION)
            logger.debug("get_workforce_to_action_pixmap new_row:%s, new_column:%s, workforce type:%s, action:%s",
                         new_row,
                         new_column, self._workforce_common.get_type(), WorkforceAction.DUTY_ACTION)
        elif self.is_action_allowed(new_row, new_column, WorkforceAction.MOVE):
            cursor = self._workforce_to_action_icon_mapper.get_cursor_of_type(
                self._workforce_common.get_type().value,
                WorkforceAction.MOVE)
            logger.debug("get_workforce_to_action_pixmap new_row:%s, new_column:%s, workforce type:%s, action:%s",
                         new_row,
                         new_column, self._workforce_common.get_type(), WorkforceAction.MOVE)
        else:
            cursor = self._workforce_to_action_icon_mapper.get_cursor_not_allowed_of_type(
                self._workforce_common.get_type().value)
            logger.debug("get_workforce_to_action_pixmap new_row:%s, new_column:%s, workforce type:%s, action:%s",
                         new_row,
                         new_column, self._workforce_common.get_type(), "not allowed")

        return cursor

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:
        """
        Handle the mouse press event.

        Args:
            event: Event handled by this method.
        """
        super().mousePressEvent(event)
        logger.debug("mousePressEvent id:%s, type:%s", self._workforce_common.get_id(),
                     self._workforce_common.get_type())

        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            self.event_widget_selected.emit(self)

    def enterEvent(self, event: QtCore.QEvent) -> None:
        """
        Handle the enter event.

        Args:
            event: Event handled by this method.
        """
        super().enterEvent(event)
        logger.debug("enterEvent id:%s, type:%s", self._workforce_common.get_id(), self._workforce_common.get_type())

        self.hovered.emit(self._workforce_common.get_name())

    def leaveEvent(self, event: QtCore.QEvent) -> None:
        """
        Handle the leave event.

        Args:
            event: Event handled by this method.
        """
        super().leaveEvent(event)
        logger.debug("leaveEvent id:%s, type:%s", self._workforce_common.get_id(), self._workforce_common.get_type())

        self.hovered.emit(None)
