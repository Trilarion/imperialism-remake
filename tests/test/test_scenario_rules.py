"""

Tests standard scenario rule validation and runtime conversion.

Copyright (c) 2026 The Imperialism Remake team
"""

import pytest
import pydantic

from imperialism_remake.base import constants
from imperialism_remake.lib import utils
from imperialism_remake.server.models.goods import Goods
from imperialism_remake.server.models.raw_resource_type import RawResourceType
from imperialism_remake.server.models.scenario_rules import ScenarioRules
from imperialism_remake.server.models.terrain_resource_type import TerrainResourceType
from imperialism_remake.server.models.terrain_type import TerrainType


def test_standard_rules_validate_and_preserve_runtime_keys() -> None:
    """
    Convert JSON rule records into the keys expected by gameplay.
    """
    runtime_rules = ScenarioRules.from_file(
        constants.SCENARIO_RULESET_STANDARD_FILE
    ).to_runtime_data()

    assert runtime_rules['terrain_settings'][TerrainType.SEA.value]['name'] == 'Sea'
    assert runtime_rules['workforce_settings'][0]['name'] == 'Engineer'
    assert runtime_rules['goods_settings'][Goods.ARMAMENTS]['name'] == 'Armaments'
    assert (
        runtime_rules['terrain_resources_settings'][TerrainResourceType.HORSE.value]['raw_resource_type']
        == RawResourceType.MEAT
    )


def test_invalid_rule_enum_id_is_rejected() -> None:
    """
    Reject rule records whose IDs are not members of the declared enums.
    """
    rules_data = utils.read_as_json(constants.SCENARIO_RULESET_STANDARD_FILE)
    rules_data['goods_settings'][0]['id'] = 999

    with pytest.raises(pydantic.ValidationError):
        ScenarioRules.model_validate(rules_data)
