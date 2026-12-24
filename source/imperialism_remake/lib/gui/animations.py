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
Fading widgets and graphics items in and out.
"""

from PySide6 import QtCore, QtGui, QtWidgets

from imperialism_remake.lib.gui import layouts, widgets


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
                 position_constraint: layouts.RelativeLayoutConstraint | None = None) -> None:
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
        self.widget = widgets.ClickableWidget(
            parent, QtCore.Qt.WindowType.Window | QtCore.Qt.WindowType.FramelessWindowHint)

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
            x, y = layouts.calculate_relative_position(parent.geometry(), content.sizeHint(), position_constraint)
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
