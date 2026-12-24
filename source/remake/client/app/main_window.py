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
The window of the application.
"""

from PySide6 import QtCore, QtGui, QtWidgets


class MainWindow(QtWidgets.QWidget):
    """
    The application window. Closing it, with the exit of the start screen, its close button or Alt+F4, ends the client.
    """

    #: Emitted when the window closes, after event filters, such as the one of the editor, did not stop the close.
    closing = QtCore.Signal()

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:  # noqa: N802
        """
        The window closes.

        Args:
            event: The close event.
        """
        super().closeEvent(event)
        self.closing.emit()
