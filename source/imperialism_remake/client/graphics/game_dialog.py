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
Graphics elements that are dependent on the tools and lib.graphics library, but not on any game specific (constants,
scenario or otherwise) logic. Therefore kind of a intermediate abstraction between the fully independent lib.graphics
module and the client game specific logic under folder client.
"""

import logging

from PySide6 import QtGui, QtCore, QtWidgets

from imperialism_remake.base import tools
from imperialism_remake.lib.gui import widgets

logger: logging.Logger = logging.getLogger(__name__)


class GameDialog(QtWidgets.QWidget):
    """
    Create a dialog (widget) with many pre-configured properties (modality, title, parent, content, help callback, ...
    Main property is the custom window frame that allows dragging around (on the title bar).

    Reference it in stylesheets with 'game-dialog'.
    """

    def __init__(self, parent, content, title=None, modal: bool=True, delete_on_close: bool=False, help_callback=None,
                 close_callback=None) -> None:
        # no frame but a standalone window
        """
        Initialize the instance.

        Args:
            parent: Value used for parent.
            content: Value used for content.
            title: Value used for title.
            modal: Value used for modal.
            delete_on_close: Value used for delete on close.
            help_callback: Value used for help callback.
            close_callback: Value used for close callback.
        """
        super().__init__(parent, QtCore.Qt.WindowType.FramelessWindowHint | QtCore.Qt.WindowType.Window)

        # we need this
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_StyledBackground)
        self.setObjectName('game-dialog')

        # should be deleted on close
        if delete_on_close:
            self.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose)

        # default state is Qt.NonModal
        if modal:
            self.setWindowModality(QtCore.Qt.WindowModality.WindowModal)

        # title bar
        title_bar = widgets.DraggableToolBar()
        title_bar.setIconSize(QtCore.QSize(20, 20))
        title_bar.setObjectName('game-dialog-titlebar')
        title_bar.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored, QtWidgets.QSizePolicy.Policy.Fixed)
        title_bar.dragged.connect(lambda delta: self.move(self.pos() + delta))

        # title in titlebar and close icon
        title = QtWidgets.QLabel(title)
        title.setObjectName('game-dialog-title')
        title_bar.addWidget(title)

        # spacer between titlebar and help/close cursors
        spacer = QtWidgets.QWidget()
        spacer.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Expanding)
        title_bar.addWidget(spacer)

        # if help call back is given, add help icon
        if help_callback:
            help_action = QtGui.QAction(tools.load_ui_icon('icon.help.svg'), 'Help', title_bar)
            help_action.triggered.connect(help_callback)
            title_bar.addAction(help_action)

        self.close_callback = close_callback
        # the close button always calls self.close (but in closeEvent we call the close callback if existing)
        close_action = QtGui.QAction(tools.load_ui_icon('icon.close.svg'), 'Close', title_bar)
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
