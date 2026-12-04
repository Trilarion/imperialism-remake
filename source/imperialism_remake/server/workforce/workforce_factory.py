"""
Provide workforce factory functionality.

Copyright (c) 2026 The Imperialism Remake team
"""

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

from imperialism_remake.server.models.turn_planned import TurnPlanned
from imperialism_remake.server.models.workforce import Workforce
from imperialism_remake.server.models.workforce_type import WorkforceType
from imperialism_remake.server.server_scenario import ServerScenario
from imperialism_remake.server.workforce.workforce_common import WorkforceCommon
from imperialism_remake.server.workforce.workforce_engineer import WorkforceEngineer
from imperialism_remake.server.workforce.workforce_farmer import WorkforceFarmer
from imperialism_remake.server.workforce.workforce_forester import WorkforceForester
from imperialism_remake.server.workforce.workforce_miner import WorkforceMiner
from imperialism_remake.server.workforce.workforce_prospector import WorkforceProspector
from imperialism_remake.server.workforce.workforce_rancher import WorkforceRancher


class WorkforceFactory:
    """
    Represent workforce factory.
    """
    @staticmethod
    def create_new_workforce(server_scenario: ServerScenario, turn_planned: TurnPlanned,
                             workforce: Workforce) -> WorkforceCommon:
        """
        Create new workforce.

        Args:
            server_scenario: Value used for server scenario.
            turn_planned: Value used for turn planned.
            workforce: Value used for workforce.

        Returns:
            Result produced by this operation.
        """
        if workforce.get_type() == WorkforceType.PROSPECTOR:
            return WorkforceProspector(server_scenario, turn_planned, workforce)
        elif workforce.get_type() == WorkforceType.ENGINEER:
            return WorkforceEngineer(server_scenario, turn_planned, workforce)
        elif workforce.get_type() == WorkforceType.FORESTER:
            return WorkforceForester(server_scenario, turn_planned, workforce)
        elif workforce.get_type() == WorkforceType.FARMER:
            return WorkforceFarmer(server_scenario, turn_planned, workforce)
        elif workforce.get_type() == WorkforceType.MINER:
            return WorkforceMiner(server_scenario, turn_planned, workforce)
        elif workforce.get_type() == WorkforceType.RANCHER:
            return WorkforceRancher(server_scenario, turn_planned, workforce)
