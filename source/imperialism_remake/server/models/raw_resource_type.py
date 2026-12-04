"""
Provide raw resource type functionality.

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


class RawResourceType(Enum):
    """
    Represent raw resource type.
    """
    APPLE = 1
    WHEAT = 2
    MEAT = 3
    FISH = 4
    WOOD = 5
    OIL = 6
    ORE = 7
    COAL = 8
    MONEY = 9
    WOOL = 10
    COTTON = 11
