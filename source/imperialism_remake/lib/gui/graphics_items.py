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
Clickable and draggable items for graphics scenes and the order in which items are stacked.
"""

from PySide6 import QtCore, QtGui, QtWidgets

#: transparent pen
TRANSPARENT_PEN = QtGui.QPen(QtCore.Qt.GlobalColor.transparent)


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


ClickablePixmapItem = make_graphics_item_clickable(QtWidgets.QGraphicsPixmapItem)
ClickablePathItem = make_graphics_item_clickable(QtWidgets.QGraphicsPathItem)
DraggableRectItem = make_graphics_item_draggable(QtWidgets.QGraphicsRectItem)
