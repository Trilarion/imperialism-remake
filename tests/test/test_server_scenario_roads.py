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
Tests road sections of a server scenario.
"""

import os

import pytest

from imperialism_remake.base import constants
from imperialism_remake.server.models.server_scenario_base import ServerScenarioBase
from imperialism_remake.server.server_scenario import ServerScenario
from imperialism_remake.server.turn_processing.resource_calculator import ResourceCalculator


@pytest.fixture
def server_scenario() -> ServerScenario:
    """
    An empty 10 x 10 scenario.
    """
    server_scenario = ServerScenario(ServerScenarioBase())
    server_scenario.create_empty_map(10, 10)
    return server_scenario


def test_roads_are_stored_as_tuples(server_scenario) -> None:
    """
    Lists (as the editor passes them) and tuples (as the turn processing passes them) are stored alike.
    """
    server_scenario.add_road([1, 2], [1, 3])
    server_scenario.add_road((2, 2), (1, 2))

    assert server_scenario.get_roads() == [((1, 2), (1, 3)), ((2, 2), (1, 2))]


def test_duplicate_road_is_skipped_in_both_directions(server_scenario) -> None:
    """
    A section that exists already, in either direction and as list or tuple, is not added again.
    """
    server_scenario.add_road((1, 2), (1, 3))
    server_scenario.add_road([1, 2], [1, 3])
    server_scenario.add_road([1, 3], [1, 2])

    assert server_scenario.get_roads() == [((1, 2), (1, 3))]


def test_remove_road_in_both_directions(server_scenario) -> None:
    """
    A section is removed whichever direction is given, and only once.
    """
    server_scenario.add_road((1, 2), (1, 3))
    server_scenario.add_road((1, 3), (2, 3))

    assert server_scenario.remove_road([1, 3], [1, 2])
    assert not server_scenario.remove_road((1, 2), (1, 3))
    assert server_scenario.get_roads() == [((1, 3), (2, 3))]


def test_is_on_road(server_scenario) -> None:
    """
    Both ends of a section are on the road, other tiles are not.
    """
    server_scenario.add_road([1, 2], [1, 3])

    assert server_scenario.is_on_road(1, 2)
    assert server_scenario.is_on_road(1, 3)
    assert not server_scenario.is_on_road(2, 1)


def test_resource_calculation_with_editor_roads() -> None:
    """
    Roads added like the editor does (lists) can be used by the resource calculation, which uses tiles as keys.
    """
    server_scenario = ServerScenario.from_file(os.path.join(constants.SCENARIO_FOLDER, 'test01.scenario'))
    nation = server_scenario[constants.ScenarioProperty.PLAYER_NATION]
    column, row = server_scenario.get_capital_position(nation)
    server_scenario.add_road([row, column], [row, column + 1])

    calculator = ResourceCalculator(server_scenario, nation, server_scenario.get_roads(),
                                    server_scenario.get_structures())
    calculator.calculate()
