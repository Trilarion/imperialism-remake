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
Tests the content models of the network messages.
"""

import json
import os
import pathlib
import re
import uuid

import pydantic
import pytest

from imperialism_remake.base import constants
from imperialism_remake.config import paths
from imperialism_remake.server import messages
from imperialism_remake.server.models import scenario_archive
from imperialism_remake.server.models.prospector_resource_state import ProspectorResourceState
from imperialism_remake.server.models.turn_planned import TurnPlanned
from imperialism_remake.server.models.workforce import Workforce
from imperialism_remake.server.models.workforce_action import WorkforceAction
from imperialism_remake.server.models.workforce_type import WorkforceType
from imperialism_remake.server.server_scenario import ServerScenario

SAVED_GAME = os.path.join(paths.SCENARIO_FOLDER, 'test01.scenario')
_PACKAGE = pathlib.Path(messages.__file__).parent.parent
_SEND = re.compile(r'\.send\(\s*[\w.]+,\s*constants\.M\.(\w+)')


def _sent_actions(package: str) -> set[constants.M]:
    """
    The actions named in send calls in the modules of a package.
    """
    return {constants.M[name] for path in (_PACKAGE / package).rglob('*.py')
            for name in _SEND.findall(path.read_text(encoding='utf-8'))}


def _over_the_wire(content: messages.Content) -> messages.Content:
    """
    Send a content through JSON as the network does and validate it again.
    """
    return type(content).model_validate(json.loads(json.dumps(content.model_dump(mode='json'))))


def _archive(scenario_base) -> scenario_archive.ScenarioArchive:
    """
    The archive records of a runtime scenario, for comparisons.
    """
    return scenario_archive.ScenarioArchive.from_runtime(scenario_base.properties, scenario_base.maps,
                                                         scenario_base.provinces, scenario_base.nations)


@pytest.mark.parametrize('package, registry', [('client', messages.TO_SERVER), ('server', messages.TO_CLIENT)])
def test_every_sent_action_has_a_content_model(package, registry) -> None:
    """
    Clients send only actions the server accepts and the other way round.
    """
    sent = _sent_actions(package)
    assert sent
    assert sent <= set(registry)


@pytest.mark.parametrize('content', [
    messages.ClientName(name='Bob'),
    messages.ChatLog(messages=['12:00:00: Bob - Hello']),
    messages.ScenarioList(scenarios=[messages.ScenarioEntry(title='Europe 1814', scenario='Europe1814.scenario')]),
    messages.ScenarioPreview(file_name='saved.scenario', title='A', description='', map_columns=2, map_rows=1,
                             nations=[messages.PreviewNation(id=0, name='N', color='#000000', description='')],
                             map=[0, -1]),
    messages.GameLoadRequest(file_name='saved.scenario'),
    messages.GameLoadRequest(scenario='a.scenario', nation=2),
    messages.ScenarioPreviewRequest(file_name='saved.scenario'),
    messages.ScenarioPreviewRefused(file_name='saved.scenario'),
    messages.GameLoadRefused(scenario='a.scenario'),
    messages.GameSaveResponse(file_name='saved.scenario'),
    messages.GameSaveRefused(file_name='saved.scenario'),
    messages.MonitorUpdate(number_connected_clients=1),
])
def test_content_survives_json(content) -> None:
    """
    Contents arrive unchanged after the trip through JSON.
    """
    assert _over_the_wire(content) == content


@pytest.mark.parametrize('model', [messages.ScenarioPreviewRequest, messages.GameLoadRequest])
@pytest.mark.parametrize('values', [{}, {'scenario': 'a.scenario', 'file_name': 'saved.scenario'}])
def test_request_needs_one_source(model, values) -> None:
    """
    Preview and load requests name either a scenario of the lobby or a saved game.
    """
    with pytest.raises(pydantic.ValidationError):
        model.model_validate(values)


def test_content_types_are_not_coerced() -> None:
    """
    A name must be a string, numbers are not converted.
    """
    with pytest.raises(pydantic.ValidationError):
        messages.ClientName.model_validate({'name': 42})


def test_scenario_state_transfer() -> None:
    """
    The scenario for a nation, with rules, arrives unchanged after the trip through JSON.
    """
    server_scenario = ServerScenario.from_file(SAVED_GAME)
    nation = server_scenario[constants.ScenarioProperty.PLAYER_NATION]
    scenario_base = server_scenario.get_scenario_base_for_nation(nation)

    received = _over_the_wire(messages.ScenarioState.from_scenario_base(scenario_base)).to_scenario_base()

    assert _archive(received) == _archive(scenario_base)
    assert received.rules == scenario_base.rules


def test_scenario_for_nation_hides_other_nations() -> None:
    """
    A nation sees its own assets and prospector results only.
    """
    server_scenario = ServerScenario.from_file(SAVED_GAME)
    own, other = list(server_scenario.nations())[:2]
    for nation in (own, other):
        server_scenario.set_nation_prospector_resource_state(nation, 1, 2, 3, ProspectorResourceState.REVEALED)

    nations = server_scenario.get_scenario_base_for_nation(own).nations

    assert constants.NationProperty.PROSPECTOR_RESOURCE_STATE in nations[own]
    assert constants.NationProperty.ASSETS not in nations[other]
    assert constants.NationProperty.PROSPECTOR_RESOURCE_STATE not in nations[other]


def test_turn_planned_transfer() -> None:
    """
    Planned workforce actions arrive unchanged after the trip through JSON.
    """
    workforce = Workforce(uuid.uuid4(), 3, 4, 5, WorkforceType.ENGINEER)
    workforce.plan_action(3, 5, WorkforceAction.MOVE)
    turn_planned = TurnPlanned(5)
    turn_planned.add_workforce(workforce)

    received = _over_the_wire(messages.TurnPlannedContent.from_runtime(turn_planned)).to_runtime(5)

    assert received.get_nation() == 5
    [received_workforce] = received.get_workforces().values()
    assert received_workforce.get_id() == workforce.get_id()
    assert received_workforce.get_current_position() == (3, 4)
    assert received_workforce.get_new_position() == (3, 5)
    assert received_workforce.get_action() == WorkforceAction.MOVE
    assert received_workforce.get_nation() == 5
