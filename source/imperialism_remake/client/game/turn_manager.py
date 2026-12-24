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
Coordinate turn progression in the client.
"""

import logging

from PySide6 import QtCore

from imperialism_remake.client.shell.connection import ClientNetworkConnection
from imperialism_remake.domain.orders import TurnPlanned, TurnResult
from imperialism_remake.protocol import identifiers
from imperialism_remake.protocol.network_client import NetworkClient

logger: logging.Logger = logging.getLogger(__name__)


class TurnManager(QtCore.QObject):
    """
    Represent turn manager.
    """
    event_turn_completed = QtCore.Signal(TurnResult)

    def __init__(self, connection: ClientNetworkConnection, game_scenario, selected_nation) -> None:
        """
        Initialize the instance.

        Args:
            connection: The connection to the server.
            game_scenario: Value used for game scenario.
            selected_nation: Value used for selected nation.
        """
        super().__init__()

        logger.debug('__init__')

        self._connection = connection
        self._game_scenario = game_scenario
        self._selected_nation = selected_nation
        self._turn_planned = TurnPlanned(self._selected_nation)

        self._connection.connect_to_game(self._game_message_received)

    def get_selected_nation(self):
        """
        Return selected nation.

        Returns:
            Result produced by this operation.
        """
        return self._selected_nation

    def get_turn_planned(self) -> TurnPlanned:
        """
        Return turn planned.

        Returns:
            Result produced by this operation.
        """
        return self._turn_planned

    def make_turn(self) -> None:
        """
        Create turn.
        """
        logger.debug("make_turn start")

        logger.debug("send next planned state for workforces: %s", self._turn_planned.get_workforces())
        self._send_turn_planned_to_server(self._turn_planned)

        logger.debug("turn planned")

    def _process_turn_result(self, turn_result) -> None:
        """
        Process turn result.

        Args:
            turn_result: Value used for turn result.
        """
        logger.debug("_process_turn_result")

        del self._turn_planned
        self._turn_planned = TurnPlanned(self._selected_nation)

        self.event_turn_completed.emit(TurnResult(turn_result.scenario.to_scenario_base()))

    def _send_turn_planned_to_server(self, turn_planned: TurnPlanned) -> None:
        """
        Perform the send turn planned to server operation.

        Args:
            turn_planned: Value used for turn planned.
        """
        logger.debug("_send_turn_planned_to_server message:%s", turn_planned)

        self._connection.request_turn_process_for_game(turn_planned)

    def _game_message_received(self, client: NetworkClient, channel: identifiers.C, action: identifiers.M, content) -> None:
        """
        Perform the game message received operation.

        Args:
            client: Value used for client.
            channel: Value used for channel.
            action: Value used for action.
            content: Value used for content.
        """
        logger.debug("_game_message_received message action:%s, content:%s", action, content)
        if action == identifiers.M.GAME_TURN_PROCESS_RESPONSE:
            self._process_turn_result(content)

    def destroy(self) -> None:
        """
        Perform the destroy operation.
        """
        logger.debug("destroy")
        self._connection.disconnect_from_game(self._game_message_received)
