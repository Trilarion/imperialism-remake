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
The orders of a nation for a turn and the result of processing it.
"""

from imperialism_remake.domain.workforce import Workforce


class TurnPlanned:
    """
    Represent turn planned.
    """
    def __init__(self, nation) -> None:
        """
        Initialize the instance.

        Args:
            nation: Value used for nation.
        """
        self._workforces = {}
        self._nation = nation

    def add_workforce(self, workforce: Workforce) -> None:
        """
        Add workforce.

        Args:
            workforce: Value used for workforce.
        """
        self._workforces[workforce.get_id()] = workforce

    def remove_workforce(self, workforce: Workforce) -> None:
        """
        Remove workforce.

        Args:
            workforce: Value used for workforce.
        """
        del self._workforces[workforce.get_id()]

    def get_workforces(self) -> {}:
        """
        Return workforces.

        Returns:
            Result produced by this operation.
        """
        return self._workforces

    def get_nation(self):
        """
        Return nation.

        Returns:
            Result produced by this operation.
        """
        return self._nation


class TurnResult:
    """
    Represent turn result.
    """
    def __init__(self, server_scenario_base) -> None:
        """
        Initialize the instance.

        Args:
            server_scenario_base: Value used for server scenario base.
        """
        self._server_scenario_base = server_scenario_base

    def get_server_scenario_base(self) -> {}:
        """
        Return server scenario base.

        Returns:
            Result produced by this operation.
        """
        return self._server_scenario_base
