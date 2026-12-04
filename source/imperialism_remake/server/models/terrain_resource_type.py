"""
Provide terrain resource type functionality.

Copyright (c) 2026 The Imperialism Remake team
"""

# Imperialism remake
# Copyright (C) The remake team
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
from enum import Enum


class TerrainResourceType(Enum):
    """
    Represent terrain resource type.
    """
    GRAIN = 1
    ORCHARD = 2
    BUFFALO = 3
    COTTON = 4
    SHEEP = 5
    FOREST = 6
    SCRUBFOREST = 7
    OIL = 8
    COAL = 9
    ORE = 10
    HORSE = 11
