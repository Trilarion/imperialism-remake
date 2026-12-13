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
Tests the description label of start screen map items.
"""

from PySide6 import QtGui, QtWidgets

from imperialism_remake.client.client.map_item import MapItem
from imperialism_remake.lib import qt


def test_description_label_fits_text_and_stays_centered(qapp, qtbot) -> None:
    """
    Showing a description resizes the label to its text and keeps it centered by the relative layout, hiding it
    shrinks the label again.
    """
    screen = QtWidgets.QWidget()
    qtbot.addWidget(screen)
    screen.resize(1000, 800)
    layout = qt.RelativeLayout(screen)

    label = QtWidgets.QLabel('')
    label.resize(0, 0)
    label.layout_constraint = qt.RelativeLayoutConstraint().center_horizontal().center_vertical()
    layout.addWidget(label)
    screen.show()

    scene = QtWidgets.QGraphicsScene(screen)
    map_item = MapItem(scene, QtGui.QPixmap(), label=label, description='Some description')

    map_item.show_description()
    assert label.width() > 0
    # the layout computes fractional positions for odd widths, allow one pixel of rounding
    qtbot.waitUntil(lambda: abs(label.x() + label.width() / 2 - 500) <= 1)

    map_item.hide_description()
    assert label.width() == 0
