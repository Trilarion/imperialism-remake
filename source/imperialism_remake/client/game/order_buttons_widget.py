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
Provide buttons for selecting game orders.
"""

import logging

from PySide6 import QtCore, QtWidgets

from imperialism_remake.client.game.game_scenario import GameScenario
from imperialism_remake.client.game.order_screens.game_generic_order_screen import GameGenericOrderScreen
from imperialism_remake.client.shell import display, icons

BUTTON_WIDTH = display.PANEL_VIEW_WIDTH // 5

logger: logging.Logger = logging.getLogger(__name__)


class OrderButtonsWidget(QtWidgets.QWidget):
    """
    Buttons opening the screens for the orders of the nation.
    """

    #: emitted with the new screen (GameGenericOrderScreen) when a button is clicked
    order_screen_opened = QtCore.Signal(object)

    def __init__(self, game_scenario: GameScenario) -> None:
        """
        Initialize the instance.

        Args:
            game_scenario: Value used for game scenario.
        """
        super().__init__()
        self.game_scenario = game_scenario

        logger.debug('__init__')

        buttons = QtWidgets.QToolBar()
        buttons.setFixedWidth(display.PANEL_VIEW_WIDTH)
        buttons.setFixedHeight(BUTTON_WIDTH)

        button = QtWidgets.QPushButton("", self)
        button.setIcon(icons.load_ui_icon('icon.transport.button.svg'))
        button.setFixedSize(BUTTON_WIDTH, BUTTON_WIDTH)
        button.clicked.connect(self._transport_clicked)

        buttons.addWidget(button)

        button = QtWidgets.QPushButton("", self)
        button.setIcon(icons.load_ui_icon('icon.industry.button.svg'))
        button.setFixedSize(BUTTON_WIDTH, BUTTON_WIDTH)
        button.clicked.connect(self._industry_clicked)

        buttons.addWidget(button)

        button = QtWidgets.QPushButton("", self)
        button.setIcon(icons.load_ui_icon('icon.market.button.svg'))
        button.setFixedSize(BUTTON_WIDTH, BUTTON_WIDTH)
        button.clicked.connect(self._market_clicked)

        buttons.addWidget(button)

        button = QtWidgets.QPushButton("", self)
        button.setIcon(icons.load_ui_icon('icon.diplomacy.button.svg'))
        button.setFixedSize(BUTTON_WIDTH, BUTTON_WIDTH)
        button.clicked.connect(self._diplomacy_clicked)

        buttons.addWidget(button)

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(buttons)
        layout.addStretch()

    def _transport_clicked(self) -> None:
        """
        Perform the transport clicked operation.
        """
        logger.debug("_transport_clicked")

        widget = GameGenericOrderScreen(self.game_scenario)
        widget.set_transport_screen()
        self.order_screen_opened.emit(widget)

    def _industry_clicked(self) -> None:
        """
        Perform the industry clicked operation.
        """
        logger.debug("_industry_clicked")

        widget = GameGenericOrderScreen(self.game_scenario)
        widget.set_industry_screen()
        self.order_screen_opened.emit(widget)

    def _market_clicked(self) -> None:
        """
        Perform the market clicked operation.
        """
        logger.debug("_market_clicked")

        widget = GameGenericOrderScreen(self.game_scenario)
        widget.set_market_screen()
        self.order_screen_opened.emit(widget)

    def _diplomacy_clicked(self) -> None:
        """
        Perform the diplomacy clicked operation.
        """
        logger.debug("_diplomacy_clicked")

        widget = GameGenericOrderScreen(self.game_scenario)
        widget.set_diplomacy_screen()
        self.order_screen_opened.emit(widget)
