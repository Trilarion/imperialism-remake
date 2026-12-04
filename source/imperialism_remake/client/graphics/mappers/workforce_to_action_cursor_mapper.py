# Imperialism remake
# Copyright (C) The remake team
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

Map workforce actions to cursor graphics.

Copyright (c) 2026 The Imperialism Remake team
"""

import logging

from PySide6 import QtGui

from imperialism_remake.base import constants
from imperialism_remake.server.models.workforce_action import WorkforceAction

logger: logging.Logger = logging.getLogger(__name__)


class WorkforceToActionCursorMapper:
    """
    Represent workforce to action cursor mapper.
    """
    def __init__(self, server_scenario) -> None:
        """
        Initialize the instance.

        Args:
            server_scenario: Value used for server scenario.
        """
        super().__init__()

        self._cursors = {}
        self._cursor_not_allowed = {}

        workforce_action_cursor_settings = server_scenario.get_workforce_action_cursor_settings()
        for workforce_type in workforce_action_cursor_settings:
            if workforce_type not in self._cursors:
                self._cursors[workforce_type] = {}

            self._cursors[workforce_type][WorkforceAction.MOVE] = QtGui.QCursor(QtGui.QPixmap(
                constants.extend(constants.GRAPHICS_MAP_ICON_FOLDER,
                                 workforce_action_cursor_settings[workforce_type]['workforce_action_cursor_move'])))
            self._cursors[workforce_type][WorkforceAction.DUTY_ACTION] = QtGui.QCursor(QtGui.QPixmap(
                constants.extend(constants.GRAPHICS_MAP_ICON_FOLDER,
                                 workforce_action_cursor_settings[workforce_type][
                                     'workforce_action_cursor_duty_action'])))
            self._cursor_not_allowed[workforce_type] = QtGui.QCursor(QtGui.QPixmap(
                constants.extend(constants.GRAPHICS_MAP_ICON_FOLDER,
                                 workforce_action_cursor_settings[workforce_type][
                                     'workforce_action_cursor_not_allowed'])))

    def get_cursor_of_type(self, workforce_type: int, action: WorkforceAction):
        """
        Return cursor of type.

        Args:
            workforce_type: Value used for workforce type.
            action: Value used for action.

        Returns:
            Result produced by this operation.
        """
        return self._cursors[workforce_type][action]

    def get_cursor_not_allowed_of_type(self, workforce_type: int):
        """
        Return cursor not allowed of type.

        Args:
            workforce_type: Value used for workforce type.

        Returns:
            Result produced by this operation.
        """
        return self._cursor_not_allowed[workforce_type]
