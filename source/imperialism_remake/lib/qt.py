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
Graphics (PySide6) based objects and algorithms that do not depend specifically on the project but only on PySide6.

Abstraction of the used elements in the project to achieve an intermediate layer and to minimize dependencies.
"""

import os
from datetime import datetime

from PySide6 import QtCore, QtGui, QtWidgets

# some constant expressions

#: transparent pen
TRANSPARENT_PEN = QtGui.QPen(QtCore.Qt.GlobalColor.transparent)


class RelativeLayoutConstraint:
    """
    Defines a relative position. The position depends on our own size, the parent rectangle and a constant offset.
    """

    def __init__(self, x=(0, 0, 0), y=(0, 0, 0)) -> None:
        """
        Initialize so that the new object would be placed with the left-top corner exactly at the left-top-corner
        of the parent, regardless of parent frame or own size.

        See also calculate_relative_position()

        Args:
            x: list of three factors (scaling of parents width, scaling of element width, horizontal offset)
            y: list of three factors (scaling of parents height, scaling of elements height, vertical offset)
        """
        self.x = x
        self.y = y

    def south(self, gap):
        """
        Aligns south (at the lower border) of the parent frame. Only affects the y position.

        Args:
            gap: Distance between the bottom of the element and the bottom of the parent. Can be negative.

        Returns:
            Returns itself for chained calls.
        """
        """

        """
        self.y = (1, -1, -gap)
        return self

    def north(self, gap):
        """
        Same as south, only towards the north (upper border). Only affects the y position.

        Args:
            gap: Distance between the top of the element and the top of the parent. Can be negative.

        Returns:
            Returns itself for chained calls.
        """
        self.y = (0, 0, gap)
        return self

    def west(self, gap):
        """
        Aligns west (to the left border) of the parent frame. Only affects the x position.

        Args:
            gap: Distance between left edge of the element and left edge of the parent. Can be negative.

        Returns:
            Returns itself for chained calls.
        """
        self.x = (0, 0, gap)
        return self

    def east(self, gap):
        """
        Same as west, only to the east (right border) of the parent frame. Only affects the x position.

        Args:
            gap: Distance between right edge of the element and right edge of the parent. Can be negative.

        Returns:
            Returns itself for chained calls.
        """
        """

        """
        self.x = (1, -1, -gap)
        return self

    def center_horizontal(self):
        """
        Centers the object horizontally, eg. the left upper corner of the element will be at the center of the
        parent frame horizontally and half the element size to the left, so the center of the element will exactly
        be at the center of the parent frame. Does not influence the vertical position.

        Returns:
            Result produced by this operation.
        """
        self.x = (0.5, -0.5, 0)
        return self

    def center_vertical(self):
        """
        Same as center horizontally (centerH) but in the vertical direction.

        Returns:
            Result produced by this operation.
        """
        self.y = (0.5, -0.5, 0)
        return self


def calculate_relative_position(parent_rect: QtCore.QRect, own_size: QtCore.QSize,
                                constraint: RelativeLayoutConstraint):
    """
    Calculates the position of the element, given its size, the position and size of the parent and a relative layout
    constraint. The position is the position of the parent plus the weighted size of the parent, the weighted size of
    the element and an offset. The weights and the offset are given by the constraint for each direction.

    Args:
        parent_rect: parent coordinates and size as rectangle
        own_size: size of the element (width and height)
        constraint: relative layout constraint to apply

    Returns:
        tuple of recommended x and y positions of the element
    """
    """
            Returns the left, upper corner of an object if the parent rectangle (QRect) is given and our own size (QSize)
            and a relative layout constraint (see RelativeLayoutConstraint).
    """
    x = (parent_rect.x()
         + constraint.x[0] * parent_rect.width()
         + constraint.x[1] * own_size.width()
         + constraint.x[2])
    y = (parent_rect.y()
         + constraint.y[0] * parent_rect.height()
         + constraint.y[1] * own_size.height()
         + constraint.y[2])
    return x, y


class RelativeLayout(QtWidgets.QLayout):
    """
    An implementation of QLayout working with RelativeLayoutConstraints so the position can be estimated by
    method calculate_relative_position()

    Note: No margins in this layout. The elements must have been set to their target size. The layout never resizes
    widgets, so widgets whose content changes must resize themselves (e.g. with adjustSize()). Elements that would
    stick out of the parent are moved back inside as far as they fit.
    """

    def __init__(self, *args) -> None:
        """
        Initialize the instance.

        Args:
            *args: Value used for args.
        """
        super().__init__(*args)
        self.setContentsMargins(0, 0, 0, 0)
        self.items = []

    def addItem(self, item: QtWidgets.QLayoutItem):  # noqa: N802
        """
        Only add items that have a layout_constraint attribute.

        Args:
            item: Item to be added, must have an attribute with name layout_constraint

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """

        if item.widget() is None or not hasattr(item.widget(), 'layout_constraint'):
            raise RuntimeError('Only add widgets (with attribute position_constraint).')
        self.items.append(item)

    def sizeHint(self):  # noqa: N802
        """
        In most cases the size is set externally, but we prefer at least the minimum size.

        Returns:
            Result produced by this operation.
        """
        return self.minimumSize()

    def setGeometry(self, rect: QtCore.QRect):  # noqa: N802
        """
        Layout the elements by calculating their relative position inside the parent, given the parents coordinates
        and the sizes of the elements. The width and height are not changed but the offset is computed according to
        the layout constraint and the parent size.

        Args:
            rect: Position and size of the parent.
        """
        for item in self.items:
            # uses the current widget size, this layout never resizes widgets, so widgets whose content changes must
            # resize themselves (e.g. with adjustSize())
            o_size = item.widget().size()

            c = item.widget().layout_constraint

            x, y = calculate_relative_position(rect, o_size, c)

            # keep the element inside the parent where it fits, an element that would stick out to the right or
            # bottom is moved back inside
            x = min(x, rect.x() + rect.width() - o_size.width())
            y = min(y, rect.y() + rect.height() - o_size.height())
            # setGeometry does respect negative upper left coordinates and sets them to zero, effectively cutting the
            # widgets position and affecting the size of the widget
            x = max(x, 0)
            y = max(y, 0)

            item.setGeometry(QtCore.QRect(x, y, o_size.width(), o_size.height()))

    def itemAt(self, index):  # noqa: N802
        """
        Returns an item (must be implemented).

        Args:
            index: Index of the item to be returned.

        Returns:
            Item to be returned.
        """
        if index < len(self.items):
            return self.items[index]
        else:
            return None

    def takeAt(self, index):  # noqa: N802
        """
        Pops an item (must be implemented).

        Args:
            index: Index of the item to be returned.

        Returns:
            Item to be returned.
        """
        return self.items.pop(index)

    def minimumSize(self):  # noqa: N802
        """
        Minimum size is the size so that every child is displayed in full with the offsets
        (see RelativeLayoutConstraint) however they could overlap.

        Returns:
            Result produced by this operation.
        """
        min_width = 0
        min_height = 0

        for item in self.items:
            o_size = item.widget().size()

            c = item.widget().layout_constraint
            gap_x = abs(c.x[2])
            gap_y = abs(c.y[2])

            min_width = max(min_width, o_size.width() + gap_x)
            min_height = max(min_height, o_size.height() + gap_y)

        return QtCore.QSize(min_width, min_height)


class Notification(QtCore.QObject):
    """
    Holding a small widget (notification), the fading animations and a position specifier together.

    Also has signals, currently only when finished. Connect to if you want to be notified of the ending.
    """

    #: signal, emits when the notification has finished displaying
    finished = QtCore.Signal()
    #: signal, emits when the notification has been clicked
    clicked = QtCore.Signal(QtGui.QMouseEvent)

    def __init__(self, parent: QtWidgets.QWidget, content, fade_duration=2000, stay_duration=2000,
                 position_constraint: RelativeLayoutConstraint = None) -> None:
        """
        and modifier 'notification'

        Args:
            parent: parent widget (QWidget)
            content: either a widget or a string (is then placed into a QLabel widget) style it with stylesheet
            fade_duration: duration of fade in/out in ms
            stay_duration: duration of stay in ms (if 0 stays forever)
            position_constraint: a RelativeLayoutConstraint to be used with method calculate_relative_position()
        """
        super().__init__()

        # create a clickable widget as standalone window and without a frame
        self.widget = ClickableWidget(parent, QtCore.Qt.WindowType.Window | QtCore.Qt.WindowType.FramelessWindowHint)

        # widget must be translucent, otherwise when setting semi-transparent background colors
        self.widget.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground)

        # connect widget clicked signal to our clicked signal
        self.widget.clicked.connect(self.clicked.emit)

        # replace content by QLabel if content is a string
        if isinstance(content, str):
            content = QtWidgets.QLabel(content)
            content.setObjectName('notification-label')

        # set background
        layout = QtWidgets.QVBoxLayout(self.widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(content)

        # fade animation
        self.fade = FadeAnimation(self.widget)
        self.fade.set_duration(fade_duration)

        # fading out and waiting for fading out makes only sense if a positive stay_duration has been given
        if stay_duration > 0:
            # when fade out has finished, emit finished
            self.fade.fadeout_finished.connect(self.finished.emit)

            # timer for fading out animation
            self.timer = QtCore.QTimer()
            self.timer.setSingleShot(True)
            self.timer.setInterval(stay_duration)
            self.timer.timeout.connect(self.fade.fadeout)

            # start the timer as soon as the fading in animation has finished
            self.fade.fadein_finished.connect(self.timer.start)

        # if given, set a position
        if parent is not None and position_constraint is not None:
            x, y = calculate_relative_position(parent.geometry(), content.sizeHint(), position_constraint)
            self.widget.move(QtCore.QPoint(x, y))

    def show(self) -> None:
        """
        Show and start fade in
        """
        self.widget.show()
        self.fade.fadein()


class FadeAnimation(QtCore.QObject):
    """
    Fade animation on a QtWidgets.QGraphicsItem. As usual a reference to an instance must be stored.
    """

    #: signal, fade in is finished
    fadein_finished = QtCore.Signal()
    #: signal, fade out is finished
    fadeout_finished = QtCore.Signal()

    def __init__(self, parent) -> None:
        """
        Create property animations, sets the opacity to zero initially.

        Args:
            parent: Value used for parent.

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        super().__init__()
        if isinstance(parent, QtWidgets.QGraphicsItem):
            # create opacity effect
            self.effect = QtWidgets.QGraphicsOpacityEffect()
            self.effect.setOpacity(0)
            parent.setGraphicsEffect(self.effect)
            self.fade = QtCore.QPropertyAnimation(self.effect, 'opacity'.encode())  # encode is utf-8 by default
        elif isinstance(parent, QtWidgets.QWidget):
            parent.setWindowOpacity(0)
            self.fade = QtCore.QPropertyAnimation(parent, 'windowOpacity'.encode())  # encode is utf-8 by default
        else:
            raise RuntimeError('Type of parameter must be QtWidgets.QGraphicsItem or QtWidgets.QWidget.')

        # set start and stop value
        self.fade.setStartValue(0)
        self.fade.setEndValue(1)
        self.fade.finished.connect(self.finished)

        self.forward = True

    def set_duration(self, duration) -> None:
        """
        Sets the duration in ms.

        Args:
            duration: Value used for duration.

        Returns:
            Result produced by this operation.
        """
        self.fade.setDuration(duration)

    def fadein(self) -> None:
        """
        Starts to fade in.
        """
        self.fade.setDirection(QtCore.QAbstractAnimation.Direction.Forward)
        self.forward = True
        self.fade.start()

    def fadeout(self) -> None:
        """
        Starts to fade out.
        """
        self.fade.setDirection(QtCore.QAbstractAnimation.Direction.Backward)
        self.forward = False
        self.fade.start()

    def finished(self) -> None:
        """
        Depending on the direction emit the appropriate signal.
        """
        if self.forward:
            self.fadein_finished.emit()
        else:
            self.fadeout_finished.emit()


class GraphicsItemSet:
    """
    A set of QGraphicsItem elements.
    Some collective actions are possible like setting a Z-value to each of them.
    """

    def __init__(self) -> None:
        """
        Initialize the instance.
        """
        self._content = set()

    def add_item(self, item: QtWidgets.QGraphicsItem) -> None:
        """
        Adds an item to the content list. Should be

        Args:
            item: Value used for item.

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        if not isinstance(item, QtWidgets.QGraphicsItem):
            raise RuntimeError('Expected instance of QGraphicsItem!')
        self._content.add(item)

    def set_zvalue(self, level) -> None:
        """
        Sets the z value of all items in the set.

        Args:
            level: Value used for level.

        Returns:
            Result produced by this operation.
        """
        for item in self._content:
            item.setZValue(level)


class ZStackingManager:
    """
    Puts several QtWidgets.QGraphicsItem into different sets (floors) and in the end sets their z-value so that lower
    floors have lower z-value.
    """

    def __init__(self) -> None:
        """
        Start with empty list of floors.
        """
        self._floors = []

    def new_floor(self, floor: GraphicsItemSet = None, above: bool=True):
        """
        Creates a new floor (set of items) and exposes it. Inserts the new floor either at the top (above is True)
        or at the bottom (above is False) or above or below a given floor.

        Args:
            floor: Value used for floor.
            above: Value used for above.

        Returns:
            Result produced by this operation.

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """

        # if a floor is given, it should exist
        if floor and floor not in self._floors:
            raise RuntimeError('Specified floor unknown!')
        if floor:
            # insert above or below the given floor
            insert_position = self._floors.index(floor) + (1 if above else 0)
        else:
            # insert at the end or the beginning of the floors
            insert_position = len(self._floors) if above else 0
        # create new floor, insert in list and return it
        new_floor = GraphicsItemSet()
        self._floors.insert(insert_position, new_floor)
        return new_floor

    def stack(self) -> None:
        """
        Set all items in the i-th floor to i (starting at 0).
        """
        for z in range(0, len(self._floors)):
            self._floors[z].set_zvalue(z)


class ZoomableGraphicsView(QtWidgets.QGraphicsView):
    """
    QtWidgets.QGraphicsView where you can zoom around the current mouse position with the mouse wheel.
    """

    #: Scaling increment/decrement factor
    SCALE_DELTA_FACTOR = 1.15
    ScaleDeltaFactor = SCALE_DELTA_FACTOR
    #: Minimal scaling factor
    MINIMAL_SCALE_FACTOR = 0.5
    MinimalScaleFactor = MINIMAL_SCALE_FACTOR
    #: Maximal scaling factor
    MAXIMAL_SCALE_FACTOR = 2
    MaximalScaleFactor = MAXIMAL_SCALE_FACTOR

    def __init__(self, *args, **kwargs) -> None:
        """
        Set the transformation anchor to below the current mouse position.

        Args:
            *args: Value used for args.
            **kwargs: Value used for kwargs.
        """
        super().__init__(*args, **kwargs)
        self.setTransformationAnchor(QtWidgets.QGraphicsView.ViewportAnchor.AnchorUnderMouse)

    def wheelEvent(self, event):  # noqa: N802
        """
        Upon a wheel event, change the zoom.

        Args:
            event: Event handled by this method.
        """
        current_scale = self.transform().m11()  # horizontal scaling factor = vertical scaling factor
        if event.delta() > 0:
            # we are zooming in
            f = ZoomableGraphicsView.SCALE_DELTA_FACTOR
            if current_scale * f > ZoomableGraphicsView.MAXIMAL_SCALE_FACTOR:
                return
        else:
            # we are zooming out
            f = 1 / ZoomableGraphicsView.SCALE_DELTA_FACTOR
            if current_scale * f < ZoomableGraphicsView.MINIMAL_SCALE_FACTOR:
                return
        # scale
        self.scale(f, f)

        super().wheelEvent(event)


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


class ClickableGraphicsItemSignaller(QtCore.QObject):
    """
    Clickable GraphicsItem, helper object.
    """

    #: signal
    entered = QtCore.Signal(QtWidgets.QGraphicsSceneHoverEvent)
    #: signal
    left = QtCore.Signal(QtWidgets.QGraphicsSceneHoverEvent)
    #: signal
    clicked = QtCore.Signal(QtWidgets.QGraphicsSceneMouseEvent)

    def __init__(self) -> None:
        """
        Initialize the instance.
        """
        super().__init__()


# noinspection PyPep8Naming
def make_graphics_item_clickable(parent):
    """
    Takes a QtWidgets.QGraphicsItem and adds signals for entering, leaving and clicking on the item. For this the item
    must have setAcceptHoverEvents and it must also inherit from QObject to have signals. Only use it when really
    needed because there is some performance hit attached.

    Args:
        parent: Value used for parent.

    Returns:
        Result produced by this operation.
    """

    # class ClickableGraphicsItem(parent, QtCore.QObject):
    # noinspection PyPep8Naming
    class ClickableGraphicsItem(parent):
        """
        Clickable GraphicsItem
        """

        def __init__(self, *args, **kwargs) -> None:
            """
            QGraphicsItems by default do not accept hover events or accept mouse buttons (for performance reasons).
            So we need to turn both on.

            Args:
                *args: Value used for args.
                **kwargs: Value used for kwargs.
            """
            parent.__init__(self, *args, **kwargs)
            #           QtCore.QObject.__init__(self)
            self.parent = parent
            self.setAcceptHoverEvents(True)
            self.setAcceptedMouseButtons(QtCore.Qt.MouseButton.LeftButton)
            self.signaller = ClickableGraphicsItemSignaller()

        def hoverEnterEvent(self, event):  # noqa: N802
            """
            Emit the entered signal after default handling.

            Args:
                event: Event handled by this method.
            """
            self.parent.hoverEnterEvent(self, event)
            self.signaller.entered.emit(event)

        def hoverLeaveEvent(self, event):  # noqa: N802
            """
            Emit the left signal after default handling.

            Args:
                event: Event handled by this method.
            """
            self.parent.hoverLeaveEvent(self, event)
            self.signaller.left.emit(event)

        def mousePressEvent(self, event):  # noqa: N802
            """
            Emit the clicked signal after default handling.

            Args:
                event: Event handled by this method.
            """
            self.parent.mousePressEvent(self, event)
            self.signaller.clicked.emit(event)

    return ClickableGraphicsItem


# noinspection PyPep8Naming
def make_graphics_item_draggable(parent):
    """
    Takes a QtWidgets.QGraphicsItem and adds signals for dragging the object around. For this the item must have the
    ItemIsMovable and ItemSendsScenePositionChanges flags set. Only use it when really needed because there is
    some performance hit attached.

    Args:
        parent: Value used for parent.

    Returns:
        Result produced by this operation.
    """

    # noinspection PyPep8Naming
    class DraggableGraphicsItem(parent, QtCore.QObject):
        """
        Draggable GraphicsItem.
        """
        changed = QtCore.Signal(object)

        def __init__(self, *args, **kwargs) -> None:
            """
            By default QGraphicsItems are not movable and also do not emit signals when the position is changed for
            performance reasons. We need to turn this on.

            Args:
                *args: Value used for args.
                **kwargs: Value used for kwargs.
            """
            parent.__init__(self, *args, **kwargs)
            self.parent = parent
            QtCore.QObject.__init__(self)

            self.setFlags(QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsMovable
                          | QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemSendsScenePositionChanges)

        def itemChange(self, change, value):  # noqa: N802
            """
            Catch all item position changes and emit the changed signal with the value (which will be the position).

            Args:
                change: Value used for change.
                value: Value used for value.

            Returns:
                Result produced by this operation.
            """
            if change == QtWidgets.QGraphicsItem.GraphicsItemChange.ItemPositionChange:
                self.changed.emit(value)

            return parent.itemChange(self, change, value)

    return DraggableGraphicsItem


# some classes we need (just to make the naming clear), Name will be used in Stylesheet selectors

#: QToolBar made draggable
DraggableToolBar = make_widget_draggable(QtWidgets.QToolBar)
ClickableWidget = make_widget_clickable(QtWidgets.QWidget)
make_GraphicsItem_clickable = make_graphics_item_clickable
make_GraphicsItem_draggable = make_graphics_item_draggable

ClickablePixmapItem = make_graphics_item_clickable(QtWidgets.QGraphicsPixmapItem)
ClickablePathItem = make_graphics_item_clickable(QtWidgets.QGraphicsPathItem)
DraggableRectItem = make_graphics_item_draggable(QtWidgets.QGraphicsRectItem)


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


def wrap_in_boxlayout(items, horizontal: bool=True, add_stretch: bool=True) -> QtWidgets.QBoxLayout:
    """
    Wraps widgets or layouts in a horizontal or vertical QBoxLayout.

    Args:
        items: Single widgets or list of widgets to wrap.
        horizontal: If True horizontal box layout, otherwise vertical.
        add_stretch: If True adds a stretch at the end.

    Returns:
        The box layout.
    """
    if horizontal:
        layout = QtWidgets.QHBoxLayout()
    else:
        layout = QtWidgets.QVBoxLayout()
    if isinstance(items, (list, tuple)):
        for item in items:
            layout.addWidget(item)
    else:
        layout.addWidget(items)
    if add_stretch:
        layout.addStretch()
    return layout


def wrap_in_groupbox(item, title) -> QtWidgets.QGroupBox:
    """
    Shortcut for putting a widget or a layout into a QGroupBox (with a title). Returns the group box.

    Args:
        item: Widget or Layout to wrap.
        title: Title string of the group box.

    Returns:
        Group box
    """
    box = QtWidgets.QGroupBox(title)
    if isinstance(item, QtWidgets.QWidget):
        # we use a standard BoxLayout
        layout = QtWidgets.QVBoxLayout(box)
        layout.addWidget(item)
    elif isinstance(item, QtWidgets.QLayout):
        box.setLayout(item)
    return box


class FitSceneInViewGraphicsView(QtWidgets.QGraphicsView):
    """
    Extension of QGraphicsView that fits the scene rectangle of the scene into the view when the view is shown.
    This avoids problems with the size of the view different before any layout can take place and therefore
    fitInView failing.
    """

    def __init__(self, *args, **kwargs) -> None:
        """
        Initialize the instance.

        Args:
            *args: Value used for args.
            **kwargs: Value used for kwargs.
        """
        super().__init__(*args, **kwargs)

    def resizeEvent(self, event: QtGui.QResizeEvent):  # noqa: N802
        """
        The view is resized. We need to fit the scene rectangle into the view without distorting the scene proportions.
        We also need to center on the center in order to keep the scene centered.

        Args:
            event: Event handled by this method.
        """
        super().resizeEvent(event)
        scene_rect = self.sceneRect()
        self.fitInView(scene_rect, QtCore.Qt.AspectRatioMode.KeepAspectRatio)
        self.centerOn(scene_rect.center())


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
