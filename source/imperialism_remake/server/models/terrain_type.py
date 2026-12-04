"""
Provide terrain type functionality.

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


class TerrainType(Enum):
    """
    Represent terrain type.
    """
    SEA = 0
    PLAIN = 1
    HILLS = 2
    MOUNTAINS = 3
    TUNDRA = 4
    SWAMP = 5
    DESERT = 6
