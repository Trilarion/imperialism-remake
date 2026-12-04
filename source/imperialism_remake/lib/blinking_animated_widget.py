# Imperialism remake
# Copyright (C) The remake team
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

Copyright (c) 2026 The Imperialism Remake team
"""

import logging

from PySide6 import QtWidgets, QtCore

logger: logging.Logger = logging.getLogger(__name__)


class BlinkingAnimatedWidget(QtWidgets.QLabel):
    """
    Represent blinking animated widget.
    """
    BLINK_DURATION = 700
    ANIMATION_PIXMAP_DURATION = 700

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
        self.setPixmap(self._original_pixmap)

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

        self.setPixmap(self._original_pixmap)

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
        Start gray.
        """
        logger.debug("start_gray")
        # TODO

    def stop_gray(self) -> None:
        """
        Stop gray.
        """
        logger.debug("stop_gray")
        # TODO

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
