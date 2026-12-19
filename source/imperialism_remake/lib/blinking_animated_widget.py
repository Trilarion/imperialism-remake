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
Provide a label that alternates between pixmaps.
"""

import logging

from PySide6 import QtWidgets, QtCore, QtGui

logger: logging.Logger = logging.getLogger(__name__)


def _grayscale_pixmap(pixmap: QtGui.QPixmap) -> QtGui.QPixmap:
    """
    Return a gray copy of a pixmap that keeps its transparency.

    Args:
        pixmap: The pixmap to copy.

    Returns:
        The gray copy.
    """
    image = pixmap.toImage().convertToFormat(QtGui.QImage.Format.Format_ARGB32)
    gray = image.convertToFormat(QtGui.QImage.Format.Format_Grayscale8).convertToFormat(
        QtGui.QImage.Format.Format_ARGB32)
    gray.setAlphaChannel(image.convertToFormat(QtGui.QImage.Format.Format_Alpha8))
    result = QtGui.QPixmap.fromImage(gray)
    result.setDevicePixelRatio(pixmap.devicePixelRatio())
    return result


def _faded_pixmap(pixmap: QtGui.QPixmap, opacity: float) -> QtGui.QPixmap:
    """
    Return a semi-transparent copy of a pixmap.

    Args:
        pixmap: The pixmap to copy.
        opacity: Opacity of the copy, from 0 (invisible) to 1 (unchanged).

    Returns:
        The semi-transparent copy.
    """
    result = QtGui.QPixmap(pixmap.size())
    result.setDevicePixelRatio(pixmap.devicePixelRatio())
    result.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(result)
    painter.setOpacity(opacity)
    painter.drawPixmap(0, 0, pixmap)
    painter.end()
    return result


class BlinkingAnimatedWidget(QtWidgets.QLabel):
    """
    Represent blinking animated widget.

    While no animation runs, the widget shows its still pixmap, drawn gray and/or faded if requested.
    """
    BLINK_DURATION = 700
    ANIMATION_PIXMAP_DURATION = 700
    FADED_OPACITY = 0.4

    def __init__(self, pixmap_stand) -> None:
        """
        Initialize the instance.

        Args:
            pixmap_stand: Value used for pixmap stand.
        """
        super(BlinkingAnimatedWidget, self).__init__()

        self._effect = QtWidgets.QGraphicsOpacityEffect()
        self._animation = QtCore.QPropertyAnimation(self._effect, b"opacity")
        self._animation.setDuration(self.BLINK_DURATION // 2)

        self._timer_blink = QtCore.QTimer()
        self._timer_blink.setInterval(self.BLINK_DURATION)
        self._timer_blink.timeout.connect(self._timer_blink_fired)

        self._timer_animation_pixmap = QtCore.QTimer()
        self._timer_animation_pixmap.setInterval(self.ANIMATION_PIXMAP_DURATION)
        self._timer_animation_pixmap.timeout.connect(self._animation_pixmap_step)

        self.setGraphicsEffect(self._effect)

        self._do_blink(1, 1)

        self._animation_pixmaps = []
        self._current_animation_pixmap_index = 0
        self._original_pixmap = pixmap_stand
        self._gray = False
        self._faded = False
        self._still_pixmap = self._original_pixmap
        self.setPixmap(self._still_pixmap)

    def _timer_blink_fired(self) -> None:
        """
        Perform the timer blink fired operation.
        """
        self._do_blink(1, 0)
        self._do_blink(0, 1)

    def start_animation(self) -> None:
        """
        Start animation.
        """
        logger.debug("start_animation")
        if self._current_animation_pixmap_index < len(self._animation_pixmaps):
            self._timer_animation_pixmap.start()
            self.setPixmap(self._animation_pixmaps[self._current_animation_pixmap_index])
            self._current_animation_pixmap_index = 1
        else:
            logger.warning("No animation pixmap is set")

    def stop_animation(self) -> None:
        """
        Stop animation.
        """
        logger.debug("stop_animation")
        self._timer_animation_pixmap.stop()

        self.setPixmap(self._still_pixmap)

    def _add_animation_pixmaps(self, pixmaps) -> None:
        """
        Add animation pixmaps.

        Args:
            pixmaps: Value used for pixmaps.
        """
        [self._animation_pixmaps.append(pixmap) for pixmap in pixmaps]

    def _animation_pixmap_step(self) -> None:
        """
        Perform the animation pixmap step operation.
        """
        self.setPixmap(self._animation_pixmaps[self._current_animation_pixmap_index])
        self._current_animation_pixmap_index += 1
        if self._current_animation_pixmap_index == len(self._animation_pixmaps):
            self._current_animation_pixmap_index = 0

    def start_blinking(self) -> None:
        """
        Start blinking.
        """
        logger.debug("start_blinking")
        self.stop_gray()
        self.set_faded(False)

        self._timer_blink.start()

    def stop_blinking(self) -> None:
        """
        Stop blinking.
        """
        logger.debug("stop_blinking")
        self._timer_blink.stop()

        self._do_blink(1, 1)

    def start_gray(self) -> None:
        """
        Draw the still pixmap in gray.
        """
        logger.debug("start_gray")
        self._gray = True
        self._update_still_pixmap()

    def stop_gray(self) -> None:
        """
        Draw the still pixmap in its colors.
        """
        logger.debug("stop_gray")
        self._gray = False
        self._update_still_pixmap()

    def is_gray(self) -> bool:
        """
        Return whether the still pixmap is drawn in gray.

        Returns:
            True if it is drawn in gray.
        """
        return self._gray

    def set_faded(self, faded: bool) -> None:
        """
        Draw the still pixmap semi-transparent or opaque.

        Args:
            faded: True to draw it semi-transparent.
        """
        self._faded = faded
        self._update_still_pixmap()

    def is_faded(self) -> bool:
        """
        Return whether the still pixmap is drawn semi-transparent.

        Returns:
            True if it is drawn semi-transparent.
        """
        return self._faded

    def _update_still_pixmap(self) -> None:
        """
        Redraw the still pixmap from the original one and show it unless an animation runs.
        """
        pixmap = self._original_pixmap
        if self._gray:
            pixmap = _grayscale_pixmap(pixmap)
        if self._faded:
            pixmap = _faded_pixmap(pixmap, self.FADED_OPACITY)
        self._still_pixmap = pixmap

        if not self._timer_animation_pixmap.isActive():
            self.setPixmap(self._still_pixmap)

    def _do_blink(self, start: int, stop: int) -> None:
        """
        Perform the do blink operation.

        Args:
            start: Value used for start.
            stop: Value used for stop.
        """
        self._animation.setStartValue(start)
        self._animation.setEndValue(stop)
        self._animation.start()
