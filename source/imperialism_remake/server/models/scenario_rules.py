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
Pydantic schemas and loading helpers for the standard scenario rules.
"""

import enum
import typing

import pydantic

from imperialism_remake.lib.common import json_files
from imperialism_remake.server.models.goods import Goods
from imperialism_remake.server.models.materials import Materials
from imperialism_remake.server.models.raw_resource_type import RawResourceType
from imperialism_remake.server.models.structure_type import StructureType
from imperialism_remake.server.models.technology_type import TechnologyType
from imperialism_remake.server.models.terrain_resource_type import TerrainResourceType
from imperialism_remake.server.models.terrain_type import TerrainType
from imperialism_remake.server.models.workforce_type import WorkforceType

_Setting = typing.TypeVar('_Setting', bound=pydantic.BaseModel)


class TerrainSetting(pydantic.BaseModel):
    """
    Display metadata for a terrain type.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    id: TerrainType
    name: str
    texture_filename: str


class TerrainResourceSetting(pydantic.BaseModel):
    """
    Display metadata for a terrain resource.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    id: TerrainResourceType
    name: str
    texture_filename: str
    raw_resource_type: RawResourceType
    invisible: bool = False


class RawResourceSetting(pydantic.BaseModel):
    """
    Display metadata for a raw resource.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    id: RawResourceType
    name: str
    texture_filename: str


class MaterialSetting(pydantic.BaseModel):
    """
    Display metadata for a material.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    id: Materials
    name: str
    texture_filename: str


class GoodsSetting(pydantic.BaseModel):
    """
    Display metadata for a good.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    id: Goods
    name: str
    texture_filename: str


class WorkforceSetting(pydantic.BaseModel):
    """
    Display metadata for a workforce type.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    id: WorkforceType
    name: str
    texture_filename_stand: str
    texture_filename_on_duty: str


class WorkforceActionCursorSetting(pydantic.BaseModel):
    """
    Cursor assets for a workforce type's actions.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    id: WorkforceType
    workforce_action_cursor_move: str
    workforce_action_cursor_duty_action: str
    workforce_action_cursor_not_allowed: str


class StructureSetting(pydantic.BaseModel):
    """
    Display metadata for a structure type.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    id: StructureType
    name: str
    texture_filename: str


def _find(settings: typing.Sequence[_Setting], setting_id: enum.Enum) -> _Setting:
    """
    Find a record by its id. The lists are short, a linear search is fast enough.

    Args:
        settings: The records.
        setting_id: Id of the wanted record.

    Returns:
        The record.

    Raises:
        KeyError: If there is no record with this id.
    """
    for setting in settings:
        if setting.id is setting_id:
            return setting
    raise KeyError('No rules for {}.'.format(setting_id))


class ScenarioRules(pydantic.BaseModel):
    """
    Validated standard rules, stored as JSON records with stable numeric IDs. They are the same for the file, the
    network and the running game and must not be changed.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    terrain_settings: list[TerrainSetting]
    terrain_resources_settings: list[TerrainResourceSetting]
    raw_resources_settings: list[RawResourceSetting]
    material_settings: list[MaterialSetting]
    goods_settings: list[GoodsSetting]
    workforce_settings: list[WorkforceSetting]
    workforce_action_cursors: list[WorkforceActionCursorSetting]
    structure_settings: list[StructureSetting]
    #: technologies that all nations have from the start
    starting_technologies: list[TechnologyType]
    #: workers that all nations have from the start, one per entry
    starting_workforces: list[WorkforceType]

    @classmethod
    def from_file(cls, file_name: str) -> 'ScenarioRules':
        """
        Read and validate scenario rules from a JSON file.

        Args:
            file_name: JSON rules file to read.

        Returns:
            Validated scenario rules.
        """
        return cls.model_validate(json_files.read_as_json(file_name))

    def terrain(self, terrain_id: TerrainType) -> TerrainSetting:
        """
        Return the rules of a terrain type.

        Args:
            terrain_id: The terrain type.

        Returns:
            The rules.

        Raises:
            KeyError: If there are no rules for it.
        """
        return _find(self.terrain_settings, terrain_id)

    def terrain_resource(self, terrain_resource_id: TerrainResourceType) -> TerrainResourceSetting:
        """
        Return the rules of a terrain resource.

        Args:
            terrain_resource_id: The terrain resource.

        Returns:
            The rules.

        Raises:
            KeyError: If there are no rules for it.
        """
        return _find(self.terrain_resources_settings, terrain_resource_id)

    def raw_resource(self, raw_resource_id: RawResourceType) -> RawResourceSetting:
        """
        Return the rules of a raw resource.

        Args:
            raw_resource_id: The raw resource.

        Returns:
            The rules.

        Raises:
            KeyError: If there are no rules for it.
        """
        return _find(self.raw_resources_settings, raw_resource_id)

    def material(self, material_id: Materials) -> MaterialSetting:
        """
        Return the rules of a material.

        Args:
            material_id: The material.

        Returns:
            The rules.

        Raises:
            KeyError: If there are no rules for it.
        """
        return _find(self.material_settings, material_id)

    def good(self, good_id: Goods) -> GoodsSetting:
        """
        Return the rules of a good.

        Args:
            good_id: The good.

        Returns:
            The rules.

        Raises:
            KeyError: If there are no rules for it.
        """
        return _find(self.goods_settings, good_id)

    def workforce(self, workforce_id: WorkforceType) -> WorkforceSetting:
        """
        Return the rules of a workforce type.

        Args:
            workforce_id: The workforce type.

        Returns:
            The rules.

        Raises:
            KeyError: If there are no rules for it.
        """
        return _find(self.workforce_settings, workforce_id)
