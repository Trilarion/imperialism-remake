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
Views of graphics scenes.
"""

from PySide6 import QtCore, QtGui, QtWidgets


class ZoomableGraphicsView(QtWidgets.QGraphicsView):
    """
    QtWidgets.QGraphicsView where you can zoom around the current mouse position with the mouse wheel.
    """

    #: Scaling increment/decrement factor
    SCALE_DELTA_FACTOR = 1.15
    #: Minimal scaling factor
    MINIMAL_SCALE_FACTOR = 0.5
    #: Maximal scaling factor
    MAXIMAL_SCALE_FACTOR = 2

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
        Upon a wheel event, change the zoom. Purely horizontal wheel movements scroll the view as usual.

        Args:
            event: Event handled by this method.
        """
        delta = event.angleDelta().y()
        if delta == 0:
            super().wheelEvent(event)
            return
        # the default handling would scroll the view in addition to the zoom
        event.accept()
        current_scale = self.transform().m11()  # horizontal scaling factor = vertical scaling factor
        if delta > 0:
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
