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

Present controls for ending the current game turn.

Copyright (c) 2026 The Imperialism Remake team
"""

import logging

from PySide6 import QtWidgets, QtCore

from imperialism_remake.base import tools
from imperialism_remake.client.game.turn_manager import TurnManager

logger: logging.Logger = logging.getLogger(__name__)


class TurnEndWidget(QtWidgets.QWidget):
    """
    Represent turn end widget.
    """
    def __init__(self, turn_manager: TurnManager) -> None:
        """
        Initialize the instance.

        Args:
            turn_manager: Value used for turn manager.
        """
        super().__init__()

        logger.debug('__init__')

        button = QtWidgets.QPushButton("", self)
        button.setIcon(tools.load_ui_icon('icon.end_turn.png'))
        button.setIconSize(QtCore.QSize(24, 24))
        button.clicked.connect(self._turn_end_clicked)

        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(button)

        self._turn_manager = turn_manager

    def _turn_end_clicked(self) -> None:
        """
        Perform the turn end clicked operation.
        """
        logger.debug("_turn_end_clicked")

        self._turn_manager.make_turn()
