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

import pydantic

from imperialism_remake.lib import utils
from imperialism_remake.server.models.goods import Goods
from imperialism_remake.server.models.materials import Materials
from imperialism_remake.server.models.raw_resource_type import RawResourceType
from imperialism_remake.server.models.structure_type import StructureType
from imperialism_remake.server.models.terrain_resource_type import TerrainResourceType
from imperialism_remake.server.models.terrain_type import TerrainType
from imperialism_remake.server.models.workforce_type import WorkforceType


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


class ScenarioRules(pydantic.BaseModel):
    """
    Validated standard rules, stored as JSON records with stable numeric IDs.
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

    @classmethod
    def from_file(cls, file_name: str) -> 'ScenarioRules':
        """
        Read and validate scenario rules from a JSON file.

        Args:
            file_name: JSON rules file to read.

        Returns:
            Validated scenario rules.
        """
        return cls.model_validate(utils.read_as_json(file_name))

    def to_runtime_data(self) -> dict[str, dict[int | enum.Enum, dict[str, object]]]:
        """
        Convert records to the numeric and enum keys expected by gameplay.

        Returns:
            Rules keyed by runtime identifiers.
        """
        return {
            'terrain_settings': {
                entry.id.value: entry.model_dump(exclude={'id'})
                for entry in self.terrain_settings
            },
            'terrain_resources_settings': {
                entry.id.value: entry.model_dump(exclude={'id'})
                for entry in self.terrain_resources_settings
            },
            'raw_resources_settings': {
                entry.id.value: entry.model_dump(exclude={'id'})
                for entry in self.raw_resources_settings
            },
            'material_settings': {
                entry.id: entry.model_dump(exclude={'id'})
                for entry in self.material_settings
            },
            'goods_settings': {
                entry.id: entry.model_dump(exclude={'id'})
                for entry in self.goods_settings
            },
            'workforce_settings': {
                entry.id.value: entry.model_dump(exclude={'id'})
                for entry in self.workforce_settings
            },
            'workforce_action_cursors': {
                entry.id.value: entry.model_dump(exclude={'id'})
                for entry in self.workforce_action_cursors
            },
            'structure_settings': {
                entry.id.value: entry.model_dump(exclude={'id'})
                for entry in self.structure_settings
            },
        }
