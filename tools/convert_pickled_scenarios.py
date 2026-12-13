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

import os
import pathlib
import pickle
import sys
import zipfile

# add source directory to path if needed
_SOURCE_DIRECTORY = os.path.realpath(os.path.join(os.path.abspath(os.path.dirname(__file__)), os.path.pardir, 'source'))
if _SOURCE_DIRECTORY not in sys.path:
    sys.path.insert(0, _SOURCE_DIRECTORY)

from imperialism_remake.base import constants  # noqa: E402
from imperialism_remake.server.models import nation_asset as nation_asset_module  # noqa: E402
from imperialism_remake.server.models import scenario_archive  # noqa: E402
from imperialism_remake.server.models import workforce as workforce_module  # noqa: E402


def _convert_nation_asset(nation_id: int, legacy) -> nation_asset_module.NationAsset:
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

    asset = nation_asset_module.NationAsset(nation_id)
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


def convert(input_file: pathlib.Path, output_file: pathlib.Path) -> None:
    """
    Convert one pickled scenario archive and check that the result reads back unchanged.

    Args:
        input_file: Pickled scenario archive.
        output_file: JSON scenario archive to write.
    """
    with zipfile.ZipFile(input_file) as archive:
        properties = pickle.loads(archive.read(constants.SCENARIO_FILE_PROPERTIES))
        maps = pickle.loads(archive.read(constants.SCENARIO_FILE_MAPS))
        provinces = pickle.loads(archive.read(constants.SCENARIO_FILE_PROVINCES))
        nations = pickle.loads(archive.read(constants.SCENARIO_FILE_NATIONS))

    for nation_id, nation in nations.items():
        if constants.NationProperty.ASSETS in nation:
            nation[constants.NationProperty.ASSETS] = _convert_nation_asset(nation_id,
                                                                            nation[constants.NationProperty.ASSETS])

    content = scenario_archive.ScenarioArchive.from_runtime(properties, maps, provinces, nations)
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
