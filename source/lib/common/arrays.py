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
Multidimensional arrays.
"""


class List2D:
    """
    Implements an 2D array with getter and setter for two indices (x,y). Based on a list but with a mapping of the
    two-dimensional indices into a one-dimensional index.
    """

    def __init__(self, dimension) -> None:
        """
        Creates an empty array with a given 2D dimension (tuple - width/height).

        Args:
            dimension: Dimension
        """
        # create empty list
        size = dimension[0] * dimension[1]
        self._array = [0] * size
        # store dimension
        self.dimension = dimension

    def get(self, x, y):
        """
        Returns the element at position (x,y).

        Args:
            x: x position
            y: y position

        Returns:
            value
        """
        index = x + self.dimension[0] * y
        return self._array[index]

    def set(self, x, y, v) -> None:
        """
        Sets the element at position (x,y).

        Args:
            x: x position
            y: y position
            v: value
        """
        index = x + self.dimension[0] * y
        self._array[index] = v
