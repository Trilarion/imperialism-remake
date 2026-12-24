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
Tests that the converter for old scenario files finds the classes the files name.
"""

import importlib.util
import pathlib
import pickle

import pytest

from imperialism_remake.domain import enums
from imperialism_remake.domain.nation_asset import NationAsset
from imperialism_remake.domain.scenario_data import Province, River, ScenarioMaps, ScenarioProperties

TOOL = pathlib.Path(__file__).resolve().parents[2] / 'tools' / 'convert_pickled_scenarios.py'


@pytest.fixture
def converter():
    """
    The tool as a module, it is not part of a package.
    """
    spec = importlib.util.spec_from_file_location(TOOL.stem, TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _pickled_enum_member(module: str, name: str, value: int) -> bytes:
    """
    Pickle an enum member as it was done when the enum was in another module.
    """
    return 'c{}\n{}\n(I{}\ntR.'.format(module, name, value).encode('ascii')


@pytest.mark.parametrize('module, member', [
    ('imperialism_remake.base.constants', enums.TerrainType.HILLS),
    ('imperialism_remake.server.models.structure_type', enums.StructureType.MINE),
])
def test_classes_are_found_at_their_former_location(converter, module, member) -> None:
    """
    The converter reads files that name the modules of earlier versions.
    """
    assert converter._unpickle(_pickled_enum_member(module, type(member).__name__, member.value)) is member


def test_former_enums_are_found(converter) -> None:
    """
    The converter knows the keys of properties, provinces and nations, which the game does not have anymore.
    """
    for name, value, member in (('ScenarioProperty', 6, converter.ScenarioProperty.RULES),
                                ('ProvinceProperty', 4, converter.ProvinceProperty.TOWN_LOCATION),
                                ('NationProperty', 7, converter.NationProperty.PROSPECTOR_RESOURCE_STATE)):
        pickled = _pickled_enum_member('imperialism_remake.base.constants', name, value)
        assert converter._unpickle(pickled) is member


def test_properties_are_converted(converter) -> None:
    """
    A dictionary becomes the general properties, absent ones get their defaults.
    """
    keys = converter.ScenarioProperty

    properties = converter._convert_properties({keys.TITLE: 'Old', keys.RULES: 'standard.rules',
                                                  keys.RIVERS: [{'name': 'Rhine', 'tiles': [[1, 2]]}]})

    assert properties == ScenarioProperties(title='Old', rules_file='standard.rules', rivers=[River('Rhine', [[1, 2]])])


def test_maps_are_converted(converter) -> None:
    """
    The keys become attributes, roads and structures can be absent, unknown maps are an error.
    """
    road = ((0, 0), (0, 1))

    assert converter._convert_maps({'terrain': [1, 2], 'resource': [0, 3]}) == \
        ScenarioMaps([enums.TerrainType.PLAIN, enums.TerrainType.HILLS], [None, enums.TerrainResourceType.BUFFALO])
    assert converter._convert_maps({'terrain': [], 'resource': [], 'road': [road]}) == ScenarioMaps(roads=[road])
    with pytest.raises(ValueError, match='Unknown maps'):
        converter._convert_maps({'terrain': [], 'resource': [], 'height': []})
    with pytest.raises(ValueError, match='not a valid TerrainType'):
        converter._convert_maps({'terrain': [7], 'resource': [0]})
    with pytest.raises(ValueError, match='not a valid TerrainResourceType'):
        converter._convert_maps({'terrain': [0], 'resource': [13]})


def test_province_is_converted(converter) -> None:
    """
    A dictionary becomes a province, absent properties get their defaults, unknown keys are an error.
    """
    keys = converter.ProvinceProperty

    assert converter._convert_province(3, {keys.TILES: [[1, 2]], keys.NATION: None}) == \
        Province('Province 3', [[1, 2]])
    with pytest.raises(ValueError, match='Unknown keys'):
        converter._convert_province(3, {'tiles': []})


def test_nation_is_converted(converter) -> None:
    """
    A dictionary becomes a nation, absent properties get their defaults, assets belong to the nation.
    """
    keys = converter.NationProperty

    revealed = enums.ProspectorResourceState.REVEALED

    nation = converter._convert_nation(3, {keys.PROVINCES: [1], keys.ASSETS: NationAsset(3),
                                           keys.PROSPECTOR_RESOURCE_STATE: {5: {6: {9: revealed}}}})

    assert (nation.name, nation.provinces, nation.capital_province) == ('Nation 3', [1], None)
    assert nation.assets.get_nation_id() == 3
    assert nation.prospector_resource_state == {5: {6: {enums.TerrainResourceType.COAL: revealed}}}


def test_unknown_class_is_an_error(converter) -> None:
    """
    A class the game never had stops the conversion.
    """
    with pytest.raises(pickle.UnpicklingError, match='Unknown'):
        converter._unpickle(_pickled_enum_member('imperialism_remake.base.constants', 'Unknown', 1))
