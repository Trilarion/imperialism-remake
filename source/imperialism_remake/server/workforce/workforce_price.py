"""
Provide workforce price functionality.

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
from imperialism_remake.server.models.materials import Materials
from imperialism_remake.server.models.raw_resource_type import RawResourceType
from imperialism_remake.server.models.workforce import Workforce
from imperialism_remake.server.models.workforce_type import WorkforceType


class WorkforcePrice:
    """
    Represent workforce price.
    """
    @staticmethod
    def get_price(workforce: Workforce) -> {}:
        """
        Return price.

        Args:
            workforce: Value used for workforce.

        Returns:
            Result produced by this operation.
        """
        if workforce.get_type() == WorkforceType.PROSPECTOR:
            return {RawResourceType: {RawResourceType.MONEY: 500}, Materials: {Materials.PAPER: 2}}
        elif workforce.get_type() == WorkforceType.ENGINEER:
            return {RawResourceType: {RawResourceType.MONEY: 500}, Materials: {Materials.PAPER: 2}}
        elif workforce.get_type() == WorkforceType.FORESTER:
            return {RawResourceType: {RawResourceType.MONEY: 500}, Materials: {Materials.PAPER: 2}}
        elif workforce.get_type() == WorkforceType.FARMER:
            return {RawResourceType: {RawResourceType.MONEY: 500}, Materials: {Materials.PAPER: 2}}
        elif workforce.get_type() == WorkforceType.MINER:
            return {RawResourceType: {RawResourceType.MONEY: 500}, Materials: {Materials.PAPER: 2}}
        elif workforce.get_type() == WorkforceType.RANCHER:
            return {RawResourceType: {RawResourceType.MONEY: 500}, Materials: {Materials.PAPER: 2}}
