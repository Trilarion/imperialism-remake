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
Render a compact overview of the game map.
"""

import logging
import math

from PySide6 import QtCore, QtGui, QtWidgets

from imperialism_remake.client.shell import display, icons
from imperialism_remake.domain import enums
from imperialism_remake.lib.common.staggered_grid import scene_position
from imperialism_remake.lib.gui import graphics_items, graphics_views, widgets

logger: logging.Logger = logging.getLogger(__name__)

#: The mini map is at most as high as the panel is wide.
MAXIMAL_HEIGHT = display.PANEL_VIEW_WIDTH


class MiniMap(QtWidgets.QWidget):
    """
    Small overview map
    """

    #: signal, emitted if the user clicks somewhere in the mini map and the ROI rectangle changes as a result, sends
    #    the normalized x and y position of the center of the new ROI
    roi_changed = QtCore.Signal(float, float)

    def __init__(self, generic_scenario) -> None:
        """
        Sets up the graphics view, the toolbar and the tracker rectangle.

        Args:
            generic_scenario: Value used for generic scenario.
        """
        super().__init__()

        logger.debug('__init__')

        self.generic_scenario = generic_scenario

        self.setObjectName('mini-map-widget')

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # the content is a scene
        self.scene = QtWidgets.QGraphicsScene()

        # tracker rectangle that tracks the view of the map, initially hidden
        self.tracker = QtWidgets.QGraphicsRectItem()
        self.tracker.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.tracker.setZValue(1000)
        self.tracker.hide()
        self.scene.addItem(self.tracker)

        # the view on the scene (no scroll bars), it gets its final size only when it is shown
        self.view = graphics_views.FitSceneInViewGraphicsView(self.scene)
        self.view.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.view.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        layout.addWidget(self.view)

        # the width is the width of the panel, the height follows the map in redraw(), this is only a start value
        self.view.setFixedWidth(display.PANEL_VIEW_WIDTH)
        view_height = math.floor(0.6 * display.PANEL_VIEW_WIDTH)
        self.view.setFixedHeight(view_height)

        # tool bar below the mini map
        self.toolbar = QtWidgets.QToolBar()
        self.toolbar.setIconSize(QtCore.QSize(20, 20))

        # action group (only one of them can be checked at each time)
        action_group = QtGui.QActionGroup(self.toolbar)
        # political view in the beginning
        a = widgets.create_action(icons.load_ui_icon('icon.mini.political.svg'), 'Show political view', action_group,
                                  toggle_connection=self.switch_to_political_view, checkable=True)
        self.toolbar.addAction(a)
        # geographical view
        a = widgets.create_action(icons.load_ui_icon('icon.mini.geographical.svg'), 'Show geographical view', action_group,
                                  toggle_connection=self.switch_to_geographical_view, checkable=True)
        self.toolbar.addAction(a)
        self.mode = display.OverviewMapMode.POLITICAL

        # wrap tool bar into horizontal layout with stretch
        tl = QtWidgets.QHBoxLayout()
        tl.setContentsMargins(0, 0, 0, 0)
        tl.addWidget(self.toolbar)
        tl.addStretch()

        # add layout containing tool bar
        layout.addLayout(tl)

        # graphics items in scene (except the tracker)
        self.scene_items = []

    def redraw(self) -> None:
        """
        The scenario has changed or the mode has changed. Redraw the overview map.
        """
        logger.debug('redraw')

        # get number of columns and rows from the scenario
        columns = self.generic_scenario.scenario[enums.ScenarioProperty.MAP_COLUMNS]
        rows = self.generic_scenario.scenario[enums.ScenarioProperty.MAP_ROWS]

        # square tiles, every second row is shifted by half a tile, the map is at most as high as wide (as the panel)
        width = columns + 0.5
        tile_size = min(self.view.width() / width, MAXIMAL_HEIGHT / rows)

        # adjust view height for aspect ratio of the scenario map, a narrower map is centered in the view
        view_height = math.floor(tile_size * rows)
        self.view.setFixedHeight(view_height)

        # remove everything except the tracker from the scene
        for item in self.scene_items:
            self.scene.removeItem(item)
        self.scene_items = []

        # set scene rect
        self.scene.setSceneRect(0, 0, width * tile_size, rows * tile_size)
        self.view.fitInView(self.scene.sceneRect(), QtCore.Qt.AspectRatioMode.KeepAspectRatio)
        # by design there should be almost no scaling or anything else

        if self.mode == display.OverviewMapMode.POLITICAL:
            # political mode

            # fill the ground layer with a neutral color
            item = self.scene.addRect(0, 0, width * tile_size, rows * tile_size)
            item.setBrush(QtCore.Qt.GlobalColor.lightGray)
            item.setPen(graphics_items.TRANSPARENT_PEN)
            item.setZValue(0)
            self.scene_items.extend([item])

            # draw the nation borders and content (non-smooth)

            # for all nations
            for nation in self.generic_scenario.scenario.nations():
                # get nation color
                color_string = self.generic_scenario.scenario.nation_property(nation, enums.NationProperty.COLOR)
                color = QtGui.QColor(color_string)
                # get all provinces
                provinces = self.generic_scenario.scenario.provinces_of_nation(nation)
                tiles = []
                # get all tiles
                for province in provinces:
                    tiles.extend(self.generic_scenario.scenario.province_property(province,
                                                                                  enums.ProvinceProperty.TILES))
                # get rectangular path for each tile, in tile units where shared edges of neighbours are exactly equal
                path = QtGui.QPainterPath()
                for tile in tiles:
                    sx, sy = scene_position(*tile)
                    path.addRect(sx, sy, 1, 1)
                # simplify (creates outline), then scale; scaling first leaves rounding slits that the pen draws as lines
                path = QtGui.QTransform.fromScale(tile_size, tile_size).map(path.simplified())
                # create a brush from the color
                brush = QtGui.QBrush(color)
                item = self.scene.addPath(path, brush=brush)  # will use the default pen for outline
                item.setZValue(1)
                self.scene_items.extend([item])

        elif self.mode == display.OverviewMapMode.GEOGRAPHICAL:

            # fill the background with sea (blue)
            item = self.scene.addRect(0, 0, width * tile_size, rows * tile_size)
            item.setBrush(QtCore.Qt.GlobalColor.blue)
            item.setPen(graphics_items.TRANSPARENT_PEN)
            item.setZValue(0)
            self.scene_items.extend([item])

            # six terrains left, plains, hills, mountains, tundra, swamp, desert

            # go through each position
            paths = {}
            for t in range(1, len(self.generic_scenario.scenario.rules.terrain_settings)):
                paths[t] = QtGui.QPainterPath()
            for column in range(0, columns):
                for row in range(0, rows):
                    t = self.generic_scenario.scenario.terrain_at(column, row)
                    if t != 0:
                        # not for sea, in tile units where shared edges of neighbours are exactly equal
                        sx, sy = scene_position(column, row)
                        paths[t].addRect(sx, sy, 1, 1)
            colors = {1: QtCore.Qt.GlobalColor.green, 2: QtCore.Qt.GlobalColor.darkGreen, 3: QtCore.Qt.GlobalColor.darkGray, 4: QtCore.Qt.GlobalColor.white,
                      5: QtCore.Qt.GlobalColor.darkYellow, 6: QtCore.Qt.GlobalColor.yellow}
            for t in paths:
                # simplify, then scale; scaling first leaves rounding slits
                path = QtGui.QTransform.fromScale(tile_size, tile_size).map(paths[t].simplified())
                brush = QtGui.QBrush(colors[t])
                item = self.scene.addPath(path, brush=brush, pen=graphics_items.TRANSPARENT_PEN)
                item.setZValue(1)
                self.scene_items.extend([item])

    def switch_to_political_view(self, checked) -> None:
        """
        The toolbar button for the political view has been toggled.

        Args:
            checked: Value used for checked.
        """
        logger.debug('switch_to_political_view checked:%s', checked)

        if checked:
            # mode should not be political
            self.mode = display.OverviewMapMode.POLITICAL
            self.redraw()

    def switch_to_geographical_view(self, checked) -> None:
        """
        The toolbar button for the geographical view has been toggled.

        Args:
            checked: Value used for checked.
        """
        logger.debug('switch_to_geographical_view checked:%s', checked)

        if checked:
            # mode should not be geographical
            self.mode = display.OverviewMapMode.GEOGRAPHICAL
            self.redraw()

    def mousePressEvent(self, event):  # noqa: N802
        """
        The mouse has been pressed inside the view. Center the tracker rectangle.

        Args:
            event: Event handled by this method.
        """
        super().mousePressEvent(event)

        # if the tracker is not yet visible, don't do anything
        if not self.tracker.isVisible():
            return

        # get coordinates as scene coordinates and subtract half the tracker width and height
        tracker_rect = self.tracker.rect()
        position = self.view.mapToScene(self.view.mapFrom(self, event.position().toPoint()))
        x = position.x() - tracker_rect.width() / 2
        y = position.y() - tracker_rect.height() / 2

        # apply min/max to keep inside the map area
        x = min(max(x, 0), self.scene.width() - tracker_rect.width())
        y = min(max(y, 0), self.scene.height() - tracker_rect.height())

        # check if position of tracker should change
        if x != tracker_rect.x() or y != tracker_rect.y():
            # it should, move tracker and emit signal
            tracker_rect.moveTo(x, y)
            self.tracker.setRect(tracker_rect)
            # normalize position before
            x = x / self.scene.width()
            y = y / self.scene.height()
            self.roi_changed.emit(x, y)

    def activate_tracker(self, bounds: QtCore.QRectF) -> None:
        """
        The main map tells us how large its view is (in terms of the game map) and where it is currently.

        Args:
            bounds: Value used for bounds.
        """
        # scale to scene width and height
        w = self.scene.width()
        h = self.scene.height()
        bounds = QtCore.QRectF(bounds.x() * w, bounds.y() * h, bounds.width() * w, bounds.height() * h)

        # set bounds of tracker and show
        self.tracker.setRect(bounds)
        self.tracker.show()
