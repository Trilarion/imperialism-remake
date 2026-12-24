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
The scenario of a running game as the server sent it. Loading and saving games is up to the server.
"""

import logging

from imperialism_remake.client.map.generic_scenario import GenericScenario
from imperialism_remake.domain.scenario import ServerScenario

logger: logging.Logger = logging.getLogger(__name__)


class GameScenario(GenericScenario):
    """
    Represent game scenario.
    """
    def init(self, server_base_scenario) -> None:
        """
        Perform the init operation.

        Args:
            server_base_scenario: Value used for server base scenario.
        """
        logger.debug("init")

        self.server_scenario = ServerScenario(server_base_scenario)

        self._init()
