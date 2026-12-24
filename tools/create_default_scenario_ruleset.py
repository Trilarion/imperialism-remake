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
Generate the default rules.
"""

import enum
import os
import sys

from imperialism_remake.domain.enums import (
    Goods,
    Materials,
    RawResourceType,
    StructureType,
    TechnologyType,
    TerrainResourceType,
    TerrainType,
    WorkforceType,
)

if __name__ == '__main__':

    # add source directory to path if needed
    source_directory = os.path.realpath(
        os.path.join(os.path.abspath(os.path.dirname(__file__)), os.path.pardir, 'source'))
    if source_directory not in sys.path:
        sys.path.insert(0, source_directory)

    from imperialism_remake.config import paths
    from imperialism_remake.domain.rules import ScenarioRules
    from imperialism_remake.lib.common import json_files

    def as_records(
        settings: dict[enum.Enum | int, dict[str, object]],
    ) -> list[dict[str, object]]:
        """
        Convert enum-keyed settings to JSON records with stable numeric IDs.

        Args:
            settings: Value used for settings.

        Returns:
            Result produced by this operation.
        """
        return [
            {'id': key.value if isinstance(key, enum.Enum) else key, **value}
            for key, value in settings.items()
        ]

    # terrain names
    terrain_settings = {
        TerrainType.SEA.value: {'name': 'Sea'},
        TerrainType.PLAIN.value: {'name': 'Plain'},
        TerrainType.HILLS.value: {'name': 'Hills'},
        TerrainType.MOUNTAINS.value: {'name': 'Mountains'},
        TerrainType.TUNDRA.value: {'name': 'Tundra'},
        TerrainType.SWAMP.value: {'name': 'Swamp'},
        TerrainType.DESERT.value: {'name': 'Desert'}
    }
    terrain_resources_settings = {
        TerrainResourceType.BUFFALO.value: {'name': 'Buffalo',
                                            'raw_resource_type': RawResourceType.MEAT},
        TerrainResourceType.ORCHARD.value: {'name': 'Orchard',
                                            'raw_resource_type': RawResourceType.APPLE},
        TerrainResourceType.COAL.value: {'name': 'Coal',
                                         'raw_resource_type': RawResourceType.COAL, 'invisible': True},
        TerrainResourceType.COTTON.value: {'name': 'Cotton',
                                           'raw_resource_type': RawResourceType.COTTON},
        TerrainResourceType.FISH.value: {'name': 'Fish',
                                         'raw_resource_type': RawResourceType.FISH},
        TerrainResourceType.FOREST.value: {'name': 'Forest',
                                           'raw_resource_type': RawResourceType.WOOD},
        TerrainResourceType.GRAIN.value: {'name': 'Grain',
                                          'raw_resource_type': RawResourceType.WHEAT},
        TerrainResourceType.HORSE.value: {'name': 'Horse',
                                          'raw_resource_type': RawResourceType.MEAT},
        TerrainResourceType.OIL.value: {'name': 'Oil',
                                        'raw_resource_type': RawResourceType.OIL, 'invisible': True},
        TerrainResourceType.ORE.value: {'name': 'Ore',
                                        'raw_resource_type': RawResourceType.ORE, 'invisible': True},
        TerrainResourceType.SCRUBFOREST.value: {'name': 'Scrub forest',
                                                'raw_resource_type': RawResourceType.WOOD},
        TerrainResourceType.SHEEP.value: {'name': 'Sheep',
                                          'raw_resource_type': RawResourceType.WOOL}
    }
    raw_resources_settings = {
        RawResourceType.APPLE.value: {'name': 'Apple'},
        RawResourceType.WHEAT.value: {'name': 'Wheat'},
        RawResourceType.MEAT.value: {'name': 'Meat'},
        RawResourceType.FISH.value: {'name': 'Fish'},
        RawResourceType.WOOD.value: {'name': 'Wood'},
        RawResourceType.OIL.value: {'name': 'Oil'},
        RawResourceType.ORE.value: {'name': 'Ore'},
        RawResourceType.COAL.value: {'name': 'Coal'},
        RawResourceType.MONEY.value: {'name': 'Money'},
        RawResourceType.WOOL.value: {'name': 'Wool'},
        RawResourceType.COTTON.value: {'name': 'Cotton'},
    }
    material_settings = {
        Materials.CANNED_FOOD: {'name': 'Canned Food'},
        Materials.FABRIC: {'name': 'Fabric'},
        Materials.FUEL: {'name': 'Fuel'},
        Materials.LUMBER: {'name': 'Lumber'},
        Materials.PAPER: {'name': 'Paper'},
        Materials.STEEL: {'name': 'Steel'}
    }
    goods_settings = {
        Goods.ARMAMENTS: {'name': 'Armaments'},
        Goods.CLOTHING: {'name': 'Clothing'},
        Goods.FURNITURE: {'name': 'Furniture'},
        Goods.HARDWARE: {'name': 'Hardware'}
    }
    workforce_settings = {
        WorkforceType.ENGINEER.value: {'name': 'Engineer'},
        WorkforceType.PROSPECTOR.value: {'name': 'Prospector'},
        WorkforceType.FORESTER.value: {'name': 'Forester'},
        WorkforceType.FARMER.value: {'name': 'Farmer'},
        WorkforceType.MINER.value: {'name': 'Miner'},
        WorkforceType.RANCHER.value: {'name': 'Rancher'}
    }
    structure_settings = {
        StructureType.WAREHOUSE.value: {'name': 'Warehouse'},
        StructureType.FARM_ELEVATOR.value: {'name': 'Elevator'},
        StructureType.LOGGING.value: {'name': 'Logging'},
        StructureType.MINE.value: {'name': 'Mine'},
        StructureType.RANCH.value: {'name': 'Ranch'}
    }
    # technologies that all nations have from the start
    starting_technologies = [
        TechnologyType.ROAD_THROUGH_HILLS,
        TechnologyType.ROAD_THROUGH_PLAINS,
        TechnologyType.PROSPECTOR_WORK_MOUNTAIN,
        TechnologyType.PROSPECTOR_WORK_HILLS,
        TechnologyType.FORESTER_FOREST_LEVEL1,
        TechnologyType.FARMER_ORCHARD_LEVEL1,
        TechnologyType.FARMER_GRAIN_LEVEL1,
        TechnologyType.MINER_MINE_LEVEL1,
        TechnologyType.RANCHER_LIVESTOCK_LEVEL1,
        TechnologyType.RANCHER_WOOL_LEVEL1
    ]
    # workers that all nations have from the start
    starting_workforces = [
        WorkforceType.ENGINEER,
        WorkforceType.PROSPECTOR,
        WorkforceType.FARMER,
        WorkforceType.FORESTER,
        WorkforceType.MINER,
        WorkforceType.RANCHER
    ]
    rules = ScenarioRules.model_validate({
        'terrain_settings': as_records(terrain_settings),
        'terrain_resources_settings': as_records(terrain_resources_settings),
        'raw_resources_settings': as_records(raw_resources_settings),
        'material_settings': as_records(material_settings),
        'goods_settings': as_records(goods_settings),
        'workforce_settings': as_records(workforce_settings),
        'structure_settings': as_records(structure_settings),
        'starting_technologies': starting_technologies,
        'starting_workforces': starting_workforces,
    })

    # save
    file = paths.SCENARIO_RULESET_STANDARD_FILE
    print('write to {}'.format(file))
    json_files.write_as_json(file, rules.model_dump(mode='json'))
