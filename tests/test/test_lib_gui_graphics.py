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
Tests zooming, dragging and stacking in graphics scenes.
"""

import pytest
from PySide6 import QtCore, QtGui, QtWidgets

from imperialism_remake.lib.gui import graphics_items, graphics_views


@pytest.fixture
def view(qtbot) -> graphics_views.ZoomableGraphicsView:
    """
    A zoomable view of a scene that is larger than the view.
    """
    scene = QtWidgets.QGraphicsScene(0, 0, 1000, 1000)
    view = graphics_views.ZoomableGraphicsView(scene)
    # keep the scene as long as the view
    scene.setParent(view)
    qtbot.addWidget(view)
    view.resize(200, 200)
    return view


def _turn_wheel(view: graphics_views.ZoomableGraphicsView, horizontal: int, vertical: int) -> None:
    """
    Send a wheel event to the center of the view.
    """
    position = QtCore.QPointF(view.viewport().rect().center())
    event = QtGui.QWheelEvent(position, view.viewport().mapToGlobal(position), QtCore.QPoint(),
                              QtCore.QPoint(horizontal, vertical), QtCore.Qt.MouseButton.NoButton,
                              QtCore.Qt.KeyboardModifier.NoModifier, QtCore.Qt.ScrollPhase.NoScrollPhase, False)
    view.wheelEvent(event)


def test_wheel_zooms_in_and_out(view) -> None:
    """
    The wheel zooms by a fixed factor in both directions.
    """
    _turn_wheel(view, 0, 120)
    assert view.transform().m11() == pytest.approx(view.SCALE_DELTA_FACTOR)
    assert view.transform().m22() == pytest.approx(view.SCALE_DELTA_FACTOR)

    _turn_wheel(view, 0, -120)
    assert view.transform().m11() == pytest.approx(1)


@pytest.mark.parametrize('delta', [120, -120])
def test_zoom_stays_within_limits(view, delta) -> None:
    """
    Turning the wheel on and on stops before the minimal and maximal scale.
    """
    for _ in range(50):
        _turn_wheel(view, 0, delta)

    scale = view.transform().m11()
    assert view.MINIMAL_SCALE_FACTOR <= scale <= view.MAXIMAL_SCALE_FACTOR
    assert scale != pytest.approx(1)


def test_horizontal_wheel_does_not_zoom(view) -> None:
    """
    Moving the wheel sideways keeps the scale.
    """
    _turn_wheel(view, 120, 0)

    assert view.transform().m11() == 1


def test_draggable_item_reports_new_positions(qapp) -> None:
    """
    A draggable item can be moved with the mouse and emits every new position.
    """
    scene = QtWidgets.QGraphicsScene()
    item = graphics_items.DraggableRectItem(0, 0, 10, 10)
    scene.addItem(item)
    positions = []
    item.changed.connect(positions.append)

    item.setPos(5, 7)

    assert item.flags() & QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsMovable
    assert positions == [QtCore.QPointF(5, 7)]
    assert item.pos() == QtCore.QPointF(5, 7)


def test_floors_are_stacked_in_their_order(qapp) -> None:
    """
    Items get the number of their floor as z value, wherever the floor was inserted.
    """
    manager = graphics_items.ZStackingManager()
    middle = manager.new_floor()
    top = manager.new_floor()
    bottom = manager.new_floor(above=False)
    above_middle = manager.new_floor(middle)
    below_middle = manager.new_floor(middle, above=False)
    floors = [bottom, below_middle, middle, above_middle, top]
    items = []
    for floor in floors:
        pair = [QtWidgets.QGraphicsRectItem(), QtWidgets.QGraphicsRectItem()]
        for item in pair:
            floor.add_item(item)
        items.append(pair)

    manager.stack()

    assert [[item.zValue() for item in pair] for pair in items] == [[z, z] for z in range(5)]


def test_only_known_floors_and_graphics_items_are_accepted(qapp) -> None:
    """
    A floor of another manager and objects that are no graphics items are refused.
    """
    manager = graphics_items.ZStackingManager()
    with pytest.raises(RuntimeError):
        manager.new_floor(graphics_items.GraphicsItemSet())
    with pytest.raises(RuntimeError):
        manager.new_floor().add_item('item')
