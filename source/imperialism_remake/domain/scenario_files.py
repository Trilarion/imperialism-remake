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
Reads scenarios and saved games from files and writes them.
"""

import logging
import zipfile
import zlib

from imperialism_remake.domain import enums
from imperialism_remake.domain.scenario import Scenario
from imperialism_remake.domain.scenario_archive import ScenarioArchive
from imperialism_remake.domain.scenario_data import ScenarioData

logger: logging.Logger = logging.getLogger(__name__)

#: errors of an unknown scenario id, a file that cannot be read or written or is not a valid scenario archive
SCENARIO_ERRORS = (ValueError, KeyError, IndexError, OSError, zipfile.BadZipFile, zlib.error)


def load_scenario(file_path: str, rules_folder: str) -> Scenario:
    """
    Read a scenario or saved game and the rules it names.

    Args:
        file_path: The scenario file.
        rules_folder: Folder with the rulesets.

    Returns:
        The scenario.

    Raises:
        SCENARIO_ERRORS: If the file cannot be read, is not a valid and consistent scenario archive or
            names no rules.
    """
    logger.debug('load_scenario file_path:%s', file_path)

    archive = ScenarioArchive.read(file_path)
    archive.check_consistency()
    properties, maps, provinces, nations = archive.to_runtime()
    maps.setdefault(ScenarioData.ROAD, [])
    maps.setdefault(ScenarioData.STRUCTURE, {})
    scenario = Scenario(ScenarioData(properties=properties, maps=maps, provinces=provinces, nations=nations))
    # files saved after their player nation was removed can still name it
    scenario.forget_unknown_player_nation()

    # read rule file
    if enums.ScenarioProperty.RULES not in properties:
        raise ValueError('The scenario {!r} names no rules.'.format(file_path))
    scenario.load_rules(rules_folder)
    return scenario


def save_scenario(scenario: Scenario, file_path: str) -> None:
    """
    Write a scenario or saved game. If that fails, an existing file is not changed.

    Args:
        scenario: The scenario.
        file_path: The file.

    Raises:
        ValueError: If a nation has no capital or its capital has no town.
        OSError: If the file cannot be written.
    """
    logger.debug('save_scenario file_path:%s', file_path)

    scenario.check_capitals()
    to_archive(scenario).write(file_path)


def to_archive(scenario: Scenario) -> ScenarioArchive:
    """
    Convert a scenario to the content of a scenario file. The rules are not part of it.

    Args:
        scenario: The scenario.

    Returns:
        The content, independent of later changes of the scenario.
    """
    data = scenario.get_scenario_base()
    return ScenarioArchive.from_runtime(data.properties, data.maps, data.provinces, data.nations)
