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
Defines a scenario, can be loaded and saved. Should only be known to the server, never to the client (which is a
thin client).
"""

from imperialism_remake.base import constants
from imperialism_remake.server.models.scenario_rules import ScenarioRules
from imperialism_remake.server.models.technology_type import TechnologyType


class ServerScenarioBase:
    """
    Has several dictionaries (properties, provinces, nations) and a list (map) defining everything.

    * _properties is a dictionary with keys from constants.ScenarioProperties
    * _provinces is a dictionary with
    * _nations is a
    * _maps is a dictionary of different maps (terrain, resource)
      each map is a linear list, the map size is a scenario property
    * _rules are the rules (ScenarioRules), None until they are set

    Notes:
    * See also constants.ScenarioProperties, constants.NationProperties, constants.ProvinceProperties
    * Each province has nation id stored.
    * Each nation has province ids stored.
    """

    RESOURCE = 'resource'
    TERRAIN = 'terrain'
    ROAD = 'road'
    STRUCTURE = 'structure'

    def __init__(self) -> None:
        """
        Start with a clean state.
        """
        self._properties = {constants.ScenarioProperty.RIVERS: []}
        self._provinces = {}
        self._nations = {}
        self._maps = {}
        self._rules = None

        self._available_technologies = set()

        # TODO read technologies from scenario/properties/rules...
        self._available_technologies.add(TechnologyType.ROAD_THROUGH_HILLS)
        self._available_technologies.add(TechnologyType.ROAD_THROUGH_PLAINS)
        self._available_technologies.add(TechnologyType.PROSPECTOR_WORK_HILLS)
        self._available_technologies.add(TechnologyType.PROSPECTOR_WORK_MOUNTAIN)
        self._available_technologies.add(TechnologyType.FARMER_ORCHARD_LEVEL1)
        self._available_technologies.add(TechnologyType.FARMER_GRAIN_LEVEL1)
        self._available_technologies.add(TechnologyType.FORESTER_FOREST_LEVEL1)
        self._available_technologies.add(TechnologyType.RANCHER_WOOL_LEVEL1)
        self._available_technologies.add(TechnologyType.RANCHER_LIVESTOCK_LEVEL1)
        self._available_technologies.add(TechnologyType.MINER_MINE_LEVEL1)

    @property
    def available_technologies(self):
        """
        Perform the available technologies operation.

        Returns:
            Result produced by this operation.
        """
        return self._available_technologies

    @property
    def maps(self):
        """
        Perform the maps operation.

        Returns:
            Result produced by this operation.
        """
        return self._maps

    @maps.setter
    def maps(self, maps) -> None:
        """
        Perform the maps operation.

        Args:
            maps: Value used for maps.
        """
        self._maps = maps

    @property
    def properties(self):
        """
        Perform the properties operation.

        Returns:
            Result produced by this operation.
        """
        return self._properties

    @properties.setter
    def properties(self, properties) -> None:
        """
        Perform the properties operation.

        Args:
            properties: Value used for properties.
        """
        self._properties = properties

    @property
    def provinces(self):
        """
        Perform the provinces operation.

        Returns:
            Result produced by this operation.
        """
        return self._provinces

    @provinces.setter
    def provinces(self, provinces) -> None:
        """
        Perform the provinces operation.

        Args:
            provinces: Value used for provinces.
        """
        self._provinces = provinces

    @property
    def nations(self):
        """
        Perform the nations operation.

        Returns:
            Result produced by this operation.
        """
        return self._nations

    @nations.setter
    def nations(self, nations) -> None:
        """
        Perform the nations operation.

        Args:
            nations: Value used for nations.
        """
        self._nations = nations

    @property
    def rules(self) -> ScenarioRules | None:
        """
        Return the rules.

        Returns:
            The rules, None if they have not been set.
        """
        return self._rules

    @rules.setter
    def rules(self, rules: ScenarioRules) -> None:
        """
        Set the rules.

        Args:
            rules: The rules.
        """
        self._rules = rules
