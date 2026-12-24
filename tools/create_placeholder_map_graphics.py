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
Draws the placeholder graphics of the workers, structures, sea and some terrain resources on the main map until real
artwork exists. Every worker type gets its own clothing color, hat and tool, every structure its own simple building,
so they can be told apart on the map. Workers are frames of display.WORKFORCE_SIZE, the working animation has two of
them side by side. Structures are drawn in the size the map shows them, so they are not scaled. Coal, ore and oil are
drawn as symbols on the texture of the terrain they lie on. The sea gets faint waves that continue across tiles, and
the fish resource is drawn on that same sea texture. The cursors for a selected worker show its tool where it
can work, boot prints where it can only move to and a red cross where it can do neither.
"""

import math
import os
import random
import sys

from PySide6 import QtCore, QtGui

# file names, clothing color, hat color, hat brim width and tool of every worker type, as in the standard rules
WORKERS = {
    'engineer': ('#607d8b', '#455a64', 0, 'shovel'),
    'prospector': ('#c58b3a', '#6d4c41', 8, 'pan'),
    'farmer': ('#3f7fbf', '#e6c84f', 10, 'pitchfork'),
    'forester': ('#2e7d32', '#1b5e20', 0, 'axe'),
    'miner': ('#8d6e63', '#f2c12e', 0, 'pickaxe'),
    'rancher': ('#c62828', '#795548', 9, 'lasso'),
}

# tool angles in degrees (0 is upright, positive leans forward) for standing and the two working frames, the swing is
# mostly vertical (raised, then struck down to the ground) because a frame is too narrow for a tool held sideways
STAND_ANGLE = 15
DUTY_ANGLES = (5, 165)

# tools are drawn smaller than the figure would suggest, so that the struck down tool still fits into the frame
TOOL_SCALE = 0.7

# size of structure graphics, as large as fits into a tile without scaling (the frames of workers are 48x60)
STRUCTURE_SIZE = (64, 80)

# structures are moved up by this many pixels to end above the level badge in the lower, right corner of the tile
STRUCTURE_LIFT = 5

OUTLINE = QtGui.QColor('#202020')
SKIN = QtGui.QColor('#f0c8a0')
TROUSERS = QtGui.QColor('#4a3a2a')
METAL = QtGui.QColor('#9e9e9e')
WOOD = QtGui.QColor('#8d6e63')


def _painter(image: QtGui.QImage) -> QtGui.QPainter:
    """
    Start painting on an image with antialiasing and the common outline.

    Args:
        image: The image to paint on.

    Returns:
        The active painter, the caller ends it.
    """
    painter = QtGui.QPainter(image)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    painter.setPen(QtGui.QPen(OUTLINE, 1.5))
    return painter


def _empty_image(width: int, height: int) -> QtGui.QImage:
    """
    Create a transparent image.

    Args:
        width: Width in pixels.
        height: Height in pixels.

    Returns:
        The image.
    """
    image = QtGui.QImage(width, height, QtGui.QImage.Format.Format_ARGB32)
    image.fill(QtCore.Qt.GlobalColor.transparent)
    return image


def _draw_tool(painter: QtGui.QPainter, tool: str) -> None:
    """
    Draw a tool held at the origin, with the handle pointing up (negative y) and its head at y=-20.

    Args:
        painter: Painter with the origin in the hand of the worker.
        tool: Name of the tool.
    """
    painter.setBrush(WOOD)
    if tool == 'lasso':
        # a rope with a loop instead of a handle
        painter.setPen(QtGui.QPen(WOOD.darker(130), 2))
        painter.drawLine(QtCore.QPointF(0, 4), QtCore.QPointF(0, -14))
        painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QtCore.QRectF(-6, -26, 12, 12))
        painter.setPen(QtGui.QPen(OUTLINE, 1.5))
        return
    painter.drawRect(QtCore.QRectF(-1.5, -20, 3, 26))
    painter.setBrush(METAL)
    if tool == 'pickaxe':
        path = QtGui.QPainterPath(QtCore.QPointF(-10, -16))
        path.quadTo(QtCore.QPointF(0, -26), QtCore.QPointF(10, -16))
        path.quadTo(QtCore.QPointF(0, -22), QtCore.QPointF(-10, -16))
        painter.drawPath(path)
    elif tool == 'pitchfork':
        painter.drawRect(QtCore.QRectF(-6, -22, 12, 2.5))
        for x in (-6, -1.25, 3.5):
            painter.drawRect(QtCore.QRectF(x, -30, 2.5, 8))
    elif tool == 'axe':
        painter.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(1, -21), QtCore.QPointF(9, -25),
                                             QtCore.QPointF(10, -13), QtCore.QPointF(1, -15)]))
    elif tool == 'shovel':
        painter.drawRoundedRect(QtCore.QRectF(-4.5, -31, 9, 12), 2, 2)
    elif tool == 'pan':
        painter.setBrush(QtGui.QColor('#b08d57'))
        painter.drawEllipse(QtCore.QRectF(-8, -25, 16, 7))


def _draw_worker(painter: QtGui.QPainter, x: float, clothing: str, hat: str, brim: int, tool: str,
                 angle: float) -> None:
    """
    Draw one frame of a worker, a simple figure holding its tool in the right hand.

    Args:
        painter: The painter.
        x: Left edge of the frame.
        clothing: Color of the shirt.
        hat: Color of the hat.
        brim: Half width of the hat brim, 0 for a cap.
        tool: Name of the tool.
        angle: Angle of the tool in degrees, 0 is upright.
    """
    painter.save()
    painter.translate(x, 0)

    # shadow on the ground
    painter.setPen(QtCore.Qt.PenStyle.NoPen)
    painter.setBrush(QtGui.QColor(0, 0, 0, 70))
    painter.drawEllipse(QtCore.QRectF(12, 53, 24, 6))
    painter.setPen(QtGui.QPen(OUTLINE, 1.5))

    # legs and body
    painter.setBrush(TROUSERS)
    painter.drawRect(QtCore.QRectF(17.5, 37, 6, 18))
    painter.drawRect(QtCore.QRectF(24.5, 37, 6, 18))
    painter.setBrush(QtGui.QColor(clothing))
    painter.drawRoundedRect(QtCore.QRectF(16, 19, 16, 20), 4, 4)

    # the hand moves up when the tool is raised, so the arm follows the swing
    radians = math.radians(angle)
    hand = QtCore.QPointF(33 + 5 * math.sin(radians), 30 - 6 * math.cos(radians))

    # left arm hangs down, right arm reaches to the hand
    painter.setPen(QtGui.QPen(OUTLINE, 5.5, QtCore.Qt.PenStyle.SolidLine, QtCore.Qt.PenCapStyle.RoundCap))
    painter.drawLine(QtCore.QPointF(17, 23), QtCore.QPointF(14, 35))
    painter.drawLine(QtCore.QPointF(30, 23), hand)
    painter.setPen(QtGui.QPen(QtGui.QColor(clothing), 3, QtCore.Qt.PenStyle.SolidLine,
                              QtCore.Qt.PenCapStyle.RoundCap))
    painter.drawLine(QtCore.QPointF(17, 23), QtCore.QPointF(14, 35))
    painter.drawLine(QtCore.QPointF(30, 23), hand)
    painter.setPen(QtGui.QPen(OUTLINE, 1.5))

    # head and hat
    painter.setBrush(SKIN)
    painter.drawEllipse(QtCore.QPointF(24, 12), 6.5, 6.5)
    painter.setBrush(QtGui.QColor(hat))
    if brim:
        painter.drawRoundedRect(QtCore.QRectF(24 - brim, 7, 2 * brim, 3), 1.5, 1.5)
        painter.drawRoundedRect(QtCore.QRectF(19.5, 2.5, 9, 5.5), 2, 2)
    else:
        painter.drawChord(QtCore.QRectF(17, 3, 14, 12), 0, 180 * 16)

    # tool in the right hand
    painter.translate(hand)
    painter.rotate(angle)
    painter.scale(TOOL_SCALE, TOOL_SCALE)
    _draw_tool(painter, tool)

    painter.restore()


def create_worker_images(clothing: str, hat: str, brim: int, tool: str) -> tuple[QtGui.QImage, QtGui.QImage]:
    """
    Create the standing image and the two frames of the working animation of a worker type.

    Args:
        clothing: Color of the shirt.
        hat: Color of the hat.
        brim: Half width of the hat brim, 0 for a cap.
        tool: Name of the tool.

    Returns:
        The standing image and the working animation with the frames side by side.
    """
    from imperialism_remake.client.shell import display
    from imperialism_remake.config import paths

    width, height = display.WORKFORCE_SIZE
    stand = _empty_image(width, height)
    painter = _painter(stand)
    _draw_worker(painter, 0, clothing, hat, brim, tool, STAND_ANGLE)
    painter.end()

    on_duty = _empty_image(width * len(DUTY_ANGLES), height)
    painter = _painter(on_duty)
    for index, angle in enumerate(DUTY_ANGLES):
        _draw_worker(painter, index * width, clothing, hat, brim, tool, angle)
    painter.end()
    return stand, on_duty


def _roof(painter: QtGui.QPainter, left: float, right: float, eaves: float, top: float, color: str) -> None:
    """
    Draw a gable roof.

    Args:
        painter: The painter.
        left: Left end of the eaves.
        right: Right end of the eaves.
        eaves: Height of the eaves.
        top: Height of the ridge.
        color: Color of the roof.
    """
    painter.setBrush(QtGui.QColor(color))
    painter.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(left, eaves), QtCore.QPointF((left + right) / 2, top),
                                         QtCore.QPointF(right, eaves)]))


def _draw_warehouse(painter: QtGui.QPainter) -> None:
    """
    Draw a warehouse, a wide shed with a large door.

    Args:
        painter: The painter.
    """
    painter.setBrush(QtGui.QColor('#a1887f'))
    painter.drawRect(QtCore.QRectF(6, 30, 52, 28))
    _roof(painter, 2, 62, 30, 12, '#8d3b2f')
    painter.setBrush(QtGui.QColor('#5d4037'))
    painter.drawRect(QtCore.QRectF(24, 40, 16, 18))
    painter.drawLine(QtCore.QPointF(24, 40), QtCore.QPointF(40, 58))
    painter.drawLine(QtCore.QPointF(40, 40), QtCore.QPointF(24, 58))


def _draw_elevator(painter: QtGui.QPainter) -> None:
    """
    Draw a grain elevator, a tall silo next to a small building.

    Args:
        painter: The painter.
    """
    painter.setBrush(QtGui.QColor('#b0bec5'))
    painter.drawRect(QtCore.QRectF(36, 16, 20, 42))
    painter.drawChord(QtCore.QRectF(36, 8, 20, 16), 0, 180 * 16)
    for y in (26, 38, 50):
        painter.drawLine(QtCore.QPointF(36, y), QtCore.QPointF(56, y))
    painter.setBrush(QtGui.QColor('#d4a84b'))
    painter.drawRect(QtCore.QRectF(8, 36, 28, 22))
    _roof(painter, 5, 39, 36, 24, '#8d3b2f')
    painter.setBrush(QtGui.QColor('#5d4037'))
    painter.drawRect(QtCore.QRectF(17, 46, 9, 12))


def _draw_logging(painter: QtGui.QPainter) -> None:
    """
    Draw a logging camp, a hut next to a pile of logs.

    Args:
        painter: The painter.
    """
    painter.setBrush(QtGui.QColor('#8d6e63'))
    painter.drawRect(QtCore.QRectF(4, 34, 26, 24))
    _roof(painter, 2, 32, 34, 20, '#4e342e')
    painter.setBrush(QtGui.QColor('#3e2723'))
    painter.drawRect(QtCore.QRectF(13, 46, 8, 12))
    for cx, cy in ((36, 53), (46, 53), (56, 53), (41, 44), (51, 44), (46, 35)):
        painter.setBrush(QtGui.QColor('#d7b98e'))
        painter.drawEllipse(QtCore.QPointF(cx, cy), 4.8, 4.8)
        painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QtCore.QPointF(cx, cy), 2, 2)


def _draw_mine(painter: QtGui.QPainter) -> None:
    """
    Draw a mine, a timbered entrance in a hillside.

    Args:
        painter: The painter.
    """
    painter.setBrush(QtGui.QColor('#8d7b68'))
    hill = QtGui.QPainterPath(QtCore.QPointF(2, 58))
    hill.cubicTo(QtCore.QPointF(8, 20), QtCore.QPointF(52, 8), QtCore.QPointF(62, 58))
    hill.closeSubpath()
    painter.drawPath(hill)
    painter.setBrush(QtGui.QColor('#1e1e1e'))
    painter.drawRect(QtCore.QRectF(22, 36, 20, 22))
    painter.setPen(QtGui.QPen(QtGui.QColor('#6d4c41'), 4))
    painter.drawLine(QtCore.QPointF(22, 37), QtCore.QPointF(22, 58))
    painter.drawLine(QtCore.QPointF(42, 37), QtCore.QPointF(42, 58))
    painter.drawLine(QtCore.QPointF(18, 36), QtCore.QPointF(46, 36))
    painter.setPen(QtGui.QPen(OUTLINE, 1.5))


def _draw_ranch(painter: QtGui.QPainter) -> None:
    """
    Draw a ranch, a barn behind a fence.

    Args:
        painter: The painter.
    """
    painter.setBrush(QtGui.QColor('#b23a2e'))
    painter.drawRect(QtCore.QRectF(6, 28, 34, 30))
    _roof(painter, 3, 43, 28, 12, '#4e342e')
    painter.setBrush(QtGui.QColor('#f5f5f5'))
    painter.drawRect(QtCore.QRectF(16, 40, 14, 18))
    painter.drawLine(QtCore.QPointF(16, 40), QtCore.QPointF(30, 58))
    painter.drawLine(QtCore.QPointF(30, 40), QtCore.QPointF(16, 58))
    painter.setBrush(WOOD)
    for y in (44, 51):
        painter.drawRect(QtCore.QRectF(38, y, 24, 3))
    for x in (42, 50, 58):
        painter.drawRect(QtCore.QRectF(x, 40, 3.5, 18))


# file names of the structures, as in the standard rules, and how to draw them
STRUCTURES = {
    'engineer.warehouse': _draw_warehouse,
    'farmer.elevator': _draw_elevator,
    'forester.logging': _draw_logging,
    'miner.mine': _draw_mine,
    'rancher.ranch': _draw_ranch,
}


def create_structure_image(draw) -> QtGui.QImage:
    """
    Create the image of a structure. The buildings are drawn standing on the ground at y=58 and are moved up by
    STRUCTURE_LIFT, so the lower part stays free for the level badge that the map shows for upgradable structures.

    Args:
        draw: Function drawing the building with a painter.

    Returns:
        The image.
    """
    image = _empty_image(*STRUCTURE_SIZE)
    painter = _painter(image)
    painter.translate(0, -STRUCTURE_LIFT)
    draw(painter)
    painter.end()
    return image


# centers of the groups of symbols on a resource tile, spread out like the animals on the painted resource tiles
RESOURCE_GROUPS = ((22, 24), (57, 33), (31, 59))


def _draw_coal(painter: QtGui.QPainter, cx: float, cy: float) -> None:
    """
    Draw a small heap of coal lumps.

    Args:
        painter: The painter.
        cx: Horizontal center of the heap.
        cy: Vertical center of the heap.
    """
    lumps = ((-6, 3, '#262626'), (0, 4, '#1a1a1a'), (6, 3, '#303030'), (-3, -2, '#3a3a3a'), (3, -2, '#1f1f1f'),
             (0, -6, '#2c2c2c'))
    for dx, dy, color in lumps:
        painter.setBrush(QtGui.QColor(color))
        painter.drawEllipse(QtCore.QPointF(cx + dx, cy + dy), 4, 3.2)
    # a glint on the top lumps, so the heap reads as shiny coal and not as holes
    painter.setPen(QtCore.Qt.PenStyle.NoPen)
    painter.setBrush(QtGui.QColor(255, 255, 255, 110))
    for dx, dy in ((-4, -3), (1, -7), (2, 2)):
        painter.drawEllipse(QtCore.QPointF(cx + dx, cy + dy), 1.2, 0.8)
    painter.setPen(QtGui.QPen(OUTLINE, 1))


def _draw_ore(painter: QtGui.QPainter, cx: float, cy: float) -> None:
    """
    Draw a group of gray rocks with rust colored veins, gray to stand out from the brown hills.

    Args:
        painter: The painter.
        cx: Horizontal center of the group.
        cy: Vertical center of the group.
    """
    rocks = (((-9, 4), (-6, -3), (0, -1), (1, 5)), ((-1, 5), (1, -5), (7, -6), (10, 0), (8, 5)),
             ((-4, 6), (-3, 1), (2, 2), (3, 7)))
    painter.setBrush(QtGui.QColor('#9a9a9a'))
    for points in rocks:
        painter.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(cx + x, cy + y) for x, y in points]))
    painter.setPen(QtGui.QPen(QtGui.QColor('#c0602a'), 1.6, QtCore.Qt.PenStyle.SolidLine,
                              QtCore.Qt.PenCapStyle.RoundCap))
    for (x1, y1), (x2, y2) in (((-6, 1), (-2, 0)), ((3, -3), (7, -1)), ((5, 2), (7, 3)), ((-1, 4), (1, 4))):
        painter.drawLine(QtCore.QPointF(cx + x1, cy + y1), QtCore.QPointF(cx + x2, cy + y2))
    painter.setPen(QtGui.QPen(OUTLINE, 1))


def _draw_oil(painter: QtGui.QPainter, cx: float, cy: float) -> None:
    """
    Draw a pool of oil seeping out of the ground.

    Args:
        painter: The painter.
        cx: Horizontal center of the pool.
        cy: Vertical center of the pool.
    """
    painter.setBrush(QtGui.QColor('#121212'))
    painter.drawEllipse(QtCore.QPointF(cx, cy), 9, 5)
    painter.drawEllipse(QtCore.QPointF(cx + 7, cy + 3), 4, 2.5)
    painter.setPen(QtCore.Qt.PenStyle.NoPen)
    painter.setBrush(QtGui.QColor(255, 255, 255, 120))
    painter.drawEllipse(QtCore.QPointF(cx - 3, cy - 2), 3, 1.2)
    painter.setPen(QtGui.QPen(OUTLINE, 1))


# file names of the resources, as in the standard rules, the terrain they lie on (the editor sets it with the
# resource) and how to draw one group of their symbols
RESOURCES = {
    'resource.coal': ('terrain.hills.outer.png', _draw_coal),
    'resource.ore': ('terrain.hills.outer.png', _draw_ore),
    'resource.oil.outer': ('terrain.swamp.outer.png', _draw_oil),
}


def create_resource_image(terrain_file_name: str, draw) -> QtGui.QImage:
    """
    Create the image of a terrain resource. Resource images cover the whole tile, so the symbols are drawn on the
    texture of the terrain the resource lies on.

    Args:
        terrain_file_name: File name of the terrain texture in the terrain folder.
        draw: Function drawing one group of symbols with a painter at a center.

    Returns:
        The image, in the size of a tile.

    Raises:
        RuntimeError: Raised when the terrain texture cannot be loaded.
    """
    from imperialism_remake.client.shell import display
    from imperialism_remake.config import paths

    file_name = paths.extend(paths.GRAPHICS_TERRAINS_FOLDER, terrain_file_name)
    image = QtGui.QImage(file_name)
    if image.isNull():
        raise RuntimeError('Cannot load {}'.format(file_name))
    image = image.convertToFormat(QtGui.QImage.Format.Format_ARGB32)
    painter = _painter(image)
    painter.setPen(QtGui.QPen(OUTLINE, 1))
    for cx, cy in RESOURCE_GROUPS:
        draw(painter, cx, cy)
    painter.end()
    return image


# base color of the sea and the colors of the lighter and darker wave strokes on it
SEA_COLOR = '#abc6d9'
WAVE_COLORS = (QtGui.QColor(201, 218, 230, 170), QtGui.QColor(151, 178, 198, 150))

# number of wave strokes on a sea tile and the seed of their positions, so every run draws the same texture
WAVE_COUNT = 12
WAVE_SEED = 7

# fish on a fish tile: center of the body, color and whether it swims to the left
FISH = (((25, 21), '#5f7f99', False), ((56, 41), '#8fa9bb', True), ((23, 59), '#6f8fa8', False))


def create_sea_texture() -> QtGui.QImage:
    """
    Create the texture of the sea, faint wave strokes on the base color. Every second row of the map is shifted by half
    a tile, so the strokes are also drawn shifted by the offsets of the neighboring tiles: a stroke cut off at one
    edge continues on the neighbor and the sea has no seams between tiles.

    Returns:
        The texture, in the size of a tile.
    """
    from imperialism_remake.client.shell import display
    from imperialism_remake.config import paths

    size = display.TILE_SIZE
    image = _empty_image(size, size)
    image.fill(QtGui.QColor(SEA_COLOR))
    painter = QtGui.QPainter(image)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    # the neighbors to the left and right are a tile apart, those above and below half a tile shifted
    offsets = [(a * size + b * size / 2, b * size) for a in range(-2, 3) for b in range(-1, 2)]
    generator = random.Random(WAVE_SEED)
    for index in range(WAVE_COUNT):
        x, y = generator.uniform(0, size), generator.uniform(0, size)
        length, height = generator.uniform(8, 14), generator.uniform(1.5, 3)
        wave = QtGui.QPainterPath(QtCore.QPointF(x, y))
        wave.quadTo(QtCore.QPointF(x + length / 2, y - height), QtCore.QPointF(x + length, y))
        painter.setPen(QtGui.QPen(WAVE_COLORS[index % len(WAVE_COLORS)], 1.2, QtCore.Qt.PenStyle.SolidLine,
                                  QtCore.Qt.PenCapStyle.RoundCap))
        for dx, dy in offsets:
            painter.drawPath(wave.translated(dx, dy))
    painter.end()
    return image


def _draw_fish(painter: QtGui.QPainter, cx: float, cy: float, color: str, to_left: bool) -> None:
    """
    Draw a fish, seen from the side.

    Args:
        painter: The painter.
        cx: Horizontal center of the body.
        cy: Vertical center of the body.
        color: Color of the fish.
        to_left: Whether the fish swims to the left, otherwise it swims to the right.
    """
    painter.save()
    painter.translate(cx, cy)
    if to_left:
        painter.scale(-1, 1)
    painter.setPen(QtGui.QPen(QtGui.QColor('#425c75'), 1))
    painter.setBrush(QtGui.QColor(color))
    painter.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(-9, 0), QtCore.QPointF(-15, -6), QtCore.QPointF(-15, 6)]))
    painter.drawEllipse(QtCore.QPointF(1, 0), 11, 5.5)
    painter.setBrush(QtGui.QColor('#203040'))
    painter.drawEllipse(QtCore.QPointF(7, -1.5), 1, 1)
    painter.restore()


def create_fish_image() -> QtGui.QImage:
    """
    Create the image of the fish resource. Resource images cover the whole tile, so the fish are drawn on the texture
    of the sea and stay inside the tile.

    Returns:
        The image, in the size of a tile.
    """
    image = create_sea_texture()
    painter = _painter(image)
    for (cx, cy), color, to_left in FISH:
        _draw_fish(painter, cx, cy, color, to_left)
    painter.end()
    return image


# size of the cursors, the usual cursor size on desktops, the hot spot is in the center
CURSOR_SIZE = 32

# file names of the cursors shown where a worker can do its work, as in the standard rules, and the tool of the worker
CURSORS = {
    'cursor.engineer.build.construction': WORKERS['engineer'][3],
    'cursor.prospector.explore': WORKERS['prospector'][3],
    'cursor.farmer.build': WORKERS['farmer'][3],
    'cursor.forester.build': WORKERS['forester'][3],
    'cursor.miner.mine': WORKERS['miner'][3],
    'cursor.rancher.build': WORKERS['rancher'][3],
}

# file name of the cursor shown where a worker can only move to
MOVE_CURSOR = 'cursor.action.move'

# file name of the cursor shown where a worker can neither work nor move to
NOT_ALLOWED_CURSOR = 'cursor.action.not.allowed'


def _cursor_image() -> tuple[QtGui.QImage, QtGui.QPainter]:
    """
    Create a cursor image with a light disc as background, so the symbol on it can be seen on any terrain.

    Returns:
        The image and an active painter on it, the caller ends the painter.
    """
    image = _empty_image(CURSOR_SIZE, CURSOR_SIZE)
    painter = _painter(image)
    painter.setPen(QtCore.Qt.PenStyle.NoPen)
    painter.setBrush(QtGui.QColor(255, 255, 255, 150))
    center = CURSOR_SIZE / 2
    painter.drawEllipse(QtCore.QPointF(center, center), center - 0.5, center - 0.5)
    painter.setPen(QtGui.QPen(OUTLINE, 1.5))
    return image, painter


def create_tool_cursor(tool: str) -> QtGui.QImage:
    """
    Create the cursor showing the tool of a worker, shown where the worker can do its work.

    Args:
        tool: Name of the tool.

    Returns:
        The cursor image.
    """
    image, painter = _cursor_image()
    center = CURSOR_SIZE / 2
    # tools reach from y=6 below the hand to about y=-31 above it, the middle of that comes into the center
    painter.translate(center, center)
    painter.rotate(35)
    painter.scale(0.72, 0.72)
    painter.translate(0, 12)
    _draw_tool(painter, tool)
    painter.end()
    return image


def create_move_cursor() -> QtGui.QImage:
    """
    Create the cursor showing two boot prints, shown where a worker can only move to.

    Returns:
        The cursor image.
    """
    image, painter = _cursor_image()
    painter.setBrush(QtGui.QColor('#5d4037'))
    for x, y in ((10, 13), (19, 7)):
        painter.drawEllipse(QtCore.QRectF(x, y, 6, 9))
        painter.drawEllipse(QtCore.QRectF(x + 0.5, y + 10.5, 5, 5))
    painter.end()
    return image


def create_not_allowed_cursor() -> QtGui.QImage:
    """
    Create the cursor showing a red cross, shown where a worker can neither work nor move to.

    Returns:
        The cursor image.
    """
    image, painter = _cursor_image()
    lines = (QtCore.QLineF(9, 9, 23, 23), QtCore.QLineF(23, 9, 9, 23))
    # the red strokes over wider dark strokes give the cross the same outline as the other symbols
    for color, width in ((OUTLINE, 6.5), (QtGui.QColor('#d32f2f'), 4)):
        painter.setPen(QtGui.QPen(color, width, QtCore.Qt.PenStyle.SolidLine, QtCore.Qt.PenCapStyle.RoundCap))
        for line in lines:
            painter.drawLine(line)
    painter.end()
    return image


def run() -> None:
    """
    Draw all placeholder graphics and write them into the workforce, structure, resource, terrain and cursor folders
    of the map graphics.

    Raises:
        RuntimeError: Raised when an image cannot be written.
    """
    from imperialism_remake.client.shell import display
    from imperialism_remake.config import paths

    def save(image: QtGui.QImage, folder: str, name: str) -> None:
        """
        Write an image as PNG file.

        Args:
            image: The image.
            folder: Folder of the file.
            name: Name of the file.

        Raises:
            RuntimeError: Raised when the file cannot be written.
        """
        file_name = paths.extend(folder, name)
        if not image.save(file_name, 'PNG'):
            raise RuntimeError('Cannot write {}'.format(file_name))
        print('write to {}'.format(file_name))

    for name, (clothing, hat, brim, tool) in WORKERS.items():
        stand, on_duty = create_worker_images(clothing, hat, brim, tool)
        save(stand, paths.GRAPHICS_WORKFORCE_FOLDER, '{}.stand.png'.format(name))
        save(on_duty, paths.GRAPHICS_WORKFORCE_FOLDER, '{}.on_duty.png'.format(name))
    for name, draw in STRUCTURES.items():
        save(create_structure_image(draw), paths.GRAPHICS_STRUCTURE_FOLDER, '{}.png'.format(name))
    for name, (terrain_file_name, draw) in RESOURCES.items():
        save(create_resource_image(terrain_file_name, draw), paths.GRAPHICS_TERRAIN_RESOURCES_FOLDER,
             '{}.png'.format(name))
    for name, tool in CURSORS.items():
        save(create_tool_cursor(tool), paths.GRAPHICS_MAP_ICON_FOLDER, '{}.png'.format(name))
    save(create_move_cursor(), paths.GRAPHICS_MAP_ICON_FOLDER, '{}.png'.format(MOVE_CURSOR))
    save(create_not_allowed_cursor(), paths.GRAPHICS_MAP_ICON_FOLDER, '{}.png'.format(NOT_ALLOWED_CURSOR))
    save(create_sea_texture(), paths.GRAPHICS_TERRAINS_FOLDER, 'terrain.sea.png')
    save(create_fish_image(), paths.GRAPHICS_TERRAIN_RESOURCES_FOLDER, 'resource.fish.png')


if __name__ == '__main__':

    # add source directory to path if needed
    source_directory = os.path.realpath(
        os.path.join(os.path.abspath(os.path.dirname(__file__)), os.path.pardir, 'source'))
    if source_directory not in sys.path:
        sys.path.insert(0, source_directory)

    app = QtGui.QGuiApplication([])
    run()
