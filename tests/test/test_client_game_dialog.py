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
Tests the size of game dialogs relative to their parent window.
"""

from PySide6 import QtCore, QtWidgets

from imperialism_remake.client.graphics.game_dialog import GameDialog


def _content(width: int, height: int) -> QtWidgets.QWidget:
    """
    A content widget with the given minimal size.
    """
    content = QtWidgets.QWidget()
    content.setMinimumSize(width, height)
    return content


def test_relative_size_follows_parent_window(qtbot) -> None:
    """
    The dialog gets the fraction of the size of the window it belongs to and keeps it.
    """
    main_window = QtWidgets.QWidget()
    qtbot.addWidget(main_window)
    main_window.resize(1200, 800)
    parent = QtWidgets.QWidget(main_window)
    dialog = GameDialog(parent, _content(10, 10), title='Dialog')

    dialog.set_relative_size(0.75)

    assert dialog.size() == QtCore.QSize(900, 600)
    assert dialog.minimumSize() == dialog.maximumSize()


def test_relative_size_not_below_content(qtbot) -> None:
    """
    A content that needs more space than the fraction gives keeps its minimal size.
    """
    main_window = QtWidgets.QWidget()
    qtbot.addWidget(main_window)
    main_window.resize(400, 300)
    dialog = GameDialog(main_window, _content(350, 280), title='Dialog')

    dialog.set_relative_size(0.75)

    assert dialog.size() == dialog.minimumSizeHint()
    assert dialog.width() >= 350 and dialog.height() >= 280


def test_relative_size_without_parent(qtbot) -> None:
    """
    Without a parent window the dialog gets the minimal size of its content.
    """
    dialog = GameDialog(None, _content(200, 100), title='Dialog')
    qtbot.addWidget(dialog)

    dialog.set_relative_size(0.75)

    assert dialog.size() == dialog.minimumSizeHint()
