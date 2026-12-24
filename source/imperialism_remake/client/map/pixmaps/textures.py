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
File names of the pictures of terrains, resources, structures and workers and of the cursors for the work of workers.
"""

from imperialism_remake.domain.enums import StructureType, TerrainResourceType, TerrainType, WorkforceType

#: in paths.GRAPHICS_TERRAINS_FOLDER
TERRAINS = {
    TerrainType.SEA: 'terrain.sea.png',
    TerrainType.PLAIN: 'terrain.plains.png',
    TerrainType.HILLS: 'terrain.hills.outer.png',
    TerrainType.MOUNTAINS: 'terrain.mountains.outer.png',
    TerrainType.TUNDRA: 'terrain.tundra.outer.png',
    TerrainType.SWAMP: 'terrain.swamp.outer.png',
    TerrainType.DESERT: 'terrain.desert.outer.png'
}

#: in paths.GRAPHICS_TERRAIN_RESOURCES_FOLDER
TERRAIN_RESOURCES = {
    TerrainResourceType.GRAIN: 'resource.grain.outer.png',
    TerrainResourceType.ORCHARD: 'resource.orchard.outer.png',
    TerrainResourceType.BUFFALO: 'resource.buffalo.outer.png',
    TerrainResourceType.COTTON: 'resource.cotton.outer.png',
    TerrainResourceType.SHEEP: 'resource.sheep.outer.png',
    TerrainResourceType.FOREST: 'resource.forest.outer.png',
    TerrainResourceType.SCRUBFOREST: 'resource.scrubforest.outer.png',
    TerrainResourceType.OIL: 'resource.oil.outer.png',
    TerrainResourceType.COAL: 'resource.coal.png',
    TerrainResourceType.ORE: 'resource.ore.png',
    TerrainResourceType.HORSE: 'resource.horse.png',
    TerrainResourceType.FISH: 'resource.fish.png'
}

#: in paths.GRAPHICS_STRUCTURE_FOLDER
STRUCTURES = {
    StructureType.WAREHOUSE: 'engineer.warehouse.png',
    StructureType.FARM_ELEVATOR: 'farmer.elevator.png',
    StructureType.LOGGING: 'forester.logging.png',
    StructureType.MINE: 'miner.mine.png',
    StructureType.RANCH: 'rancher.ranch.png'
}

#: standing workers, in paths.GRAPHICS_WORKFORCE_FOLDER; drillers are not implemented yet
WORKERS_STANDING = {
    WorkforceType.ENGINEER: 'engineer.stand.png',
    WorkforceType.PROSPECTOR: 'prospector.stand.png',
    WorkforceType.FORESTER: 'forester.stand.png',
    WorkforceType.FARMER: 'farmer.stand.png',
    WorkforceType.MINER: 'miner.stand.png',
    WorkforceType.RANCHER: 'rancher.stand.png'
}

#: sprites of working workers, in paths.GRAPHICS_WORKFORCE_FOLDER
WORKERS_ON_DUTY = {
    WorkforceType.ENGINEER: 'engineer.on_duty.png',
    WorkforceType.PROSPECTOR: 'prospector.on_duty.png',
    WorkforceType.FORESTER: 'forester.on_duty.png',
    WorkforceType.FARMER: 'farmer.on_duty.png',
    WorkforceType.MINER: 'miner.on_duty.png',
    WorkforceType.RANCHER: 'rancher.on_duty.png'
}

#: cursors where a selected worker can work, in paths.GRAPHICS_MAP_ICON_FOLDER
WORK_CURSORS = {
    WorkforceType.ENGINEER: 'cursor.engineer.build.construction.png',
    WorkforceType.PROSPECTOR: 'cursor.prospector.explore.png',
    WorkforceType.FORESTER: 'cursor.forester.build.png',
    WorkforceType.FARMER: 'cursor.farmer.build.png',
    WorkforceType.MINER: 'cursor.miner.mine.png',
    WorkforceType.RANCHER: 'cursor.rancher.build.png'
}

#: cursors of all workers where the selected one can move or do nothing, in paths.GRAPHICS_MAP_ICON_FOLDER
MOVE_CURSOR = 'cursor.action.move.png'
NOT_ALLOWED_CURSOR = 'cursor.action.not.allowed.png'
