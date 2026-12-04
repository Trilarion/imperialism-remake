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

Present transport actions in the game order interface.

Copyright (c) 2026 The Imperialism Remake team
"""

import logging

from PySide6 import QtWidgets

from imperialism_remake.client.game.game_scenario import GameScenario

logger: logging.Logger = logging.getLogger(__name__)


class GameOrderTransportScreen(QtWidgets.QWidget):
    """
    The screen the contains the whole scenario editor. Is copied into the application main window if the user
    clicks on the editor pixmap in the client main screen.
    """

    def __init__(self, scenario: GameScenario, client) -> None:
        """
        Initialize the instance.

        Args:
            scenario: Value used for scenario.
            client: Value used for client.
        """
        super().__init__()

        logger.debug('__init__')
