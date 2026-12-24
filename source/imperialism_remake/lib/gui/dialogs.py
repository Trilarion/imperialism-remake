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
A dialog with its own window frame.
"""

import logging

from PySide6 import QtGui, QtCore, QtWidgets

from imperialism_remake.lib.gui import widgets

logger: logging.Logger = logging.getLogger(__name__)


class FramelessDialog(QtWidgets.QWidget):
    """
    Create a dialog (widget) with many pre-configured properties (modality, title, parent, content, help callback, ...
    Main property is the custom window frame that allows dragging around (on the title bar).

    Reference it in stylesheets with its object name, the title bar with the object name followed by '-titlebar' and the
    title with the object name followed by '-title'.
    """

    def __init__(self, parent, content, help_icon: QtGui.QIcon, close_icon: QtGui.QIcon, title=None, modal: bool=True,
                 delete_on_close: bool=False, help_callback=None, close_callback=None,
                 object_name: str='frameless-dialog') -> None:
        """
        Initialize the instance.

        Args:
            parent: Value used for parent.
            content: Value used for content.
            help_icon: Icon of the help button.
            close_icon: Icon of the close button.
            title: Value used for title.
            modal: Value used for modal.
            delete_on_close: Value used for delete on close.
            help_callback: Value used for help callback.
            close_callback: Value used for close callback.
            object_name: Object name of the dialog.
        """
        # no frame but a standalone window
        super().__init__(parent, QtCore.Qt.WindowType.FramelessWindowHint | QtCore.Qt.WindowType.Window)

        # we need this
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_StyledBackground)
        self.setObjectName(object_name)

        # should be deleted on close
        if delete_on_close:
            self.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose)

        # default state is Qt.NonModal
        if modal:
            self.setWindowModality(QtCore.Qt.WindowModality.WindowModal)

        # title bar
        title_bar = widgets.DraggableToolBar()
        title_bar.setIconSize(QtCore.QSize(20, 20))
        title_bar.setObjectName(object_name + '-titlebar')
        title_bar.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored, QtWidgets.QSizePolicy.Policy.Fixed)
        title_bar.dragged.connect(lambda delta: self.move(self.pos() + delta))

        # title in titlebar and close icon
        title = QtWidgets.QLabel(title)
        title.setObjectName(object_name + '-title')
        title_bar.addWidget(title)

        # spacer between titlebar and help/close cursors
        spacer = QtWidgets.QWidget()
        spacer.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Expanding)
        title_bar.addWidget(spacer)

        # if help call back is given, add help icon
        if help_callback:
            help_action = QtGui.QAction(help_icon, 'Help', title_bar)
            help_action.triggered.connect(help_callback)
            title_bar.addAction(help_action)

        self.close_callback = close_callback
        # the close button always calls self.close (but in closeEvent we call the close callback if existing)
        close_action = QtGui.QAction(close_icon, 'Close', title_bar)
        close_action.triggered.connect(self.close)
        title_bar.addAction(close_action)

        # escape key for close
        action = QtGui.QAction(self)
        action.setShortcut(QtGui.QKeySequence('Escape'))
        action.triggered.connect(self.close)
        self.addAction(action)

        # layout is 2 pixel contents margin (border), title bar and content widget
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.addWidget(title_bar)
        layout.addWidget(content)

    def set_relative_size(self, fraction: float) -> None:
        """
        Fixes the size of the dialog to a fraction of the size of its parent window, but never below the minimal size
        of its content. For dialogs whose content changes and that should therefore not size themselves to it.

        Without a parent window the dialog gets its minimal size.

        Args:
            fraction: Fraction of the width and height of the parent window, between 0 and 1.
        """
        size = self.minimumSizeHint()
        parent = self.parentWidget()
        if parent:
            size = size.expandedTo(parent.window().size() * fraction)
        self.setFixedSize(size)

    def closeEvent(self, event: QtGui.QCloseEvent):  # noqa: N802
        """
        Can be used to prevent Alt+F4 or other automatic closes.

        Args:
            event: The close event
        """
        if self.close_callback and not self.close_callback(self):
            event.ignore()
