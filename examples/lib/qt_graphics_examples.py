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
Tests some of the generic graphics elements in lib/gui
"""

import os
import sys

from PySide6 import QtWidgets


class Window(QtWidgets.QWidget):
    """
    Represent window.
    """
    def __init__(self) -> None:
        """
        Initialize the instance.
        """
        super().__init__()
        self.resize(600, 400)
        self.setWindowTitle('Graphics Examples')
        # options layout
        layout_options = QtWidgets.QGridLayout()

        # show button
        button_show = QtWidgets.QPushButton()
        button_show.setText('Notification')
        button_show.clicked.connect(self.show_notification)

        # show button layout
        layout_show = QtWidgets.QHBoxLayout()
        layout_show.addStretch()
        layout_show.addWidget(button_show)

        # main layout
        layout_main = QtWidgets.QVBoxLayout()
        layout_main.addLayout(layout_options)
        layout_main.addStretch()
        layout_main.addLayout(layout_show)

        # set layout and notification
        self.setLayout(layout_main)

    def show_notification(self) -> None:
        """
        Show notification.
        """
        message = 'Test notification'
        self.notification = animations.Notification(self, message,
                                                    position_constraint=layouts.RelativeLayoutConstraint().center_horizontal().south(
                                                        20))
        self.notification.show()


if __name__ == '__main__':

    # add source directory to path if needed
    source_directory = os.path.realpath(
        os.path.join(os.path.abspath(os.path.dirname(__file__)), os.path.pardir, os.path.pardir, 'source'))
    if source_directory not in sys.path:
        sys.path.insert(0, source_directory)

    from imperialism_remake.lib.gui import animations, layouts

    app = QtWidgets.QApplication([])

    window = Window()
    window.show()

    app.exec()
