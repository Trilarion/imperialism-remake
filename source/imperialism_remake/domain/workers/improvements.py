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
Which structures the workers build on resources, and the technologies they need for it.
"""

import dataclasses

from imperialism_remake.domain.enums import StructureType, TechnologyType, TerrainResourceType, WorkforceType


@dataclasses.dataclass(frozen=True)
class Improvement:
    """
    The structure a type of worker builds on some terrain resources and upgrades level by level.
    """

    structure_type: StructureType
    #: by terrain resource: the technologies needed for the levels, starting with level 1
    technologies: dict[TerrainResourceType, tuple[TechnologyType, ...]]
    #: whether the nation must have found the resource with a prospector
    needs_prospecting: bool = False

    @property
    def max_level(self) -> int:
        """
        Return the highest level of the structure.

        Returns:
            The level.
        """
        return max(map(len, self.technologies.values()))


_MINE_TECHNOLOGIES = (TechnologyType.MINER_MINE_LEVEL1, TechnologyType.MINER_MINE_LEVEL2,
                      TechnologyType.MINER_MINE_LEVEL3)

#: the improvements by type of worker, other workers do not improve resources
IMPROVEMENTS: dict[WorkforceType, Improvement] = {
    WorkforceType.FARMER: Improvement(StructureType.FARM_ELEVATOR, {
        TerrainResourceType.ORCHARD: (TechnologyType.FARMER_ORCHARD_LEVEL1, TechnologyType.FARMER_ORCHARD_LEVEL2,
                                      TechnologyType.FARMER_ORCHARD_LEVEL3),
        TerrainResourceType.GRAIN: (TechnologyType.FARMER_GRAIN_LEVEL1, TechnologyType.FARMER_GRAIN_LEVEL2,
                                    TechnologyType.FARMER_GRAIN_LEVEL3)}),
    WorkforceType.FORESTER: Improvement(StructureType.LOGGING, {
        TerrainResourceType.FOREST: (TechnologyType.FORESTER_FOREST_LEVEL1, TechnologyType.FORESTER_FOREST_LEVEL2,
                                     TechnologyType.FORESTER_FOREST_LEVEL3)}),
    WorkforceType.RANCHER: Improvement(StructureType.RANCH, {
        TerrainResourceType.SHEEP: (TechnologyType.RANCHER_WOOL_LEVEL1, TechnologyType.RANCHER_WOOL_LEVEL2,
                                    TechnologyType.RANCHER_WOOL_LEVEL3),
        TerrainResourceType.BUFFALO: (TechnologyType.RANCHER_LIVESTOCK_LEVEL1,
                                      TechnologyType.RANCHER_LIVESTOCK_LEVEL2,
                                      TechnologyType.RANCHER_LIVESTOCK_LEVEL3)}),
    WorkforceType.MINER: Improvement(StructureType.MINE, {
        TerrainResourceType.ORE: _MINE_TECHNOLOGIES,
        TerrainResourceType.COAL: _MINE_TECHNOLOGIES}, needs_prospecting=True),
}
