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
Tests the description of start screen map items and the subtitle of the start screen that shows it.
"""

from PySide6 import QtGui, QtWidgets

from imperialism_remake.base import constants
from imperialism_remake.client.client.client import create_start_screen_widget
from imperialism_remake.client.config import configuration
from imperialism_remake.lib.common import json_files
from imperialism_remake.lib.gui.described_pixmap_item import DescribedPixmapItem


def test_description_change_announces_and_clears_description(qapp) -> None:
    """
    Showing the description emits it, hiding it emits an empty string.
    """
    scene = QtWidgets.QGraphicsScene()
    map_item = DescribedPixmapItem(scene, QtGui.QPixmap(), description='Some description')
    received = []
    map_item.description_change.connect(received.append)

    map_item.show_description()
    map_item.hide_description()

    assert received == ['Some description', '']


def _start_screen(qtbot, width: int, height: int):
    """
    Creates and shows the start screen with the given size.

    Args:
        qtbot: Fixture that cleans up the screen after the test.
        width: Requested width of the screen.
        height: Requested height of the screen.

    Returns:
        The screen, its first map item and its subtitle label.
    """
    image_map = configuration.StartScreenMap.model_validate(
        json_files.read_as_json(constants.START_SCREEN_MAP_FILE)
    ).root
    screen = create_start_screen_widget({key: lambda: None for key in image_map})
    qtbot.addWidget(screen)
    screen.resize(width, height)
    screen.show()

    map_item = screen.findChild(QtWidgets.QGraphicsScene).findChildren(DescribedPixmapItem)[0]
    # the subtitle is the only label without text before hovering, the other one shows the version
    subtitle = next(label for label in screen.findChildren(QtWidgets.QLabel) if not label.text())
    return screen, map_item, subtitle


def test_start_screen_subtitle_fits_text_and_stays_centered(qapp, qtbot) -> None:
    """
    Hovering a map item shows the subtitle sized to its text and centered by the relative layout, leaving it hides
    the subtitle again.
    """
    screen, map_item, subtitle = _start_screen(qtbot, 1000, 800)
    assert not subtitle.isVisible()

    map_item.show_description()
    assert map_item.description in subtitle.text()
    assert subtitle.isVisible()
    assert subtitle.width() > 0
    # the layout computes fractional positions for odd widths, allow one pixel of rounding
    # the start image may widen the screen beyond the requested size
    qtbot.waitUntil(lambda: abs(subtitle.x() + subtitle.width() / 2 - screen.width() / 2) <= 1)

    map_item.hide_description()
    assert subtitle.text() == ''
    assert not subtitle.isVisible()


def test_start_screen_subtitle_stays_on_small_screen(qapp, qtbot) -> None:
    """
    On a screen only as high as the start image the subtitle is moved up so that it is shown in full.
    """
    screen, map_item, subtitle = _start_screen(qtbot, 1024, 768)
    assert screen.height() == 768

    map_item.show_description()

    qtbot.waitUntil(lambda: subtitle.height() > 0 and subtitle.geometry().bottom() < screen.height())
    assert screen.height() == 768
