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
Convert scenario files and saved games from the old pickle format to the JSON scenario archive format.

Set the input files and the output directory below and run the script. Only convert files you trust: reading a
pickle can execute arbitrary code that is stored in the file.

Objects pickled by older versions of the game are adapted: missing materials and goods are set to zero, a workforce
without a nation gets the nation of its owner, and a workforce without a planned position stays where it is. Data
that the current format cannot hold stops the conversion with an error.
"""

import enum
import io
import os
import pathlib
import pickle
import sys
import typing
import zipfile

# add source directory to path if needed
_SOURCE_DIRECTORY = os.path.realpath(os.path.join(os.path.abspath(os.path.dirname(__file__)), os.path.pardir, 'source'))
if _SOURCE_DIRECTORY not in sys.path:
    sys.path.insert(0, _SOURCE_DIRECTORY)

from imperialism_remake.domain import (  # noqa: E402
    enums,
    nation_asset,
    scenario_archive,
    scenario_data,
    structure,
    workforce as workforce_module,
)
from imperialism_remake.lib.common import auto_enum  # noqa: E402


@enum.unique
class ScenarioProperty(auto_enum.AutoNumberedEnum):
    """
    Keys of the dictionary with the general properties. The numbers are stored in the pickles.
    """
    TITLE = ()
    DESCRIPTION = ()
    MAP_COLUMNS = ()
    MAP_ROWS = ()
    RIVERS = ()
    RULES = ()
    GAME_YEAR_RANGE = ()
    PLAYER_NATION = ()
    STARTING_WORKFORCES_PLACED = ()


@enum.unique
class ProvinceProperty(auto_enum.AutoNumberedEnum):
    """
    Keys of the dictionaries that stood for provinces. The numbers are stored in the pickles.
    """
    TILES = ()
    NAME = ()
    NATION = ()
    TOWN_LOCATION = ()


@enum.unique
class NationProperty(auto_enum.AutoNumberedEnum):
    """
    Keys of the dictionaries that stood for nations. The numbers are stored in the pickles.
    """
    PROVINCES = ()
    COLOR = ()
    NAME = ()
    DESCRIPTION = ()
    CAPITAL_PROVINCE = ()
    ASSETS = ()
    PROSPECTOR_RESOURCE_STATE = ()


#: classes in pickles that the game does not have anymore
_FORMER_CLASSES = {former.__name__: former for former in (ScenarioProperty, ProvinceProperty, NationProperty)}


#: attributes of the maps by their keys in the pickles
_MAPS = {'terrain': 'terrain', 'resource': 'resource', 'road': 'roads', 'structure': 'structures'}


class _Unpickler(pickle.Unpickler):
    """
    Finds the classes of the game at their current location. Pickles name the module that contained a class when they
    were written, for example base.constants or server.models.structure, but the names of the classes did not change.
    """

    def find_class(self, module_name: str, global_name: str) -> typing.Any:
        """
        Return a class named in a pickle.

        Args:
            module_name: Module that contained the class.
            global_name: Name of the class.

        Returns:
            The class.

        Raises:
            pickle.UnpicklingError: If the game has no such class.
        """
        if module_name.split('.')[0] != 'imperialism_remake':
            return super().find_class(module_name, global_name)
        if global_name in _FORMER_CLASSES:
            return _FORMER_CLASSES[global_name]
        for module in (enums, nation_asset, structure, workforce_module):
            if hasattr(module, global_name):
                return getattr(module, global_name)
        raise pickle.UnpicklingError('unknown class {}.{}'.format(module_name, global_name))


def _unpickle(data: bytes) -> typing.Any:
    """
    Read a pickle written by any version of the game.

    Args:
        data: The pickled data, must be trusted.

    Returns:
        The unpickled object.
    """
    return _Unpickler(io.BytesIO(data)).load()


def _attributes(properties: dict, keys: type[enum.Enum]) -> dict[str, typing.Any]:
    """
    Convert a dictionary with enum keys to the attributes of the class that replaced it.

    Args:
        properties: The unpickled properties of a scenario, province or nation.
        keys: Enum of the allowed keys.

    Returns:
        Values by attribute name, without the absent ones.

    Raises:
        ValueError: If there is another key.
    """
    unknown = [key for key in properties if not isinstance(key, keys)]
    if unknown:
        raise ValueError('Unknown keys {}, expected {}.'.format(unknown, keys.__name__))
    return {key.name.lower(): value for key, value in properties.items() if value is not None}


def _convert_properties(legacy: dict) -> scenario_data.ScenarioProperties:
    """
    Convert the general properties.

    Args:
        legacy: The unpickled properties.

    Returns:
        The properties.
    """
    attributes = _attributes(legacy, ScenarioProperty)
    rivers = [scenario_data.River(**river) for river in attributes.pop('rivers', [])]
    return scenario_data.ScenarioProperties(rivers=rivers, rules_file=attributes.pop('rules', None), **attributes)


def _convert_maps(legacy: dict) -> scenario_data.ScenarioMaps:
    """
    Convert the maps.

    Args:
        legacy: The unpickled maps, which can lack the roads and structures.

    Returns:
        The maps.

    Raises:
        ValueError: If there is an unknown map, terrain or resource.
    """
    unknown = set(legacy) - set(_MAPS)
    if unknown:
        raise ValueError('Unknown maps {}.'.format(sorted(unknown)))
    maps = scenario_data.ScenarioMaps(**{_MAPS[key]: value for key, value in legacy.items()})
    maps.terrain = [enums.TerrainType(value) for value in maps.terrain]
    maps.resource = [enums.TerrainResourceType(value) if value != 0 else None for value in maps.resource]
    return maps


def _convert_province(province_id: int, legacy: dict) -> scenario_data.Province:
    """
    Convert a province.

    Args:
        province_id: Id of the province.
        legacy: The unpickled properties of the province.

    Returns:
        The province.
    """
    return scenario_data.Province(**{'name': scenario_data.default_province_name(province_id),
                                     **_attributes(legacy, ProvinceProperty)})


def _convert_nation_asset(nation_id: int, legacy) -> nation_asset.NationAsset:
    """
    Rebuild nation assets pickled by any version of the game with the current class.

    Args:
        nation_id: Id of the owning nation.
        legacy: The unpickled nation assets.

    Returns:
        The nation assets.
    """
    state = vars(legacy)
    if state.get('_processed_resources'):
        raise ValueError('Nation {} has processed resources, which the current format cannot hold.'.format(nation_id))

    asset = nation_asset.NationAsset(nation_id)
    asset.get_raw_resources().update(state.get('_raw_resources', {}))
    asset.get_materials().update(state.get('_materials', {}))
    asset.get_goods().update(state.get('_goods', {}))

    for legacy_workforce in state.get('_workforces', {}).values():
        workforce_state = vars(legacy_workforce)
        row = workforce_state['_row']
        column = workforce_state['_column']
        new_row = workforce_state.get('_new_row')
        new_column = workforce_state.get('_new_column')
        if new_row is None or new_column is None:
            new_row, new_column = row, column
        workforce = workforce_module.Workforce(workforce_state['_workforce_id'], row, column,
                                               workforce_state.get('_nation', nation_id),
                                               workforce_state['_workforce_type'])
        workforce.plan_action(new_row, new_column, workforce_state['_workforce_action'])
        asset.add_or_update_workforce(workforce)
    return asset


def _convert_nation(nation_id: int, legacy: dict) -> scenario_data.Nation:
    """
    Convert a nation.

    Args:
        nation_id: Id of the nation.
        legacy: The unpickled properties of the nation.

    Returns:
        The nation.
    """
    nation = scenario_data.Nation(**{'name': scenario_data.default_nation_name(nation_id),
                                     **_attributes(legacy, NationProperty)})
    if nation.assets is not None:
        nation.assets = _convert_nation_asset(nation_id, nation.assets)
    nation.prospector_resource_state = {
        row: {column: {enums.TerrainResourceType(resource): state for resource, state in states.items()}
              for column, states in columns.items()}
        for row, columns in nation.prospector_resource_state.items()}
    return nation


def convert(input_file: pathlib.Path, output_file: pathlib.Path) -> None:
    """
    Convert one pickled scenario archive and check that the result reads back unchanged.

    Args:
        input_file: Pickled scenario archive.
        output_file: JSON scenario archive to write.
    """
    with zipfile.ZipFile(input_file) as archive:
        properties = _unpickle(archive.read(scenario_archive.SCENARIO_FILE_PROPERTIES))
        maps = _unpickle(archive.read(scenario_archive.SCENARIO_FILE_MAPS))
        provinces = _unpickle(archive.read(scenario_archive.SCENARIO_FILE_PROVINCES))
        nations = _unpickle(archive.read(scenario_archive.SCENARIO_FILE_NATIONS))

    data = scenario_data.ScenarioData(
        properties=_convert_properties(properties), maps=_convert_maps(maps),
        provinces={province_id: _convert_province(province_id, province)
                   for province_id, province in provinces.items()},
        nations={nation_id: _convert_nation(nation_id, nation) for nation_id, nation in nations.items()})

    content = scenario_archive.ScenarioArchive.from_runtime(data)
    content.write(str(output_file))

    if scenario_archive.ScenarioArchive.read(str(output_file)) != content:
        raise RuntimeError('{} does not read back unchanged.'.format(output_file))


# pickled scenario files to convert, only files you trust
# for example [pathlib.Path('C:/saves/my_game.scenario')]
INPUT_FILES: list[pathlib.Path] = []
# directory for the converted files, must not be the directory of an input file
OUTPUT_DIRECTORY = pathlib.Path(_SOURCE_DIRECTORY).parent / 'converted_scenarios'


def run() -> None:
    """
    Convert the input files into the output directory.
    """
    OUTPUT_DIRECTORY.mkdir(parents=True, exist_ok=True)
    for input_file in INPUT_FILES:
        output_file = OUTPUT_DIRECTORY / input_file.name
        if output_file.resolve() == input_file.resolve():
            raise ValueError('{} would overwrite its input, choose another output directory.'.format(input_file))
        convert(input_file, output_file)
        print('converted {} -> {}'.format(input_file, output_file))


if __name__ == '__main__':
    run()
