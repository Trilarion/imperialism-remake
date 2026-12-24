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
Gives the nations their first workers when a game starts.
"""

import collections
import logging
import uuid

from imperialism_remake.domain import enums
from imperialism_remake.domain.scenario import Scenario
from imperialism_remake.domain.workforce import Workforce

logger: logging.Logger = logging.getLogger(__name__)


def place_starting_workforces(scenario: Scenario) -> None:
    """
    Give every nation without workers the starting workers of the rules. They are placed on the land tiles of the
    nation next to the town of its capital. This is done only once per game, so nations that lost all their workers
    do not get new ones when a saved game is loaded. All nations need a capital with a town (see
    Scenario.check_capitals).

    Args:
        scenario: The scenario of the game.
    """
    properties = scenario.get_scenario_base().properties
    if properties.get(enums.ScenarioProperty.STARTING_WORKFORCES_PLACED):
        return
    properties[enums.ScenarioProperty.STARTING_WORKFORCES_PLACED] = True

    workforce_types = scenario.rules.starting_workforces
    for nation in scenario.nations():
        asset = scenario.get_nation_asset(nation)
        if asset.get_workforces():
            continue
        tiles = _land_tiles_near_capital(scenario, nation, len(workforce_types))
        if len(tiles) < len(workforce_types):
            logger.warning('nation %s has land for only %s of %s starting workers', nation, len(tiles),
                           len(workforce_types))
        for workforce_type, (column, row) in zip(workforce_types, tiles):
            asset.add_or_update_workforce(Workforce(uuid.uuid4(), row, column, nation, workforce_type))


def _land_tiles_near_capital(scenario: Scenario, nation: int, count: int) -> list[tuple[int, int]]:
    """
    Find the land tiles of a nation that are closest to the town of its capital, without the tile of the town.
    Distances are measured across sea and other nations too, so land on other islands is found.

    Args:
        scenario: The scenario of the game.
        nation: The nation, it needs a capital with a town.
        count: The maximal number of tiles.

    Returns:
        Up to count tiles (column, row), the closest first.
    """
    own_tiles = scenario.tiles_of_nation(nation)
    town = tuple(scenario.town_location(scenario.nation_property(nation, enums.NationProperty.CAPITAL_PROVINCE)))

    found = []
    seen = {town}
    to_visit = collections.deque([town])
    while to_visit and len(found) < count:
        for neighbor in map(tuple, scenario.neighbored_tiles(*to_visit.popleft())):
            if neighbor not in seen:
                seen.add(neighbor)
                to_visit.append(neighbor)
                if neighbor in own_tiles and scenario.is_land_at(*neighbor):
                    found.append(neighbor)
    return found[:count]
