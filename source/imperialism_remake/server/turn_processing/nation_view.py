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
What a nation may know about a game.
"""

import copy

from imperialism_remake.domain import enums
from imperialism_remake.domain.scenario import Scenario
from imperialism_remake.domain.scenario_data import ScenarioData


def get_scenario_base_for_nation(scenario: Scenario, nation_id: int) -> ScenarioData:
    """
    Copy the data of a scenario without the secrets of the other nations and without hidden resources.

    Args:
        scenario: The scenario of the game, it is not changed.
        nation_id: The nation.

    Returns:
        The data for the player of the nation.
    """
    scenario_base = copy.deepcopy(scenario.get_scenario_base())
    # other nations' assets and prospector results are secret
    for key, nation in scenario_base.nations.items():
        if key != nation_id:
            nation.pop(enums.NationProperty.ASSETS, None)
            nation.pop(enums.NationProperty.PROSPECTOR_RESOURCE_STATE, None)

    # make prospector resources invisible on map for a client
    invisible = {setting.id.value: setting.invisible for setting in scenario.rules.terrain_resources_settings}
    resources = scenario_base.maps[ScenarioData.RESOURCE]
    for i, terrain_resource in enumerate(resources):
        if terrain_resource != 0 and invisible[terrain_resource]:
            resources[i] = 0
    return scenario_base
