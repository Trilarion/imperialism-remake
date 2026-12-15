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
Pydantic schemas for the JSON members of a zipped scenario archive and their conversion to and from the runtime data
of ServerScenarioBase.

A scenario archive is a zip file with four JSON members (properties, maps, provinces, nations). The runtime data are
the dictionaries keyed by constants.ScenarioProperty, constants.ProvinceProperty and constants.NationProperty, with
NationAsset, Workforce and Structure objects inside. Enum values are stored as numbers, like in the rules file.
"""

import contextlib
import os
import typing
import uuid

import pydantic

from imperialism_remake.base import constants
from imperialism_remake.lib import utils
from imperialism_remake.server.models import goods as goods_module
from imperialism_remake.server.models import materials as materials_module
from imperialism_remake.server.models import nation_asset as nation_asset_module
from imperialism_remake.server.models import prospector_resource_state as prospector_resource_state_module
from imperialism_remake.server.models import raw_resource_type as raw_resource_type_module
from imperialism_remake.server.models import structure as structure_module
from imperialism_remake.server.models import structure_type as structure_type_module
from imperialism_remake.server.models import workforce as workforce_module
from imperialism_remake.server.models import workforce_action as workforce_action_module
from imperialism_remake.server.models import workforce_type as workforce_type_module

#: version of the archive format, increase it when the format changes incompatibly
FORMAT_VERSION = 1

#: names of the map entries in ServerScenarioBase.maps (same values as the ServerScenarioBase constants)
_MAP_TERRAIN = 'terrain'
_MAP_RESOURCE = 'resource'
_MAP_ROAD = 'road'
_MAP_STRUCTURE = 'structure'

Position = tuple[int, int]


class _Record(pydantic.BaseModel):
    """
    Base of all archive records: unknown fields are an error.
    """

    model_config = pydantic.ConfigDict(extra='forbid')


class RiverRecord(_Record):
    """
    A river with a name and the tiles it flows through.
    """

    name: str
    tiles: list[Position]


class PropertiesRecord(_Record):
    """
    General scenario properties (constants.ScenarioProperty). Absent properties are None.
    """

    format_version: typing.Literal[1] = FORMAT_VERSION
    title: str | None = None
    description: str | None = None
    map_columns: int | None = None
    map_rows: int | None = None
    rivers: list[RiverRecord] | None = None
    rules: str | None = None
    game_year_range: tuple[int, int] | None = None
    player_nation: int | None = None
    starting_workforces_placed: bool | None = None

    @classmethod
    def from_runtime(cls, properties: dict) -> 'PropertiesRecord':
        """
        Convert the runtime scenario properties.

        Args:
            properties: Properties keyed by constants.ScenarioProperty.

        Returns:
            The record.
        """
        return cls.model_validate({_enum_key_name(key, constants.ScenarioProperty): value
                                   for key, value in properties.items()})

    def to_runtime(self) -> dict:
        """
        Convert to the runtime scenario properties.

        Returns:
            Properties keyed by constants.ScenarioProperty, without the absent ones.
        """
        properties = {}
        for key in constants.ScenarioProperty:
            value = getattr(self, key.name.lower())
            if value is not None:
                properties[key] = value
        if self.rivers is not None:
            properties[constants.ScenarioProperty.RIVERS] = [
                {'name': river.name, 'tiles': [list(tile) for tile in river.tiles]} for river in self.rivers]
        return properties


class StructureRecord(_Record):
    """
    A structure (models.structure.Structure) on the map.
    """

    id: uuid.UUID
    type: structure_type_module.StructureType
    row: int
    column: int
    level: int
    max_level: int
    raw_resource_type: raw_resource_type_module.RawResourceType | None = None

    @classmethod
    def from_runtime(cls, structure: structure_module.Structure) -> 'StructureRecord':
        """
        Convert a runtime structure.

        Args:
            structure: The structure.

        Returns:
            The record.
        """
        row, column = structure.get_position()
        return cls(id=structure.get_id(), type=structure.get_type(), row=row, column=column,
                   level=structure.get_level(), max_level=structure.get_max_level(),
                   raw_resource_type=structure.get_raw_resource_type())

    def to_runtime(self) -> structure_module.Structure:
        """
        Convert to a runtime structure.

        Returns:
            The structure.
        """
        structure = structure_module.Structure(self.id, self.row, self.column, self.type, self.raw_resource_type,
                                               self.max_level)
        structure.set_level(self.level)
        return structure


class MapsRecord(_Record):
    """
    The maps of a scenario. Terrain and resource are linear lists with one entry per tile.
    """

    terrain: list[int]
    resource: list[int]
    roads: list[tuple[Position, Position]] = []
    structures: list[StructureRecord] = []

    @classmethod
    def from_runtime(cls, maps: dict) -> 'MapsRecord':
        """
        Convert the runtime maps.

        Args:
            maps: Maps as in ServerScenarioBase.maps.

        Returns:
            The record.
        """
        unknown = set(maps) - {_MAP_TERRAIN, _MAP_RESOURCE, _MAP_ROAD, _MAP_STRUCTURE}
        if unknown:
            raise ValueError('Unknown maps {}.'.format(sorted(unknown)))
        structures = [StructureRecord.from_runtime(structure)
                      for row in maps.get(_MAP_STRUCTURE, {}).values()
                      for column in row.values()
                      for structure in column]
        return cls(terrain=maps[_MAP_TERRAIN], resource=maps[_MAP_RESOURCE], roads=maps.get(_MAP_ROAD, []),
                   structures=structures)

    def to_runtime(self) -> dict:
        """
        Convert to the runtime maps.

        Returns:
            Maps as in ServerScenarioBase.maps, structures keyed by row and column.
        """
        structures = {}
        for record in self.structures:
            structures.setdefault(record.row, {}).setdefault(record.column, []).append(record.to_runtime())
        return {_MAP_TERRAIN: list(self.terrain), _MAP_RESOURCE: list(self.resource), _MAP_ROAD: list(self.roads),
                _MAP_STRUCTURE: structures}


class ProvinceRecord(_Record):
    """
    A province (constants.ProvinceProperty). Absent properties are None.
    """

    id: int
    tiles: list[Position] | None = None
    name: str | None = None
    nation: int | None = None
    town_location: Position | None = None

    @classmethod
    def from_runtime(cls, province_id: int, province: dict) -> 'ProvinceRecord':
        """
        Convert a runtime province.

        Args:
            province_id: Id of the province.
            province: Properties keyed by constants.ProvinceProperty.

        Returns:
            The record.
        """
        values = {_enum_key_name(key, constants.ProvinceProperty): value for key, value in province.items()}
        return cls.model_validate({'id': province_id, **values})

    def to_runtime(self) -> dict:
        """
        Convert to a runtime province.

        Returns:
            Properties keyed by constants.ProvinceProperty, without the absent ones.
        """
        province = {}
        if self.tiles is not None:
            province[constants.ProvinceProperty.TILES] = [list(tile) for tile in self.tiles]
        if self.name is not None:
            province[constants.ProvinceProperty.NAME] = self.name
        if self.nation is not None:
            province[constants.ProvinceProperty.NATION] = self.nation
        if self.town_location is not None:
            province[constants.ProvinceProperty.TOWN_LOCATION] = list(self.town_location)
        return province


class WorkforceRecord(_Record):
    """
    A workforce (models.workforce.Workforce) of a nation, with its planned action.
    """

    id: uuid.UUID
    type: workforce_type_module.WorkforceType
    action: workforce_action_module.WorkforceAction
    row: int
    column: int
    new_row: int
    new_column: int

    @classmethod
    def from_runtime(cls, workforce: workforce_module.Workforce) -> 'WorkforceRecord':
        """
        Convert a runtime workforce.

        Args:
            workforce: The workforce.

        Returns:
            The record.
        """
        row, column = workforce.get_current_position()
        new_row, new_column = workforce.get_new_position()
        return cls(id=workforce.get_id(), type=workforce.get_type(), action=workforce.get_action(), row=row,
                   column=column, new_row=new_row, new_column=new_column)

    def to_runtime(self, nation_id: int) -> workforce_module.Workforce:
        """
        Convert to a runtime workforce.

        Args:
            nation_id: Id of the nation owning the workforce.

        Returns:
            The workforce.
        """
        workforce = workforce_module.Workforce(self.id, self.row, self.column, nation_id, self.type)
        workforce.plan_action(self.new_row, self.new_column, self.action)
        return workforce


class RawResourceAmountRecord(_Record):
    """
    Amount of a raw resource.
    """

    type: raw_resource_type_module.RawResourceType
    amount: int


class MaterialAmountRecord(_Record):
    """
    Amount of a material.
    """

    type: materials_module.Materials
    amount: int


class GoodAmountRecord(_Record):
    """
    Amount of a good.
    """

    type: goods_module.Goods
    amount: int


class NationAssetRecord(_Record):
    """
    The assets (models.nation_asset.NationAsset) of a nation. Locations of the workforces are not stored, they follow
    from the workforces.
    """

    raw_resources: list[RawResourceAmountRecord]
    materials: list[MaterialAmountRecord]
    goods: list[GoodAmountRecord]
    workforces: list[WorkforceRecord] = []

    @classmethod
    def from_runtime(cls, asset: nation_asset_module.NationAsset) -> 'NationAssetRecord':
        """
        Convert runtime nation assets.

        Args:
            asset: The nation assets.

        Returns:
            The record.
        """
        return cls(
            raw_resources=[RawResourceAmountRecord(type=key, amount=value)
                           for key, value in asset.get_raw_resources().items()],
            materials=[MaterialAmountRecord(type=key, amount=value) for key, value in asset.get_materials().items()],
            goods=[GoodAmountRecord(type=key, amount=value) for key, value in asset.get_goods().items()],
            workforces=[WorkforceRecord.from_runtime(workforce) for workforce in asset.get_workforces().values()])

    def to_runtime(self, nation_id: int) -> nation_asset_module.NationAsset:
        """
        Convert to runtime nation assets.

        Args:
            nation_id: Id of the nation.

        Returns:
            The nation assets.
        """
        asset = nation_asset_module.NationAsset(nation_id)
        asset.get_raw_resources().update({record.type: record.amount for record in self.raw_resources})
        asset.get_materials().update({record.type: record.amount for record in self.materials})
        asset.get_goods().update({record.type: record.amount for record in self.goods})
        for record in self.workforces:
            asset.add_or_update_workforce(record.to_runtime(nation_id))
        return asset


class ProspectorResourceStateRecord(_Record):
    """
    What a nation's prospectors found out about the terrain resource of a tile.
    """

    row: int
    column: int
    terrain_resource: int
    state: prospector_resource_state_module.ProspectorResourceState


class NationRecord(_Record):
    """
    A nation (constants.NationProperty). Absent properties are None.
    """

    id: int
    provinces: list[int] | None = None
    color: str | None = None
    name: str | None = None
    description: str | None = None
    capital_province: int | None = None
    assets: NationAssetRecord | None = None
    prospector_resource_state: list[ProspectorResourceStateRecord] | None = None

    @classmethod
    def from_runtime(cls, nation_id: int, nation: dict) -> 'NationRecord':
        """
        Convert a runtime nation.

        Args:
            nation_id: Id of the nation.
            nation: Properties keyed by constants.NationProperty.

        Returns:
            The record.
        """
        values = {}
        for key, value in nation.items():
            name = _enum_key_name(key, constants.NationProperty)
            if key == constants.NationProperty.ASSETS:
                value = NationAssetRecord.from_runtime(value)
            elif key == constants.NationProperty.PROSPECTOR_RESOURCE_STATE:
                value = [ProspectorResourceStateRecord(row=row, column=column, terrain_resource=terrain_resource,
                                                       state=state)
                         for row, columns in value.items()
                         for column, terrain_resources in columns.items()
                         for terrain_resource, state in terrain_resources.items()]
            values[name] = value
        return cls.model_validate({'id': nation_id, **values})

    def to_runtime(self) -> dict:
        """
        Convert to a runtime nation.

        Returns:
            Properties keyed by constants.NationProperty, without the absent ones.
        """
        nation = {}
        for key in constants.NationProperty:
            value = getattr(self, key.name.lower())
            if value is not None:
                nation[key] = value
        if self.assets is not None:
            nation[constants.NationProperty.ASSETS] = self.assets.to_runtime(self.id)
        if self.prospector_resource_state is not None:
            states = {}
            for record in self.prospector_resource_state:
                states.setdefault(record.row, {}).setdefault(record.column, {})[record.terrain_resource] = \
                    record.state
            nation[constants.NationProperty.PROSPECTOR_RESOURCE_STATE] = states
        return nation


class ScenarioArchive(_Record):
    """
    The content of a scenario archive.
    """

    properties: PropertiesRecord
    maps: MapsRecord
    provinces: list[ProvinceRecord]
    nations: list[NationRecord]

    @classmethod
    def from_runtime(cls, properties: dict, maps: dict, provinces: dict, nations: dict) -> 'ScenarioArchive':
        """
        Convert the runtime data of a scenario.

        Args:
            properties: Properties keyed by constants.ScenarioProperty.
            maps: Maps as in ServerScenarioBase.maps.
            provinces: Provinces by id.
            nations: Nations by id.

        Returns:
            The archive content.
        """
        return cls(properties=PropertiesRecord.from_runtime(properties),
                   maps=MapsRecord.from_runtime(maps),
                   provinces=[ProvinceRecord.from_runtime(key, value) for key, value in sorted(provinces.items())],
                   nations=[NationRecord.from_runtime(key, value) for key, value in sorted(nations.items())])

    def to_runtime(self) -> tuple[dict, dict, dict, dict]:
        """
        Convert to the runtime data of a scenario.

        Returns:
            Properties, maps, provinces by id and nations by id.
        """
        return (self.properties.to_runtime(), self.maps.to_runtime(),
                {record.id: record.to_runtime() for record in self.provinces},
                {record.id: record.to_runtime() for record in self.nations})

    def check_consistency(self) -> None:
        """
        Check that the records fit together: the map size, unique ids, province tiles inside the map and the references
        between provinces and nations. Provinces without a nation and nations without a capital are allowed, so that
        the editor can open and complete such scenarios (see ServerScenario.check_capitals). This is not part of the validation of the records, so that it
        never prevents saving.

        Raises:
            ValueError: If the records do not fit together.
        """
        columns, rows = self.properties.map_columns, self.properties.map_rows
        if columns is None or rows is None or columns < 1 or rows < 1:
            raise ValueError('Invalid map size {} x {}.'.format(columns, rows))
        for name, tiles in ((_MAP_TERRAIN, self.maps.terrain), (_MAP_RESOURCE, self.maps.resource)):
            if len(tiles) != columns * rows:
                raise ValueError('Map {} has {} tiles, expected {}.'.format(name, len(tiles), columns * rows))

        provinces = {province.id: province for province in self.provinces}
        if len(provinces) != len(self.provinces):
            raise ValueError('Several provinces have the same id.')
        nations = {nation.id: nation for nation in self.nations}
        if len(nations) != len(self.nations):
            raise ValueError('Several nations have the same id.')

        self._check_provinces(nations, columns, rows)
        self._check_nations(provinces)

    def _check_provinces(self, nations: dict[int, NationRecord], columns: int, rows: int) -> None:
        """
        Check the positions of all provinces and that their nations list them.

        Args:
            nations: The nations by id.
            columns: Number of map columns.
            rows: Number of map rows.

        Raises:
            ValueError: If a province is inconsistent.
        """
        used_tiles = set()
        for province in self.provinces:
            tiles = province.tiles or []
            positions = tiles if province.town_location is None else [*tiles, province.town_location]
            for column, row in positions:
                if not (0 <= column < columns and 0 <= row < rows):
                    raise ValueError('Province {} has position ({}, {}) outside the map.'
                                     .format(province.id, column, row))
            for tile in tiles:
                if tile in used_tiles:
                    raise ValueError('Tile {} of province {} is used more than once.'.format(tile, province.id))
                used_tiles.add(tile)
            if province.nation is not None:
                if province.nation not in nations:
                    raise ValueError('Province {} has unknown nation {}.'.format(province.id, province.nation))
                if province.id not in (nations[province.nation].provinces or []):
                    raise ValueError('Nation {} does not list its province {}.'.format(province.nation, province.id))

    def _check_nations(self, provinces: dict[int, ProvinceRecord]) -> None:
        """
        Check that all nations list only their own provinces, each once, and that their capital is one of them.

        Args:
            provinces: The provinces by id.

        Raises:
            ValueError: If a nation is inconsistent.
        """
        for nation in self.nations:
            province_ids = nation.provinces or []
            if len(set(province_ids)) != len(province_ids):
                raise ValueError('Nation {} lists a province more than once.'.format(nation.id))
            for province_id in province_ids:
                if province_id not in provinces:
                    raise ValueError('Nation {} has unknown province {}.'.format(nation.id, province_id))
                if provinces[province_id].nation != nation.id:
                    raise ValueError('Nation {} lists province {}, which belongs to nation {}.'
                                     .format(nation.id, province_id, provinces[province_id].nation))
            if nation.capital_province is not None and nation.capital_province not in province_ids:
                raise ValueError('Nation {} does not own its capital province {}.'
                                 .format(nation.id, nation.capital_province))

    @classmethod
    def read(cls, file_name: str) -> 'ScenarioArchive':
        """
        Read a scenario archive and validate its records, but not whether they fit together (see check_consistency).

        Args:
            file_name: The scenario file.

        Returns:
            The archive content.
        """
        reader = utils.ZipArchiveReader(file_name)
        return cls(properties=PropertiesRecord.model_validate(reader.read_as_json(constants.SCENARIO_FILE_PROPERTIES)),
                   maps=MapsRecord.model_validate(reader.read_as_json(constants.SCENARIO_FILE_MAPS)),
                   provinces=reader.read_as_json(constants.SCENARIO_FILE_PROVINCES),
                   nations=reader.read_as_json(constants.SCENARIO_FILE_NATIONS))

    def write(self, file_name: str) -> None:
        """
        Write the scenario archive. It is written to a temporary file next to the scenario file, which is only
        replaced by the complete archive; if writing fails, an existing scenario file stays as it was.

        Args:
            file_name: The scenario file.

        Raises:
            OSError: If the file cannot be written.
        """
        temporary_file = file_name + '.tmp'
        try:
            writer = utils.ZipArchiveWriter(temporary_file)
            try:
                writer.write_as_json(constants.SCENARIO_FILE_PROPERTIES, self.properties.model_dump(mode='json'))
                writer.write_as_json(constants.SCENARIO_FILE_MAPS, self.maps.model_dump(mode='json'))
                writer.write_as_json(constants.SCENARIO_FILE_PROVINCES,
                                     [record.model_dump(mode='json') for record in self.provinces])
                writer.write_as_json(constants.SCENARIO_FILE_NATIONS,
                                     [record.model_dump(mode='json') for record in self.nations])
            finally:
                writer.close()
            os.replace(temporary_file, file_name)
        except Exception:
            with contextlib.suppress(OSError):
                os.remove(temporary_file)
            raise


def read_properties(file_name: str) -> dict:
    """
    Read only the general properties of a scenario archive, for example to list scenarios.

    Args:
        file_name: The scenario file.

    Returns:
        Properties keyed by constants.ScenarioProperty.
    """
    reader = utils.ZipArchiveReader(file_name)
    return PropertiesRecord.model_validate(reader.read_as_json(constants.SCENARIO_FILE_PROPERTIES)).to_runtime()


def _enum_key_name(key, enum_type) -> str:
    """
    Return the record field name of a runtime key.

    Args:
        key: The runtime key.
        enum_type: The enum the key must belong to.

    Returns:
        The lower case name of the key.
    """
    if not isinstance(key, enum_type):
        raise ValueError('Unknown key {!r}, expected a {}.'.format(key, enum_type.__name__))
    return key.name.lower()
