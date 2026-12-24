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
Layouts and helpers to arrange widgets.
"""

from PySide6 import QtCore, QtWidgets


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
