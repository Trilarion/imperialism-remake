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
Provide workforce price functionality.
"""

from imperialism_remake.domain.enums import Materials, RawResourceType, WorkforceType
from imperialism_remake.domain.workforce import Workforce

_PRICE = {RawResourceType: {RawResourceType.MONEY: 500}, Materials: {Materials.PAPER: 2}}

#: the price of every type of worker that exists in the game
_PRICES: dict[WorkforceType, dict] = {
    WorkforceType.PROSPECTOR: _PRICE,
    WorkforceType.ENGINEER: _PRICE,
    WorkforceType.FORESTER: _PRICE,
    WorkforceType.FARMER: _PRICE,
    WorkforceType.MINER: _PRICE,
    WorkforceType.RANCHER: _PRICE,
}


class WorkforcePrice:
    """
    Represent workforce price.
    """
    @staticmethod
    def get_price(workforce: Workforce) -> dict | None:
        """
        Return the price of a worker.

        Args:
            workforce: The worker.

        Returns:
            Amounts by kind for RawResourceType and Materials, not to be changed. None for a type of worker that does
            not exist in the game yet.
        """
        return _PRICES.get(workforce.get_type())
