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
Provide nation asset functionality.
"""

import uuid

from imperialism_remake.server.models.goods import Goods
from imperialism_remake.server.models.materials import Materials
from imperialism_remake.server.models.raw_resource_type import RawResourceType
from imperialism_remake.server.models.workforce import Workforce


class NationAsset:
    """
    Represent nation asset.
    """
    def __init__(self, nation_id: uuid) -> None:
        """
        Initialize the instance.

        Args:
            nation_id: Value used for nation id.
        """
        self._nation_id = nation_id

        self._workforces = {}
        self._raw_resources = {}
        self._materials = {}
        self._goods = {}

        # all amounts start at zero, so that every type is present; starting amounts are not part of this class
        for raw_resource in RawResourceType:
            self._raw_resources[raw_resource] = 0
        for material in Materials:
            self._materials[material] = 0
        for good in Goods:
            self._goods[good] = 0

        # this is coordinates for each of resources/workforces
        self.asset_locations = {}

    def get_nation_id(self) -> uuid:
        """
        Return nation id.

        Returns:
            Result produced by this operation.
        """
        return self._nation_id

    def add_or_update_workforce(self, workforce: Workforce) -> None:
        """
        Add or update workforce.

        Args:
            workforce: Value used for workforce.
        """
        self._workforces[workforce.get_id()] = workforce

        row, column = workforce.get_current_position()
        if row not in self.asset_locations:
            self.asset_locations[row] = {}
        self.asset_locations[row][column] = workforce

    def delete_workforce(self, workforce: Workforce) -> None:
        """
        Delete workforce.

        Args:
            workforce: Value used for workforce.
        """
        if workforce.get_id() in self._workforces:
            del self._workforces[workforce.get_id()]

    def get_raw_resources(self) -> {}:
        """
        Return raw resources.

        Returns:
            Result produced by this operation.
        """
        return self._raw_resources

    def get_materials(self) -> {}:
        """
        Return materials.

        Returns:
            Result produced by this operation.
        """
        return self._materials

    def get_goods(self) -> {}:
        """
        Return goods.

        Returns:
            Result produced by this operation.
        """
        return self._goods

    def get_workforces(self) -> {}:
        """
        Return workforces.

        Returns:
            Result produced by this operation.
        """
        return self._workforces
