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
Tests lib/gui/layouts
"""

import unittest

from PySide6 import QtCore, QtWidgets

from imperialism_remake.lib.gui import layouts


class TestRelativeLayout(unittest.TestCase):

    """
    Represent test relative layout.
    """
    def test_calculate_constraints(self) -> None:
        """
        Test calculate constraints.
        """
        parent = QtCore.QRect(10, 10, 1000, 500)
        size = QtCore.QSize(200, 100)

        constraint = layouts.RelativeLayoutConstraint().south(10).west(20)
        x, y = layouts.calculate_relative_position(parent, size, constraint)
        self.assertEqual((x, y), (30, 400))

        constraint = layouts.RelativeLayoutConstraint().north(30).east(40)
        x, y = layouts.calculate_relative_position(parent, size, constraint)
        self.assertEqual((x, y), (770, 40))

        constraint = layouts.RelativeLayoutConstraint().center_horizontal().center_vertical()
        x1, y1 = layouts.calculate_relative_position(parent, size, constraint)
        self.assertEqual((x1, y1), (410, 210))


def test_relative_layout_keeps_elements_inside_parent(qapp) -> None:
    """
    An element whose constraint would place it partly outside the parent is moved back inside, an element that fits
    keeps its position.
    """
    parent = QtWidgets.QWidget()
    layout = layouts.RelativeLayout(parent)

    outside = QtWidgets.QWidget()
    outside.resize(100, 50)
    # 30 pixels beyond the right and bottom border
    outside.layout_constraint = layouts.RelativeLayoutConstraint((1, -1, 30), (1, -1, 30))
    layout.addWidget(outside)

    inside = QtWidgets.QWidget()
    inside.resize(100, 50)
    inside.layout_constraint = layouts.RelativeLayoutConstraint().east(20).south(20)
    layout.addWidget(inside)

    layout.setGeometry(QtCore.QRect(0, 0, 400, 300))

    assert outside.geometry() == QtCore.QRect(300, 250, 100, 50)
    assert inside.geometry() == QtCore.QRect(280, 230, 100, 50)


if __name__ == '__main__':
    unittest.main()
