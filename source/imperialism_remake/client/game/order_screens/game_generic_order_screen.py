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
Provide shared behavior for game order screens.
"""

import logging

from PySide6 import QtCore, QtGui, QtWidgets

from imperialism_remake.client.game.order_screens.game_left_info_panel_order_screen import GameLeftInfoPanel
from imperialism_remake.client.game.order_screens.game_order_diplomacy_screen import GameOrderDiplomacyScreen
from imperialism_remake.client.game.order_screens.game_order_industry_screen import GameOrderIndustryScreen
from imperialism_remake.client.game.order_screens.game_order_market_screen import GameOrderMarketScreen
from imperialism_remake.client.game.order_screens.game_order_transport_screen import GameOrderTransportScreen
from imperialism_remake.client.map.generic_scenario import GenericScenario
from imperialism_remake.client.shell import icons
from imperialism_remake.lib.gui import widgets

logger: logging.Logger = logging.getLogger(__name__)


class GameGenericOrderScreen(QtWidgets.QGraphicsView):
    """
    The screen for the orders of the nation, with one page each for transport, industry, market and diplomacy.
    """

    #: emitted when the player leaves the orders
    closed = QtCore.Signal()

    def __init__(self, game_scenario: GenericScenario) -> None:
        """
        Create and setup all the elements.

        Args:
            game_scenario: Value used for game scenario.
        """
        super().__init__()

        logger.debug('__init__')

        self.game_scenario = game_scenario

        # toolbar on top of the window
        self._toolbar = QtWidgets.QToolBar()
        self._toolbar.setIconSize(QtCore.QSize(32, 32))

        self._add_order_buttons_on_top()

        self._layout = QtWidgets.QGridLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)

        self._layout.addWidget(self._toolbar, 0, 0, 1, 2)
        left_info_panel = GameLeftInfoPanel(self.game_scenario)
        left_info_panel.closed.connect(self.closed)
        self._layout.addWidget(left_info_panel, 1, 0)

        self._layout.setRowStretch(1, 1)
        self._layout.setColumnStretch(1, 1)

        self._screen = None

    def _add_order_buttons_on_top(self) -> None:
        """
        Add order buttons on top.
        """
        spacer = QtWidgets.QWidget()
        spacer.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Expanding)
        self._toolbar.addWidget(spacer)

        self._transport_top_button = QtGui.QAction(icons.load_ui_icon('icon.order_screen.transport.svg'),
                                                       'Transport', self)
        self._transport_top_button.triggered.connect(self._transport_clicked)
        self._toolbar.addAction(self._transport_top_button)

        self._industry_top_button = QtGui.QAction(icons.load_ui_icon('icon.order_screen.industry.svg'), 'Industry',
                                                      self)
        self._industry_top_button.triggered.connect(self._industry_clicked)
        self._toolbar.addAction(self._industry_top_button)

        self._market_top_button = QtGui.QAction(icons.load_ui_icon('icon.order_screen.market.svg'), 'Market', self)
        self._market_top_button.triggered.connect(self._market_clicked)
        self._toolbar.addAction(self._market_top_button)

        self._diplomacy_top_button = QtGui.QAction(icons.load_ui_icon('icon.order_screen.diplomacy.svg'),
                                                       'Diplomacy', self)
        self._diplomacy_top_button.triggered.connect(self._diplomacy_clicked)
        self._toolbar.addAction(self._diplomacy_top_button)

        spacer = QtWidgets.QWidget()
        spacer.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Expanding)
        self._toolbar.addWidget(spacer)

        self._toolbar.addSeparator()

        clock = widgets.ClockLabel()
        self._toolbar.addWidget(clock)

    def set_transport_screen(self) -> None:
        """
        Set transport screen.
        """
        self._set_screen(GameOrderTransportScreen)

        self._transport_top_button.setDisabled(True)
        self._industry_top_button.setDisabled(False)
        self._market_top_button.setDisabled(False)
        self._diplomacy_top_button.setDisabled(False)

    def set_industry_screen(self) -> None:
        """
        Set industry screen.
        """
        self._set_screen(GameOrderIndustryScreen)

        self._transport_top_button.setDisabled(False)
        self._industry_top_button.setDisabled(True)
        self._market_top_button.setDisabled(False)
        self._diplomacy_top_button.setDisabled(False)

    def set_market_screen(self) -> None:
        """
        Set market screen.
        """
        self._set_screen(GameOrderMarketScreen)

        self._transport_top_button.setDisabled(False)
        self._industry_top_button.setDisabled(False)
        self._market_top_button.setDisabled(True)
        self._diplomacy_top_button.setDisabled(False)

    def set_diplomacy_screen(self) -> None:
        """
        Set diplomacy screen.
        """
        self._set_screen(GameOrderDiplomacyScreen)

        self._transport_top_button.setDisabled(False)
        self._industry_top_button.setDisabled(False)
        self._market_top_button.setDisabled(False)
        self._diplomacy_top_button.setDisabled(True)

    def _set_screen(self, type_screen) -> None:
        """
        Set screen.

        Args:
            type_screen: Value used for type screen.
        """
        if self._screen:
            self._layout.removeWidget(self._screen)

        self._screen = type_screen(self.game_scenario)
        self._layout.addWidget(self._screen, 1, 1)

    def _transport_clicked(self) -> None:
        """
        Perform the transport clicked operation.
        """
        self.set_transport_screen()

    def _industry_clicked(self) -> None:
        """
        Perform the industry clicked operation.
        """
        self.set_industry_screen()

    def _market_clicked(self) -> None:
        """
        Perform the market clicked operation.
        """
        self.set_market_screen()

    def _diplomacy_clicked(self) -> None:
        """
        Perform the diplomacy clicked operation.
        """
        self.set_diplomacy_screen()
