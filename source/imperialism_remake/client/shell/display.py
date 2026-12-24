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
Sizes and modes for displaying the game.
"""

from enum import unique

from imperialism_remake.lib.common import auto_enum

#: minimal screen resolution
MINIMAL_SCREEN_SIZE = (1024, 768)

TILE_SIZE = 80
WORKFORCE_SIZE = [48, 60]

PANEL_VIEW_WIDTH = 300


@unique
class OverviewMapMode(auto_enum.AutoNumberedEnum):
    """
    Overview map modes.
    """
    POLITICAL = ()
    GEOGRAPHICAL = ()
