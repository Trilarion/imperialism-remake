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
Provide workforce factory functionality.
"""

from imperialism_remake.domain.enums import WorkforceType
from imperialism_remake.domain.orders import TurnPlanned
from imperialism_remake.domain.scenario import Scenario
from imperialism_remake.domain.workers.workforce_common import WorkforceCommon
from imperialism_remake.domain.workers.workforce_engineer import WorkforceEngineer
from imperialism_remake.domain.workers.workforce_improver import WorkforceImprover
from imperialism_remake.domain.workers.workforce_prospector import WorkforceProspector
from imperialism_remake.domain.workforce import Workforce

#: the class of every type of worker that exists in the game
_WORKFORCE_CLASSES: dict[WorkforceType, type[WorkforceCommon]] = {
    WorkforceType.PROSPECTOR: WorkforceProspector,
    WorkforceType.ENGINEER: WorkforceEngineer,
    WorkforceType.FORESTER: WorkforceImprover,
    WorkforceType.FARMER: WorkforceImprover,
    WorkforceType.MINER: WorkforceImprover,
    WorkforceType.RANCHER: WorkforceImprover,
}


class WorkforceFactory:
    """
    Represent workforce factory.
    """
    @staticmethod
    def create_new_workforce(server_scenario: Scenario, turn_planned: TurnPlanned,
                             workforce: Workforce) -> WorkforceCommon | None:
        """
        Create the object that knows what a worker may do.

        Args:
            server_scenario: The scenario.
            turn_planned: The orders of the nation.
            workforce: The worker.

        Returns:
            The object, None for a type of worker that does not exist in the game yet.
        """
        workforce_class = _WORKFORCE_CLASSES.get(workforce.get_type())
        return workforce_class(server_scenario, turn_planned, workforce) if workforce_class is not None else None
