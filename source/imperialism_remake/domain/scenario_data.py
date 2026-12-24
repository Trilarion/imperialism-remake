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

from imperialism_remake.domain import enums
from imperialism_remake.domain.nation_asset import NationAsset
from imperialism_remake.domain.rules import ScenarioRules
from imperialism_remake.domain.structure import Structure

#: color of nations without one, differs from the light gray background of the political maps
DEFAULT_NATION_COLOR = '#808080'

#: first and last year of a game in scenarios that do not define them
DEFAULT_GAME_YEAR_RANGE = (1814, 1914)


@dataclasses.dataclass(slots=True)
class River:
    """
    A river.
    """

    name: str
    #: the tiles [column, row] in the order in which the river flows through them, none if it was removed
    tiles: list[list[int]]


@dataclasses.dataclass(slots=True)
class ScenarioProperties:
    """
    The general properties of a scenario.
    """

    title: str | None = None
    description: str = ''
    #: size of the map, 0 before it is created
    map_columns: int = 0
    map_rows: int = 0
    rivers: list[River] = dataclasses.field(default_factory=list)
    #: file name of the ruleset, ScenarioData.rules are the rules themselves
    rules_file: str | None = None
    #: first and last year of a game
    game_year_range: tuple[int, int] = DEFAULT_GAME_YEAR_RANGE
    #: None if the player has not chosen a nation
    player_nation: int | None = None
    #: True once the server has placed the starting workers of the rules
    starting_workforces_placed: bool = False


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


def default_nation_name(nation_id: int) -> str:
    """
    Return the name of a nation that was not named.

    Args:
        nation_id: Id of the nation.

    Returns:
        The name.
    """
    return 'Nation {}'.format(nation_id)


@dataclasses.dataclass(slots=True)
class Nation:
    """
    A nation. Scenario changes what also concerns provinces or other nations, for example the list of provinces.
    """

    name: str
    color: str = DEFAULT_NATION_COLOR
    description: str = ''
    #: ids of the provinces
    provinces: list[int] = dataclasses.field(default_factory=list)
    #: id of the capital province, None if the nation has none
    capital_province: int | None = None
    #: None if there are none yet or they are not known, clients do not get those of other nations
    assets: NationAsset | None = None
    #: what the prospectors found: states by terrain resource by column by row, clients get only those of their nation
    prospector_resource_state: dict[int, dict[int, dict[enums.TerrainResourceType, enums.ProspectorResourceState]]] = \
        dataclasses.field(default_factory=dict)


@dataclasses.dataclass(slots=True)
class ScenarioMaps:
    """
    The maps of a scenario, empty before they are created. Their size is in ScenarioProperties.
    """

    #: one per tile, row by row
    terrain: list[enums.TerrainType] = dataclasses.field(default_factory=list)
    #: one per tile, row by row, None for tiles without a resource
    resource: list[enums.TerrainResourceType | None] = dataclasses.field(default_factory=list)
    #: road sections, each a pair of tiles (row, column)
    roads: list[tuple[tuple[int, int], tuple[int, int]]] = dataclasses.field(default_factory=list)
    #: structures by row and column
    structures: dict[int, dict[int, list[Structure]]] = dataclasses.field(default_factory=dict)


@dataclasses.dataclass
class ScenarioData:
    """
    Has the general properties, the provinces, the nations, the maps and the rules, which define everything.

    Notes:
    * Each province has nation id stored.
    * Each nation has province ids stored.
    """

    #: the general properties
    properties: ScenarioProperties = dataclasses.field(default_factory=ScenarioProperties)
    #: the provinces by their id
    provinces: dict[int, Province] = dataclasses.field(default_factory=dict)
    #: the nations by their id
    nations: dict[int, Nation] = dataclasses.field(default_factory=dict)
    #: the maps
    maps: ScenarioMaps = dataclasses.field(default_factory=ScenarioMaps)
    #: the rules, None until they are set
    rules: ScenarioRules | None = None
