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
Widgets and helpers for actions and URLs.
"""

import os
from datetime import datetime

from PySide6 import QtCore, QtGui, QtWidgets


def make_widget_clickable(parent):
    """
    Takes any QtWidgets.QWidget derived class and emits a signal emitting on mousePressEvent.

    Args:
        parent: Value used for parent.

    Returns:
        Result produced by this operation.
    """

    # noinspection PyPep8Naming
    class ClickableWidgetSubclass(parent):
        """
        A widget that emits a clicked signal when the mouse is pressed.
        """

        #: signal
        clicked = QtCore.Signal(QtGui.QMouseEvent)

        def __init__(self, *args, **kwargs) -> None:
            """
            Initialize the instance.

            Args:
                *args: Value used for args.
                **kwargs: Value used for kwargs.
            """
            super().__init__(*args, **kwargs)

        def mousePressEvent(self, event):  # noqa: N802
            """
            Mouse has been pressed, process the event, then emit the signal.

            Args:
                event: Event handled by this method.
            """
            super().mousePressEvent(event)
            self.clicked.emit(event)

    return ClickableWidgetSubclass


def make_widget_draggable(parent):
    """
    Takes any QtWidgets.QWidget derived class and emits a signal on mouseMoveEvent emitting the position change since
    the last mousePressEvent. By default mouseMoveEvents are only invoked while the mouse is pressed. Therefore
    we can use it to listen to dragging or implement dragging.

    Args:
        parent: Value used for parent.

    Returns:
        Result produced by this operation.
    """

    # noinspection PyPep8Naming
    class DraggableWidgetSubclass(parent):
        """
        Draggable widget.
        """

        #: signal
        dragged = QtCore.Signal(QtCore.QPoint)

        def __init__(self, *args, **kwargs) -> None:
            """
            Initialize the instance.

            Args:
                *args: Value used for args.
                **kwargs: Value used for kwargs.
            """
            super().__init__(*args, **kwargs)
            self.position_on_click = None

        def mousePressEvent(self, event):  # noqa: N802
            """
            The mouse is now pressed. Store initial position on screen.

            Args:
                event: Event handled by this method.
            """
            self.position_on_click = event.globalPos()
            super().mousePressEvent(event)

        def mouseMoveEvent(self, event):  # noqa: N802
            """
            The mouse has moved. Calculate difference to previous position and emit signal dragged. Update position.

            Note: This slot is only called if the mouse is also pressed (see documentation).

            Args:
                event: Event handled by this method.
            """
            super().mouseMoveEvent(event)
            position_now = event.globalPos()
            self.dragged.emit(position_now - self.position_on_click)
            self.position_on_click = position_now

    return DraggableWidgetSubclass


#: QToolBar made draggable
DraggableToolBar = make_widget_draggable(QtWidgets.QToolBar)
ClickableWidget = make_widget_clickable(QtWidgets.QWidget)


class ClockLabel(QtWidgets.QLabel):
    """
    Just a clock label that shows hour : minute and updates itself every minute for as long as it lives.
    """

    def __init__(self, *args, **kwargs) -> None:
        """
        We initialize the timer and set the update interval (one minute) and start it and update the clock at least
        once.

        Args:
            *args: Value used for args.
            **kwargs: Value used for kwargs.
        """
        super().__init__(*args, **kwargs)

        # customize format if desired (https://docs.python.org/3/library/datetime.html#strftime-strptime-behavior)
        self.time_format = '%H:%M'

        # initial update
        self.update_clock()

        # create and start timer for all following updates
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.update_clock)
        self.timer.setInterval(60000)
        self.timer.start()

    def update_clock(self) -> None:
        """
        We get the time, format it and update the label text.
        """
        text = datetime.now().strftime(self.time_format)
        self.setText(text)


class WidgetSwitcher:
    """
    Holds a simple layout that can switch between widgets. No margins.
    """

    def __init__(self, parent) -> None:
        """
        Initialize the instance.

        Args:
            parent: Value used for parent.
        """
        self._layout = QtWidgets.QHBoxLayout(parent)
        self._layout.setContentsMargins(0, 0, 0, 0)

    def switch(self, widget) -> None:
        """
        Exchange content with a new widget.

        If there is a widget in the layout, remove it and delete it. Then add the new widget.
        This ensures that there is at most only one widget in the layout.

        Args:
            widget: Value used for widget.
        """

        self._remove_previous_widget(True)

        self._layout.addWidget(widget)

    def show(self, widget) -> None:
        """
        Perform the show operation.

        Args:
            widget: Value used for widget.
        """
        self._remove_previous_widget(False)

        self._layout.addWidget(widget)

    def _remove_previous_widget(self, destroy_flag) -> None:
        """
        Remove previous widget.

        Args:
            destroy_flag: Value used for destroy flag.
        """
        if self._layout.count() > 0:
            # get the widget first, the layout item does not exist anymore after the removal
            widget = self._layout.itemAt(self._layout.count() - 1).widget()
            self._layout.removeWidget(widget)
            if destroy_flag:
                widget.deleteLater()


def create_action(icon: QtGui.QIcon, text, parent: QtCore.QObject, trigger_connection=None, toggle_connection=None,
                  checkable: bool=False) -> QtGui.QAction:
    """
    Shortcut for creation of an action and wiring.

    trigger_connection is the slot if the triggered signal of the QAction is fired
    toggle_connection is the slot if the toggled signal of the QAction is fired

    Args:
        icon: Value used for icon.
        text: Value used for text.
        parent: Value used for parent.
        trigger_connection: Value used for trigger connection.
        toggle_connection: Value used for toggle connection.
        checkable: Value used for checkable.

    Returns:
        The action
    """
    action = QtGui.QAction(icon, text, parent)
    if trigger_connection is not None:
        action.triggered.connect(trigger_connection)
    if toggle_connection is not None:
        action.toggled.connect(toggle_connection)
    action.setCheckable(checkable)
    return action


def local_url(relative_path, fragment: str | None = None):
    """
    Some things have problems with URLs with relative paths, that's why we convert to absolute paths before.

    Args:
        relative_path: Value used for relative path.
        fragment: Optional part after the '#', for example the id of a section in a page.

    Returns:
        Result produced by this operation.
    """
    absolute_path = os.path.abspath(relative_path)
    url = QtCore.QUrl.fromLocalFile(absolute_path)
    if fragment:
        url.setFragment(fragment)
    return url
