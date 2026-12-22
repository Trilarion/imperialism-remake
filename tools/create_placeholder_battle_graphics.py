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
Draws the placeholder graphics of the battle prototype's user interface (prototypes/battle/data/graphics/ui), which
replace images of unknown origin. The background is a seamless tile of a riveted metal plate, the buttons for auto
combat, retreat and next target get simple symbols, and the result window gets a victory and a defeat banner without
text, because the window shows the text itself.
"""

import math
import os
import random

from PySide6 import QtCore, QtGui

# folder of the battle prototype's user interface graphics
UI_FOLDER = os.path.join(os.path.abspath(os.path.dirname(__file__)), os.path.pardir, 'prototypes', 'battle', 'data',
                         'graphics', 'ui')

# size of the background tile, the rivet spacing divides it so that the tiles join without seams
BACKGROUND_SIZE = 512
RIVET_SPACING = 128

# size of the button symbols, the prototype shows them at about 40 to 80 pixels
BUTTON_SIZE = 128

# size of the result banners, as the result window shows them
BANNER_SIZE = (640, 220)

OUTLINE = QtGui.QColor('#202020')
GOLD = QtGui.QColor('#e0b030')
STEEL = QtGui.QColor('#c8ccd0')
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
    painter.setPen(QtGui.QPen(OUTLINE, 3))
    return painter


def _transparent_image(width: int, height: int) -> QtGui.QImage:
    """
    Create an empty image with transparent background.

    Args:
        width: Width of the image.
        height: Height of the image.

    Returns:
        The image.
    """
    image = QtGui.QImage(width, height, QtGui.QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(QtCore.Qt.GlobalColor.transparent)
    return image


def _round_pen(color: QtGui.QColor, width: float) -> QtGui.QPen:
    """
    Create a pen with round caps and joins.

    Args:
        color: Color of the pen.
        width: Width of the pen.

    Returns:
        The pen.
    """
    return QtGui.QPen(color, width, QtCore.Qt.PenStyle.SolidLine, QtCore.Qt.PenCapStyle.RoundCap,
                      QtCore.Qt.PenJoinStyle.RoundJoin)


def _draw_rivet(painter: QtGui.QPainter, center: QtCore.QPointF) -> None:
    """
    Draw a rivet head lit from the upper left, with a shadow to the lower right.

    Args:
        painter: The active painter.
        center: Center of the rivet.
    """
    radius = 17
    painter.setPen(QtCore.Qt.PenStyle.NoPen)
    painter.setBrush(QtGui.QColor(0, 0, 0, 90))
    painter.drawEllipse(center + QtCore.QPointF(4, 4), radius, radius)
    gradient = QtGui.QRadialGradient(center + QtCore.QPointF(-6, -6), radius * 1.6)
    gradient.setColorAt(0, QtGui.QColor('#a08068'))
    gradient.setColorAt(1, QtGui.QColor('#4a3628'))
    painter.setBrush(gradient)
    painter.setPen(QtGui.QPen(QtGui.QColor('#33261c'), 1.5))
    painter.drawEllipse(center, radius, radius)


def create_background() -> QtGui.QImage:
    """
    Draw the background of the battle window, a brown metal plate with a row of rivets near the top and the bottom
    edge and fine rust speckles. Speckles near an edge are repeated on the opposite edge so that the tiles join
    without seams.

    Returns:
        The background tile.
    """
    size = BACKGROUND_SIZE
    image = QtGui.QImage(size, size, QtGui.QImage.Format.Format_RGB32)
    image.fill(QtGui.QColor('#6b5442'))
    painter = _painter(image)

    # fixed seed, so that the tile is the same at every run
    rng = random.Random(1)
    painter.setPen(QtCore.Qt.PenStyle.NoPen)
    for _ in range(2500):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        radius = rng.uniform(0.8, 2.5)
        if rng.random() < 0.5:
            color = QtGui.QColor(140, 100, 70, rng.randint(40, 110))
        else:
            color = QtGui.QColor(60, 45, 35, rng.randint(40, 110))
        painter.setBrush(color)
        for dx in (-size, 0, size):
            for dy in (-size, 0, size):
                painter.drawEllipse(QtCore.QPointF(x + dx, y + dy), radius, radius)

    # the bands with the rivets are a separate, slightly darker plate over the main plate
    band = 72
    painter.setBrush(QtGui.QColor(0, 0, 0, 35))
    painter.drawRect(QtCore.QRectF(0, 0, size, band))
    painter.drawRect(QtCore.QRectF(0, size - band, size, band))
    painter.setPen(QtGui.QPen(QtGui.QColor(30, 22, 16, 160), 2))
    for y in (band, size - band):
        painter.drawLine(QtCore.QLineF(0, y, size, y))

    for y in (band / 2, size - band / 2):
        for x in range(RIVET_SPACING // 2, size, RIVET_SPACING):
            _draw_rivet(painter, QtCore.QPointF(x, y))
    painter.end()
    return image


def _draw_sabre(painter: QtGui.QPainter, angle: float) -> None:
    """
    Draw a sabre centered in the button symbol, rotated around the center.

    Args:
        painter: The active painter.
        angle: Rotation in degrees, 0 points the blade upwards.
    """
    painter.save()
    painter.translate(BUTTON_SIZE / 2, BUTTON_SIZE / 2 + 8)
    painter.rotate(angle)
    blade = QtGui.QPainterPath(QtCore.QPointF(-4, 22))
    blade.quadTo(QtCore.QPointF(-6, -20), QtCore.QPointF(6, -58))
    blade.quadTo(QtCore.QPointF(5, -20), QtCore.QPointF(4, 22))
    blade.closeSubpath()
    painter.setPen(QtGui.QPen(OUTLINE, 3))
    painter.setBrush(STEEL)
    painter.drawPath(blade)
    painter.setBrush(GOLD)
    painter.drawRoundedRect(QtCore.QRectF(-14, 20, 28, 7), 3, 3)
    painter.setBrush(WOOD)
    painter.drawRoundedRect(QtCore.QRectF(-4.5, 27, 9, 20), 3, 3)
    painter.setBrush(GOLD)
    painter.drawEllipse(QtCore.QPointF(0, 50), 5, 5)
    painter.restore()


def _star_path(center: QtCore.QPointF, outer: float, inner: float) -> QtGui.QPainterPath:
    """
    Create the path of a five-pointed star with one point upwards.

    Args:
        center: Center of the star.
        outer: Radius of the points.
        inner: Radius of the notches between the points.

    Returns:
        The path.
    """
    path = QtGui.QPainterPath()
    for index in range(10):
        radius = outer if index % 2 == 0 else inner
        angle = math.radians(-90 + 36 * index)
        point = center + QtCore.QPointF(radius * math.cos(angle), radius * math.sin(angle))
        if index == 0:
            path.moveTo(point)
        else:
            path.lineTo(point)
    path.closeSubpath()
    return path


def create_auto_combat_symbol() -> QtGui.QImage:
    """
    Draw the symbol of the auto combat button, two crossed sabres under a star.

    Returns:
        The symbol.
    """
    image = _transparent_image(BUTTON_SIZE, BUTTON_SIZE)
    painter = _painter(image)
    _draw_sabre(painter, -40)
    _draw_sabre(painter, 40)
    painter.setPen(QtGui.QPen(OUTLINE, 3, QtCore.Qt.PenStyle.SolidLine, QtCore.Qt.PenCapStyle.RoundCap,
                              QtCore.Qt.PenJoinStyle.RoundJoin))
    painter.setBrush(GOLD)
    painter.drawPath(_star_path(QtCore.QPointF(BUTTON_SIZE / 2, 22), 18, 7.5))
    painter.end()
    return image


def create_retreat_symbol() -> QtGui.QImage:
    """
    Draw the symbol of the retreat button, a white flag on a pole over an arrow pointing back (left).

    Returns:
        The symbol.
    """
    image = _transparent_image(BUTTON_SIZE, BUTTON_SIZE)
    painter = _painter(image)

    # pole
    painter.setPen(_round_pen(OUTLINE, 9))
    painter.drawLine(QtCore.QLineF(100, 14, 100, 116))
    painter.setPen(_round_pen(WOOD, 4.5))
    painter.drawLine(QtCore.QLineF(100, 14, 100, 116))

    # white flag waving to the left
    flag = QtGui.QPainterPath(QtCore.QPointF(97, 18))
    flag.cubicTo(QtCore.QPointF(78, 8), QtCore.QPointF(58, 30), QtCore.QPointF(30, 18))
    flag.lineTo(QtCore.QPointF(30, 56))
    flag.cubicTo(QtCore.QPointF(58, 68), QtCore.QPointF(78, 46), QtCore.QPointF(97, 56))
    flag.closeSubpath()
    painter.setPen(_round_pen(OUTLINE, 3))
    painter.setBrush(QtGui.QColor('#f4f4f0'))
    painter.drawPath(flag)

    # arrow pointing back
    arrow = QtGui.QPainterPath(QtCore.QPointF(86, 82))
    arrow.lineTo(QtCore.QPointF(42, 82))
    arrow.lineTo(QtCore.QPointF(42, 70))
    arrow.lineTo(QtCore.QPointF(14, 91))
    arrow.lineTo(QtCore.QPointF(42, 112))
    arrow.lineTo(QtCore.QPointF(42, 100))
    arrow.lineTo(QtCore.QPointF(86, 100))
    arrow.closeSubpath()
    painter.setBrush(QtGui.QColor('#c62828'))
    painter.drawPath(arrow)
    painter.end()
    return image


def create_target_symbol() -> QtGui.QImage:
    """
    Draw the symbol of the next target button, a crosshair of two rings, four ticks and a center dot.

    Returns:
        The symbol.
    """
    image = _transparent_image(BUTTON_SIZE, BUTTON_SIZE)
    painter = _painter(image)
    center = QtCore.QPointF(BUTTON_SIZE / 2, BUTTON_SIZE / 2)
    painter.setPen(_round_pen(OUTLINE, 7))
    painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
    painter.drawEllipse(center, 46, 46)
    painter.drawEllipse(center, 28, 28)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        painter.drawLine(center + QtCore.QPointF(dx * 16, dy * 16), center + QtCore.QPointF(dx * 60, dy * 60))
    painter.setPen(QtCore.Qt.PenStyle.NoPen)
    painter.setBrush(QtGui.QColor('#c62828'))
    painter.drawEllipse(center, 7, 7)
    painter.end()
    return image


def _banner(top: str, bottom: str) -> tuple[QtGui.QImage, QtGui.QPainter]:
    """
    Create a result banner with a vertical gradient as background.

    Args:
        top: Color at the top.
        bottom: Color at the bottom.

    Returns:
        The banner and the active painter on it, the caller ends the painter.
    """
    width, height = BANNER_SIZE
    image = QtGui.QImage(width, height, QtGui.QImage.Format.Format_RGB32)
    gradient = QtGui.QLinearGradient(0, 0, 0, height)
    gradient.setColorAt(0, QtGui.QColor(top))
    gradient.setColorAt(1, QtGui.QColor(bottom))
    painter = QtGui.QPainter(image)
    painter.fillRect(image.rect(), gradient)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    return image, painter


def _draw_pole(painter: QtGui.QPainter, start: QtCore.QPointF, end: QtCore.QPointF) -> None:
    """
    Draw a flag pole with outline.

    Args:
        painter: The active painter.
        start: One end of the pole.
        end: Other end of the pole.
    """
    painter.setPen(_round_pen(OUTLINE, 10))
    painter.drawLine(start, end)
    painter.setPen(_round_pen(WOOD, 6))
    painter.drawLine(start, end)


def create_victory_banner() -> QtGui.QImage:
    """
    Draw the victory banner of the result window, a raised flag in a laurel wreath on blue.

    Returns:
        The banner.
    """
    image, painter = _banner('#2a5fa8', '#14305a')
    center = QtCore.QPointF(BANNER_SIZE[0] / 2, 118)

    # laurel wreath, two branches of leaves along a circle, open at the top
    radius = 82
    painter.setPen(QtGui.QPen(QtGui.QColor('#2e4a1a'), 2))
    painter.setBrush(QtGui.QColor('#7aa040'))
    for side in (-1, 1):
        for step in range(11):
            # from the bottom (90 degrees) upwards on either side, ending short of the top
            angle = 90 + side * (14 + step * 14)
            point = center + QtCore.QPointF(radius * math.cos(math.radians(angle)),
                                            radius * math.sin(math.radians(angle)))
            painter.save()
            painter.translate(point)
            painter.rotate(angle + 90 + side * 30)
            painter.drawEllipse(QtCore.QPointF(0, 0), 15, 6.5)
            painter.restore()

    # raised flag inside the wreath
    pole_x = center.x() - 22
    _draw_pole(painter, QtCore.QPointF(pole_x, 176), QtCore.QPointF(pole_x, 54))
    flag = QtGui.QPainterPath(QtCore.QPointF(pole_x + 4, 58))
    flag.cubicTo(QtCore.QPointF(pole_x + 24, 48), QtCore.QPointF(pole_x + 44, 70), QtCore.QPointF(pole_x + 66, 58))
    flag.lineTo(QtCore.QPointF(pole_x + 66, 100))
    flag.cubicTo(QtCore.QPointF(pole_x + 44, 112), QtCore.QPointF(pole_x + 24, 90), QtCore.QPointF(pole_x + 4, 100))
    flag.closeSubpath()
    painter.setPen(_round_pen(OUTLINE, 3))
    painter.setBrush(GOLD)
    painter.drawPath(flag)
    painter.setBrush(QtGui.QColor('#fff4c0'))
    painter.drawPath(_star_path(QtCore.QPointF(pole_x + 35, 79), 13, 5.5))

    # small stars on either side
    painter.setBrush(GOLD)
    for x in (150, 210, 430, 490):
        painter.drawPath(_star_path(QtCore.QPointF(x, 110 + (12 if x in (150, 490) else -12)), 14, 6))
    painter.end()
    return image


def create_defeat_banner() -> QtGui.QImage:
    """
    Draw the defeat banner of the result window, a broken pole with a torn, lowered flag on grey ground.

    Returns:
        The banner.
    """
    image, painter = _banner('#5a4a4a', '#2a2222')
    width, height = BANNER_SIZE

    # ground
    painter.setPen(QtCore.Qt.PenStyle.NoPen)
    painter.setBrush(QtGui.QColor('#3a302a'))
    ground = QtGui.QPainterPath(QtCore.QPointF(0, 186))
    ground.cubicTo(QtCore.QPointF(200, 176), QtCore.QPointF(420, 196), QtCore.QPointF(width, 182))
    ground.lineTo(QtCore.QPointF(width, height))
    ground.lineTo(QtCore.QPointF(0, height))
    ground.closeSubpath()
    painter.drawPath(ground)

    # standing stump of the pole and the broken upper part lying on the ground
    _draw_pole(painter, QtCore.QPointF(262, 188), QtCore.QPointF(274, 112))
    _draw_pole(painter, QtCore.QPointF(296, 128), QtCore.QPointF(436, 180))

    # torn flag hanging limp from the broken part
    flag = QtGui.QPainterPath(QtCore.QPointF(330, 141))
    flag.lineTo(QtCore.QPointF(404, 168))
    flag.cubicTo(QtCore.QPointF(398, 176), QtCore.QPointF(392, 182), QtCore.QPointF(388, 186))
    flag.lineTo(QtCore.QPointF(374, 178))
    flag.lineTo(QtCore.QPointF(366, 188))
    flag.lineTo(QtCore.QPointF(352, 176))
    flag.lineTo(QtCore.QPointF(338, 186))
    flag.cubicTo(QtCore.QPointF(332, 170), QtCore.QPointF(334, 156), QtCore.QPointF(330, 141))
    flag.closeSubpath()
    painter.setPen(_round_pen(OUTLINE, 3))
    painter.setBrush(QtGui.QColor('#8a3030'))
    painter.drawPath(flag)
    painter.end()
    return image


def run() -> None:
    """
    Draw all placeholder graphics and write them into the user interface folder of the battle prototype.

    Raises:
        RuntimeError: Raised when an image cannot be written.
    """
    images = {
        'background2.png': create_background(),
        'general.png': create_auto_combat_symbol(),
        'retreat.png': create_retreat_symbol(),
        'target.png': create_target_symbol(),
        'victory.png': create_victory_banner(),
        'defeat.png': create_defeat_banner(),
    }
    for name, image in images.items():
        file_name = os.path.normpath(os.path.join(UI_FOLDER, name))
        if not image.save(file_name, 'PNG'):
            raise RuntimeError(f'Cannot write {file_name}')
        print(f'write to {file_name}')


if __name__ == '__main__':
    app = QtGui.QGuiApplication([])
    run()
