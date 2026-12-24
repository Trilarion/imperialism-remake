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
of ScenarioData.

A scenario archive is a zip file with four JSON members (properties, maps, provinces, nations). The runtime data are
a ScenarioProperties object and the Province and Nation objects, with NationAsset, Workforce and
Structure objects inside. Enum values are stored as numbers, like in the rules file.
"""

import contextlib
import os
import typing
import uuid

import pydantic

from imperialism_remake.domain import (
    enums,
    nation_asset,
    scenario_data,
    structure as structure_module,
    workforce as workforce_module,
)
from imperialism_remake.lib.common import zip_archives

#: version of the archive format, increase it when the format changes incompatibly
FORMAT_VERSION = 1

#: name of properties file in a zipped scenario file
SCENARIO_FILE_PROPERTIES = 'scenario-properties'
#: name of maps file in a zipped scenario file
SCENARIO_FILE_MAPS = 'maps'
#: name of provinces file in a zipped scenario file
SCENARIO_FILE_PROVINCES = 'provinces'
#: name of nations file in a zipped scenario file
SCENARIO_FILE_NATIONS = 'nations'

#: names of the map entries in ScenarioData.maps (same values as the ScenarioData constants)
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
    General scenario properties (scenario_data.ScenarioProperties). Absent properties are None, also those that have only
    their default value.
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
    def from_runtime(cls, properties: scenario_data.ScenarioProperties) -> 'PropertiesRecord':
        """
        Convert the runtime scenario properties.

        Args:
            properties: The properties.

        Returns:
            The record.
        """
        game_year_range = tuple(properties.game_year_range)
        return cls(title=properties.title, description=properties.description or None,
                   map_columns=properties.map_columns, map_rows=properties.map_rows,
                   rivers=[RiverRecord(name=river.name, tiles=river.tiles) for river in properties.rivers],
                   rules=properties.rules_file,
                   game_year_range=None if game_year_range == scenario_data.DEFAULT_GAME_YEAR_RANGE else game_year_range,
                   player_nation=properties.player_nation,
                   starting_workforces_placed=properties.starting_workforces_placed or None)

    def to_runtime(self) -> scenario_data.ScenarioProperties:
        """
        Convert to the runtime scenario properties.

        Returns:
            The properties.
        """
        return scenario_data.ScenarioProperties(
            title=self.title, description=self.description or '', map_columns=self.map_columns or 0,
            map_rows=self.map_rows or 0,
            rivers=[scenario_data.River(river.name, [list(tile) for tile in river.tiles]) for river in self.rivers or []],
            rules_file=self.rules,
            game_year_range=self.game_year_range or scenario_data.DEFAULT_GAME_YEAR_RANGE,
            player_nation=self.player_nation, starting_workforces_placed=bool(self.starting_workforces_placed))


class StructureRecord(_Record):
    """
    A structure (structure.Structure) on the map.
    """

    id: uuid.UUID
    type: enums.StructureType
    row: int
    column: int
    level: int
    max_level: int
    raw_resource_type: enums.RawResourceType | None = None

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
            maps: Maps as in ScenarioData.maps.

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
            Maps as in ScenarioData.maps, structures keyed by row and column.
        """
        structures = {}
        for record in self.structures:
            structures.setdefault(record.row, {}).setdefault(record.column, []).append(record.to_runtime())
        return {_MAP_TERRAIN: list(self.terrain), _MAP_RESOURCE: list(self.resource), _MAP_ROAD: list(self.roads),
                _MAP_STRUCTURE: structures}


class ProvinceRecord(_Record):
    """
    A province (scenario_data.Province). Absent properties are None, also a name that is only the default.
    """

    id: int
    tiles: list[Position] | None = None
    name: str | None = None
    nation: int | None = None
    town_location: Position | None = None

    @classmethod
    def from_runtime(cls, province_id: int, province: scenario_data.Province) -> 'ProvinceRecord':
        """
        Convert a runtime province.

        Args:
            province_id: Id of the province.
            province: The province.

        Returns:
            The record.
        """
        name = None if province.name == scenario_data.default_province_name(province_id) else province.name
        return cls(id=province_id, tiles=province.tiles, name=name, nation=province.nation,
                   town_location=province.town_location)

    def to_runtime(self) -> scenario_data.Province:
        """
        Convert to a runtime province.

        Returns:
            The province.
        """
        name = scenario_data.default_province_name(self.id) if self.name is None else self.name
        town_location = None if self.town_location is None else list(self.town_location)
        return scenario_data.Province(name=name, tiles=[list(tile) for tile in self.tiles or []], nation=self.nation,
                                      town_location=town_location)


class WorkforceRecord(_Record):
    """
    A workforce (workforce.Workforce) of a nation, with its planned action.
    """

    id: uuid.UUID
    type: enums.WorkforceType
    action: enums.WorkforceAction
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

    type: enums.RawResourceType
    amount: int


class MaterialAmountRecord(_Record):
    """
    Amount of a material.
    """

    type: enums.Materials
    amount: int


class GoodAmountRecord(_Record):
    """
    Amount of a good.
    """

    type: enums.Goods
    amount: int


class NationAssetRecord(_Record):
    """
    The assets (nation_asset.NationAsset) of a nation. Locations of the workforces are not stored, they follow
    from the workforces.
    """

    raw_resources: list[RawResourceAmountRecord]
    materials: list[MaterialAmountRecord]
    goods: list[GoodAmountRecord]
    workforces: list[WorkforceRecord] = []

    @classmethod
    def from_runtime(cls, asset: nation_asset.NationAsset) -> 'NationAssetRecord':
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

    def to_runtime(self, nation_id: int) -> nation_asset.NationAsset:
        """
        Convert to runtime nation assets.

        Args:
            nation_id: Id of the nation.

        Returns:
            The nation assets.
        """
        asset = nation_asset.NationAsset(nation_id)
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
    state: enums.ProspectorResourceState


class NationRecord(_Record):
    """
    A nation (scenario_data.Nation). Absent properties are None, also those that have only their default value.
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
    def from_runtime(cls, nation_id: int, nation: scenario_data.Nation) -> 'NationRecord':
        """
        Convert a runtime nation.

        Args:
            nation_id: Id of the nation.
            nation: The nation.

        Returns:
            The record.
        """
        states = [ProspectorResourceStateRecord(row=row, column=column, terrain_resource=terrain_resource, state=state)
                  for row, columns in nation.prospector_resource_state.items()
                  for column, terrain_resources in columns.items()
                  for terrain_resource, state in terrain_resources.items()]
        return cls(id=nation_id, provinces=nation.provinces,
                   color=None if nation.color == scenario_data.DEFAULT_NATION_COLOR else nation.color,
                   name=None if nation.name == scenario_data.default_nation_name(nation_id) else nation.name,
                   description=nation.description or None, capital_province=nation.capital_province,
                   assets=None if nation.assets is None else NationAssetRecord.from_runtime(nation.assets),
                   prospector_resource_state=states or None)

    def to_runtime(self) -> scenario_data.Nation:
        """
        Convert to a runtime nation.

        Returns:
            The nation.
        """
        states = {}
        for record in self.prospector_resource_state or []:
            states.setdefault(record.row, {}).setdefault(record.column, {})[record.terrain_resource] = record.state
        return scenario_data.Nation(
            name=scenario_data.default_nation_name(self.id) if self.name is None else self.name,
            color=scenario_data.DEFAULT_NATION_COLOR if self.color is None else self.color,
            description=self.description or '', provinces=list(self.provinces or []),
            capital_province=self.capital_province,
            assets=None if self.assets is None else self.assets.to_runtime(self.id),
            prospector_resource_state=states)


class ScenarioArchive(_Record):
    """
    The content of a scenario archive.
    """

    properties: PropertiesRecord
    maps: MapsRecord
    provinces: list[ProvinceRecord]
    nations: list[NationRecord]

    @classmethod
    def from_runtime(cls, properties: scenario_data.ScenarioProperties, maps: dict, provinces: dict,
                     nations: dict) -> 'ScenarioArchive':
        """
        Convert the runtime data of a scenario.

        Args:
            properties: The general properties.
            maps: Maps as in ScenarioData.maps.
            provinces: Provinces by id.
            nations: Nations by id.

        Returns:
            The archive content.
        """
        return cls(properties=PropertiesRecord.from_runtime(properties),
                   maps=MapsRecord.from_runtime(maps),
                   provinces=[ProvinceRecord.from_runtime(key, value) for key, value in sorted(provinces.items())],
                   nations=[NationRecord.from_runtime(key, value) for key, value in sorted(nations.items())])

    def to_runtime(self) -> tuple[scenario_data.ScenarioProperties, dict, dict, dict]:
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
        the editor can open and complete such scenarios (see Scenario.check_capitals). This is not part of the validation of the records, so that it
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
        reader = zip_archives.ZipArchiveReader(file_name)
        return cls(properties=PropertiesRecord.model_validate(reader.read_as_json(SCENARIO_FILE_PROPERTIES)),
                   maps=MapsRecord.model_validate(reader.read_as_json(SCENARIO_FILE_MAPS)),
                   provinces=reader.read_as_json(SCENARIO_FILE_PROVINCES),
                   nations=reader.read_as_json(SCENARIO_FILE_NATIONS))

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
            writer = zip_archives.ZipArchiveWriter(temporary_file)
            try:
                writer.write_as_json(SCENARIO_FILE_PROPERTIES, self.properties.model_dump(mode='json'))
                writer.write_as_json(SCENARIO_FILE_MAPS, self.maps.model_dump(mode='json'))
                writer.write_as_json(SCENARIO_FILE_PROVINCES,
                                     [record.model_dump(mode='json') for record in self.provinces])
                writer.write_as_json(SCENARIO_FILE_NATIONS,
                                     [record.model_dump(mode='json') for record in self.nations])
            finally:
                writer.close()
            os.replace(temporary_file, file_name)
        except Exception:
            with contextlib.suppress(OSError):
                os.remove(temporary_file)
            raise


def read_properties(file_name: str) -> scenario_data.ScenarioProperties:
    """
    Read only the general properties of a scenario archive, for example to list scenarios.

    Args:
        file_name: The scenario file.

    Returns:
        The properties.
    """
    reader = zip_archives.ZipArchiveReader(file_name)
    return PropertiesRecord.model_validate(reader.read_as_json(SCENARIO_FILE_PROPERTIES)).to_runtime()
