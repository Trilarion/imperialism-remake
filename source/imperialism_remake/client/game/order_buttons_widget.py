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

Provide buttons for selecting game orders.

Copyright (c) 2026 The Imperialism Remake team
"""

import logging

from PySide6 import QtWidgets

from imperialism_remake.base import tools, constants
from imperialism_remake.client.game.game_scenario import GameScenario
from imperialism_remake.client.game.order_screens.game_generic_order_screen import GameGenericOrderScreen

BUTTON_WIDTH = constants.PANEL_VIEW_WIDTH // 5

logger: logging.Logger = logging.getLogger(__name__)


class OrderButtonsWidget(QtWidgets.QWidget):
    """
    Represent order buttons widget.
    """
    def __init__(self, scenario: GameScenario, client) -> None:
        """
        Initialize the instance.

        Args:
            scenario: Value used for scenario.
            client: Value used for client.
        """
        super().__init__()
        self.scenario = scenario
        self.client = client

        logger.debug('__init__')

        buttons = QtWidgets.QToolBar()
        buttons.setFixedWidth(constants.PANEL_VIEW_WIDTH)
        buttons.setFixedHeight(BUTTON_WIDTH)

        button = QtWidgets.QPushButton("", self)
        button.setIcon(tools.load_ui_icon('icon.transport.button.png'))
        button.setFixedSize(BUTTON_WIDTH, BUTTON_WIDTH)
        button.clicked.connect(self._transport_clicked)

        buttons.addWidget(button)

        button = QtWidgets.QPushButton("", self)
        button.setIcon(tools.load_ui_icon('icon.industry.button.png'))
        button.setFixedSize(BUTTON_WIDTH, BUTTON_WIDTH)
        button.clicked.connect(self._industry_clicked)

        buttons.addWidget(button)

        button = QtWidgets.QPushButton("", self)
        button.setIcon(tools.load_ui_icon('icon.market.button.png'))
        button.setFixedSize(BUTTON_WIDTH, BUTTON_WIDTH)
        button.clicked.connect(self._market_clicked)

        buttons.addWidget(button)

        button = QtWidgets.QPushButton("", self)
        button.setIcon(tools.load_ui_icon('icon.diplomacy.button.png'))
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

        widget = GameGenericOrderScreen(self.scenario, self.client)
        widget.set_transport_screen()
        self.client.widget_switcher.show(widget)

    def _industry_clicked(self) -> None:
        """
        Perform the industry clicked operation.
        """
        logger.debug("_industry_clicked")

        widget = GameGenericOrderScreen(self.scenario, self.client)
        widget.set_industry_screen()
        self.client.widget_switcher.show(widget)

    def _market_clicked(self) -> None:
        """
        Perform the market clicked operation.
        """
        logger.debug("_market_clicked")

        widget = GameGenericOrderScreen(self.scenario, self.client)
        widget.set_market_screen()
        self.client.widget_switcher.show(widget)

    def _diplomacy_clicked(self) -> None:
        """
        Perform the diplomacy clicked operation.
        """
        logger.debug("_diplomacy_clicked")

        widget = GameGenericOrderScreen(self.scenario, self.client)
        widget.set_diplomacy_screen()
        self.client.widget_switcher.show(widget)
