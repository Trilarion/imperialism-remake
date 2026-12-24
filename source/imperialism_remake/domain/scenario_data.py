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
The data of a scenario, without functions working on them. See scenario.Scenario for these.
"""

import dataclasses
import typing

from imperialism_remake.domain import enums
from imperialism_remake.domain.rules import ScenarioRules


@dataclasses.dataclass
class ScenarioData:
    """
    Has several dictionaries (properties, provinces, nations) and a list (map) defining everything.

    Notes:
    * See also enums.ScenarioProperty, enums.NationProperty, enums.ProvinceProperty
    * Each province has nation id stored.
    * Each nation has province ids stored.
    """

    #: keys of the maps
    RESOURCE: typing.ClassVar[str] = 'resource'
    TERRAIN: typing.ClassVar[str] = 'terrain'
    ROAD: typing.ClassVar[str] = 'road'
    STRUCTURE: typing.ClassVar[str] = 'structure'

    #: general properties by enums.ScenarioProperty
    properties: dict = dataclasses.field(default_factory=lambda: {enums.ScenarioProperty.RIVERS: []})
    #: properties (by enums.ProvinceProperty) of the provinces by their id
    provinces: dict = dataclasses.field(default_factory=dict)
    #: properties (by enums.NationProperty) of the nations by their id
    nations: dict = dataclasses.field(default_factory=dict)
    #: the maps by their key; terrain and resource are linear lists, the map size is a scenario property
    maps: dict = dataclasses.field(default_factory=dict)
    #: the rules, None until they are set
    rules: ScenarioRules | None = None
