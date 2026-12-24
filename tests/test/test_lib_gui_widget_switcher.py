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
Tests switching between the widgets of a widget switcher, which shows the screens of the client.
"""

import pytest
import shiboken6
from PySide6 import QtWidgets

from imperialism_remake.lib.gui import widgets


@pytest.fixture
def parent(qtbot) -> QtWidgets.QWidget:
    """
    The widget whose content is switched.
    """
    parent = QtWidgets.QWidget()
    qtbot.addWidget(parent)
    return parent


def _content(parent: QtWidgets.QWidget) -> list[QtWidgets.QWidget]:
    """
    The widgets in the layout of the parent.
    """
    return [parent.layout().itemAt(index).widget() for index in range(parent.layout().count())]


def test_switch_replaces_and_deletes_previous_widget(qtbot, parent) -> None:
    """
    Every switch shows only the new widget and deletes the previous one.
    """
    switcher = widgets.WidgetSwitcher(parent)
    previous = None
    for _ in range(3):
        widget = QtWidgets.QWidget()
        switcher.switch(widget)

        assert _content(parent) == [widget]
        if previous is not None:
            qtbot.waitUntil(lambda: not shiboken6.isValid(previous))
        previous = widget


def test_show_keeps_previous_widget(qtbot, parent) -> None:
    """
    Showing another widget takes the previous one out of the layout without deleting it, so it can be shown again.
    """
    switcher = widgets.WidgetSwitcher(parent)
    first, second = QtWidgets.QWidget(), QtWidgets.QWidget()
    switcher.show(first)
    switcher.show(second)
    assert _content(parent) == [second]

    qtbot.wait(10)
    switcher.show(first)
    assert _content(parent) == [first]
