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
GUI and internal working of the scenario editor. This is also partly of the client but since the client should not
know anything about the scenario, we put it in the server module.
"""

import logging

from imperialism_remake.client.map.generic_scenario import GenericScenario
from imperialism_remake.config import paths
from imperialism_remake.domain import enums, scenario_files
from imperialism_remake.domain.scenario import Scenario
from imperialism_remake.domain.scenario_archive import ScenarioArchive
from imperialism_remake.domain.scenario_data import ScenarioData

logger: logging.Logger = logging.getLogger(__name__)


class EditorScenario(GenericScenario):
    """
    Wrap around the Scenario file to get notified of recreations
    """

    def __init__(self) -> None:
        """
        Initialize the instance.
        """
        super().__init__()

        self.server_scenario = None
        # content when the scenario was loaded, created or saved last
        self._unchanged_content = None

    def load(self, file_name) -> None:
        """
        Load a scenario. If that fails, the current scenario is kept.

        Args:
            file_name: Value used for file name.

        Raises:
            SCENARIO_ERRORS: If the file cannot be read or is not a valid scenario.
        """
        logger.debug('load file_name:%s', file_name)

        self.server_scenario = scenario_files.load_scenario(file_name, paths.SCENARIO_RULESET_FOLDER)
        self._unchanged_content = self._content()

        self._init()

    def save(self, file_name) -> None:
        """
        Args:
            file_name: Value used for file name.

        Raises:
            ValueError: If there is no scenario yet or a nation has no capital with a town.
        """
        logger.debug('save file_name:%s', file_name)

        if self.server_scenario is None:
            raise ValueError('There is no scenario to save.')
        scenario_files.save_scenario(self.server_scenario, file_name)
        self._unchanged_content = self._content()

    def has_unsaved_changes(self) -> bool:
        """
        Compare the scenario with its state after it was loaded, created or saved last.

        Returns:
            Whether changes would be lost without saving. An unchanged new scenario has none.
        """
        return self.server_scenario is not None and self._content() != self._unchanged_content

    def _content(self) -> ScenarioArchive:
        """
        Return everything of the scenario that would be saved.

        Returns:
            The content, independent of later changes of the scenario.
        """
        # reading the assets of a nation adds empty ones if absent, which is no change of the user
        for nation in self.server_scenario.nations():
            self.server_scenario.get_nation_asset(nation)
        return scenario_files.to_archive(self.server_scenario)

    def create(self, properties) -> None:
        """
        Create new scenario (from the create new scenario dialog).

        Args:
            properties: Value used for properties.
        """
        logger.debug('create properties:%s', properties)

        self.server_scenario = Scenario(ScenarioData())
        self.server_scenario[enums.ScenarioProperty.TITLE] = properties[
            enums.ScenarioProperty.TITLE]
        self.server_scenario.create_empty_map(properties[enums.ScenarioProperty.MAP_COLUMNS],
                                              properties[enums.ScenarioProperty.MAP_ROWS])

        # standard rules
        self.server_scenario[enums.ScenarioProperty.RULES] = 'standard.rules'
        self.server_scenario.load_rules(paths.SCENARIO_RULESET_FOLDER)
        self._unchanged_content = self._content()

        self._init()
