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


def default_province_name(province_id: int) -> str:
    """
    Return the name of a province that was not named.

    Args:
        province_id: Id of the province.

    Returns:
        The name.
    """
    return 'Province {}'.format(province_id)


@dataclasses.dataclass(slots=True)
class Province:
    """
    A province. Scenario changes what also concerns nations or other provinces, for example the nation and the tiles.
    """

    name: str
    #: the tiles [column, row]
    tiles: list[list[int]] = dataclasses.field(default_factory=list)
    #: id of the nation that owns the province, None if it belongs to no nation
    nation: int | None = None
    #: tile [column, row] of the town, None if the province has no town
    town_location: list[int] | None = None


@dataclasses.dataclass
class ScenarioData:
    """
    Has several dictionaries (properties, provinces, nations) and a list (map) defining everything.

    Notes:
    * See also enums.ScenarioProperty, enums.NationProperty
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
    #: the provinces by their id
    provinces: dict[int, Province] = dataclasses.field(default_factory=dict)
    #: properties (by enums.NationProperty) of the nations by their id
    nations: dict = dataclasses.field(default_factory=dict)
    #: the maps by their key; terrain and resource are linear lists, the map size is a scenario property
    maps: dict = dataclasses.field(default_factory=dict)
    #: the rules, None until they are set
    rules: ScenarioRules | None = None
