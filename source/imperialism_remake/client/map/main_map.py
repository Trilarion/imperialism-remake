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
Render the main game map and its overlays.
"""

import logging
import typing

from PySide6 import QtCore, QtGui, QtWidgets

from imperialism_remake.client.map import scene_utils
from imperialism_remake.client.map.scene_utils import outline_path, tile_edge
from imperialism_remake.client.shell import display
from imperialism_remake.config import paths
from imperialism_remake.domain.enums import ProspectorResourceState, TerrainResourceType
from imperialism_remake.lib.common import staggered_grid
from imperialism_remake.lib.common.staggered_grid import scene_position
from imperialism_remake.lib.gui import graphics_items

logger: logging.Logger = logging.getLogger(__name__)

#: pen widths of province and nation borders
_PROVINCE_BORDER_WIDTH = 2
_NATION_BORDER_WIDTH = 4

#: a border between two provinces is drawn from the tile on its western or northern side only
_PROVINCE_BORDER_DIRECTIONS = frozenset((staggered_grid.TileDirections.EAST, staggered_grid.TileDirections.SOUTH_EAST,
                                         staggered_grid.TileDirections.SOUTH_WEST))

#: size of the level badge of structures, its distance to the tile edges and the radius of its corners
_BADGE_SIZE = 22
_BADGE_MARGIN = 4
_BADGE_RADIUS = 6

#: colors of the level badge like a coin by level: bronze, silver, gold, as light and dark fill, border and number
_BADGE_COLORS = {
    1: ('#f6cc9c', '#b0703a', '#5a3614', '#432509'),
    2: ('#ffffff', '#a4a8ad', '#50545a', '#3c3f44'),
    3: ('#fff4a6', '#d09a17', '#76530a', '#5c3f04'),
}


def _level_badge(level: int) -> QtWidgets.QGraphicsPathItem:
    """
    Create a badge showing the level of a structure, colored like a coin: bronze, silver and gold, above gold also
    gold.

    The badge is made of graphics items instead of a pixmap, so that it stays sharp on high resolution screens.

    Args:
        level: The level, from 1.

    Returns:
        The badge with its upper, left corner at (0, 0), not yet in a scene.
    """
    light, dark, border, number = _BADGE_COLORS[min(level, max(_BADGE_COLORS))]
    path = QtGui.QPainterPath()
    path.addRoundedRect(QtCore.QRectF(0, 0, _BADGE_SIZE, _BADGE_SIZE), _BADGE_RADIUS, _BADGE_RADIUS)
    gradient = QtGui.QLinearGradient(0, 0, _BADGE_SIZE, _BADGE_SIZE)
    gradient.setColorAt(0, QtGui.QColor(light))
    gradient.setColorAt(1, QtGui.QColor(dark))
    badge = QtWidgets.QGraphicsPathItem(path)
    badge.setBrush(QtGui.QBrush(gradient))
    badge.setPen(QtGui.QPen(QtGui.QColor(border), 1.5))

    font = QtGui.QFont()
    font.setBold(True)
    font.setPixelSize(15)
    # a light shadow to the lower right makes the number look embossed
    for color, shift in ((QtGui.QColor(255, 255, 255, 190), 1), (QtGui.QColor(number), 0)):
        text = QtWidgets.QGraphicsSimpleTextItem(str(level), badge)
        text.setFont(font)
        text.setBrush(color)
        bounds = text.boundingRect()
        text.setPos((_BADGE_SIZE - bounds.width()) / 2 + shift, (_BADGE_SIZE - bounds.height()) / 2 + shift)
    return badge


class MainMap(QtWidgets.QGraphicsView):
    """
    The big map holding the game map and everything.
    """

    #: signal, emitted if the tile at the mouse pointer (focus) changes
    mouse_move_event = QtCore.Signal(int, int)

    mouse_press_event = QtCore.Signal(object, QtGui.QMouseEvent)

    def __init__(self, generic_scenario, selected_nation) -> None:
        """
        Initialize the instance.

        Args:
            generic_scenario: Value used for generic scenario.
            selected_nation: Value used for selected nation.
        """
        super().__init__()

        self._selected_nation = selected_nation

        logger.debug('__init__')

        self.generic_scenario = generic_scenario

        self.setObjectName('map-view')
        self.scene = QtWidgets.QGraphicsScene()
        self.setScene(self.scene)
        self.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setTransformationAnchor(QtWidgets.QGraphicsView.ViewportAnchor.NoAnchor)
        self.setResizeAnchor(QtWidgets.QGraphicsView.ViewportAnchor.NoAnchor)
        self.setMouseTracking(True)
        self.current_column = -1
        self.current_row = -1

        self._borders = []
        self._rivers = []
        self._roads = []
        self._structures = []
        self._towns = []

    def redraw(self) -> None:
        """
        Whenever a scenario is been created or loaded new we need to draw the whole map.
        """
        logger.debug('redraw started')

        self.scene.clear()
        # these items do not exist anymore
        self._borders = []
        self._rivers = []
        self._roads = []
        self._structures = []
        self._towns = []

        columns = self.generic_scenario.scenario.properties.map_columns
        rows = self.generic_scenario.scenario.properties.map_rows

        width = (columns + 0.5) * display.TILE_SIZE
        height = rows * display.TILE_SIZE
        self.scene.setSceneRect(0, 0, width, height)

        self._fill_textures(columns, rows, self.generic_scenario.get_terrain_type_to_pixmap_mapper(),
                            self.generic_scenario.scenario.terrain_at)

        self._fill_textures(columns, rows, self.generic_scenario.get_terrain_resource_to_pixmap_mapper(),
                            self._terrain_resource_at)

        self._fill_half_tiles(columns, rows)

        self._draw_rivers()

        self._draw_towns_and_names()

        self._draw_grid_and_coords(columns, rows)

        self.partial_redraw()

        # emit focus changed with -1, -1
        self.mouse_move_event.emit(-1, -1)

        logger.debug('redraw finished')

    def partial_redraw(self) -> None:
        """
        Perform the partial redraw operation.
        """
        logger.debug('partial_redraw started')

        self._draw_roads()

        self._draw_structures()

        self._draw_province_and_nation_borders()

        self._draw_prospector_terrain_resources()

        logger.debug('partial_redraw finished')

    def redraw_provinces(self) -> None:
        """
        Draw the towns, province names and borders again, after provinces or nations have changed.
        """
        self._draw_towns_and_names()
        self._draw_province_and_nation_borders()

    def _fill_textures(self, columns, rows, mapper, obj_type_getter) -> None:
        """
        Perform the fill textures operation.

        Args:
            columns: Value used for columns.
            rows: Value used for rows.
            mapper: Value used for mapper.
            obj_type_getter: Value used for obj type getter.
        """
        logger.debug("_fill_textures")
        for column in range(0, columns):
            for row in range(0, rows):
                self.fill_texture(column, row, mapper, obj_type_getter(column, row))

    def fill_texture(self, column, row, mapper, obj_type, z_value=1) -> None:
        """
        Perform the fill texture operation.

        Args:
            column: Value used for column.
            row: Value used for row.
            mapper: Value used for mapper.
            obj_type: Value used for obj type.
            z_value: Value used for z value.
        """
        pixmap = mapper.get_pixmap_of_type(obj_type)
        if pixmap is None:
            return

        sx, sy = scene_position(column, row)
        scene_utils.put_pixmap_in_tile_center(self.scene, pixmap, sx, sy, z_value)

    def _terrain_resource_at(self, column: int, row: int) -> TerrainResourceType | None:
        """
        Return the resource of a tile.

        Args:
            column: Column of the tile.
            row: Row of the tile.

        Returns:
            The resource, None if there is none.
        """
        resource = self.generic_scenario.scenario.terrain_resource_at(column, row)
        return TerrainResourceType(resource) if resource else None

    def _draw_prospector_terrain_resources(self) -> None:
        """
        Draw prospector terrain resources.
        """
        logger.debug("_draw_prospector_terrain_resources")
        if self._selected_nation is None:
            selected_nations = self.generic_scenario.scenario.nations()
        else:
            selected_nations = [self._selected_nation]

        for nation in selected_nations:
            for row, value in self.generic_scenario.scenario.nation(nation).prospector_resource_state.items():
                for column, prospector_resource_state in value.items():
                    for resource_type, resource_state in prospector_resource_state.items():
                        if ProspectorResourceState.REVEALED == resource_state:
                            self.fill_texture(column, row,
                                              self.generic_scenario.get_terrain_resource_to_pixmap_mapper(),
                                              TerrainResourceType(resource_type))

    def _fill_half_tiles(self, columns, rows) -> None:
        """
        Perform the fill half tiles operation.

        Args:
            columns: Value used for columns.
            rows: Value used for rows.
        """
        logger.debug("_fill_half_tiles")
        # fill the half tiles which are not part of the map
        brush = QtGui.QBrush(QtCore.Qt.GlobalColor.darkGray)
        for row in range(0, rows):
            if row % 2 == 0:
                item = self.scene.addRect(columns * display.TILE_SIZE, row * display.TILE_SIZE,
                                          display.TILE_SIZE / 2,
                                          display.TILE_SIZE, pen=graphics_items.TRANSPARENT_PEN)
            else:
                item = self.scene.addRect(0, row * display.TILE_SIZE, display.TILE_SIZE / 2, display.TILE_SIZE,
                                          pen=graphics_items.TRANSPARENT_PEN)
            item.setBrush(brush)
            item.setZValue(1)

    def _draw_grid_and_coords(self, columns, rows) -> None:
        """
        Draw the coordinates of every tile. Grid lines are not drawn.

        Args:
            columns: Value used for columns.
            rows: Value used for rows.
        """
        logger.debug("_draw_grid_and_coords")
        # draw the coordinates
        for column in range(0, columns):
            for row in range(0, rows):
                sx, sy = scene_position(column, row)
                text = '({},{})'.format(column, row)
                item = QtWidgets.QGraphicsSimpleTextItem(text)
                item.setBrush(QtGui.QBrush(QtCore.Qt.GlobalColor.black))
                item.setPos((sx + 0.5) * display.TILE_SIZE - item.boundingRect().width() / 2,
                            sy * display.TILE_SIZE)
                item.setZValue(1001)
                self.scene.addItem(item)

    def _draw_towns_and_names(self) -> None:
        """
        Draw towns and names of all provinces that belong to a nation and have a town.
        """
        logger.debug("_draw_towns_and_names")
        for item in self._towns:
            self.scene.removeItem(item)
        self._towns = []

        # draw towns and names
        city_pixmap = QtGui.QPixmap(paths.extend(paths.GRAPHICS_MAP_FOLDER, 'city.png'))
        for nation in self.generic_scenario.scenario.nations():
            # get all provinces of this nation
            provinces = self.generic_scenario.scenario.provinces_of_nation(nation)
            for province in provinces:
                town = self.generic_scenario.scenario.town_location(province)
                if town is None:
                    continue
                column, row = town
                sx, sy = scene_position(column, row)
                # center city image on center of tile
                self._towns.append(scene_utils.put_pixmap_in_tile_center(self.scene, city_pixmap, sx, sy, 6))
                # display province name below
                province_name = self.generic_scenario.scenario.province(province).name
                item = self.scene.addSimpleText(province_name)
                self._towns.append(item)
                item.setPen(graphics_items.TRANSPARENT_PEN)
                item.setBrush(QtGui.QBrush(QtCore.Qt.GlobalColor.darkRed))
                x = (sx + 0.5) * display.TILE_SIZE - item.boundingRect().width() / 2
                y = (sy + 1) * display.TILE_SIZE - item.boundingRect().height()
                item.setPos(x, y)
                item.setZValue(6)
                # display rounded rectangle below province name
                bx = 8
                by = 4
                background = QtCore.QRectF(x - bx, y - by,
                                           item.boundingRect().width() + 2 * bx,
                                           item.boundingRect().height() + 2 * by)
                path = QtGui.QPainterPath()
                path.addRoundedRect(background, 50, 50)
                item = self.scene.addPath(path, pen=graphics_items.TRANSPARENT_PEN,
                                          brush=QtGui.QBrush(QtGui.QColor(128, 128, 255, 64)))
                self._towns.append(item)
                item.setZValue(5)

    def _draw_province_and_nation_borders(self) -> None:
        """
        Draw province and nation borders along the edges between tiles of different provinces or nations.

        A nation border runs where the neighboring tile belongs to another nation or to none, also along the coast,
        and lies within the nation, so that two neighboring nations both show their color. A province border runs
        between provinces of the same nation and around provinces without a nation. The map edge has no border.
        """
        logger.debug("_draw_province_and_nation_borders")
        for border in self._borders:
            self.scene.removeItem(border)
        self._borders = []

        scenario = self.generic_scenario.scenario
        owners = {}
        for province in scenario.provinces():
            nation = scenario.nation_of_province(province)
            for column, row in scenario.province(province).tiles:
                owners[(column, row)] = (province, nation)

        province_path = QtGui.QPainterPath()
        nation_edges = {}
        for (column, row), (province, nation) in owners.items():
            for direction in staggered_grid.TileDirections:
                neighbor = scenario.neighbor_position(column, row, direction)
                if neighbor is None:
                    continue
                neighbor_province, neighbor_nation = owners.get(tuple(neighbor), (None, None))
                if nation is not None and neighbor_nation != nation:
                    nation_edges.setdefault(nation, []).append(tile_edge(column, row, direction))
                elif neighbor_province != province and (neighbor_province is None or neighbor_nation != nation
                                                        or direction in _PROVINCE_BORDER_DIRECTIONS):
                    # a border between two provinces of the same nation, or both without, is drawn from one of them
                    start, end = tile_edge(column, row, direction)
                    province_path.moveTo(*start)
                    province_path.lineTo(*end)

        province_border_pen = QtGui.QPen(QtGui.QColor(QtCore.Qt.GlobalColor.black), _PROVINCE_BORDER_WIDTH,
                                         QtCore.Qt.PenStyle.SolidLine, QtCore.Qt.PenCapStyle.RoundCap,
                                         QtCore.Qt.PenJoinStyle.RoundJoin)
        item = self.scene.addPath(province_path, pen=province_border_pen)
        item.setZValue(4)
        self._borders.append(item)

        for nation, edges in nation_edges.items():
            color = QtGui.QColor(scenario.nation(nation).color)
            # with joined outlines and miter joins, neighboring nations meet at the corners without gaps or overlaps
            nation_border_pen = QtGui.QPen(color, _NATION_BORDER_WIDTH, QtCore.Qt.PenStyle.SolidLine,
                                           QtCore.Qt.PenCapStyle.FlatCap, QtCore.Qt.PenJoinStyle.MiterJoin)
            item = self.scene.addPath(outline_path(edges, _NATION_BORDER_WIDTH / 2), pen=nation_border_pen)
            item.setZValue(5)
            self._borders.append(item)

    def _draw_rivers(self) -> None:
        """
        Draw rivers.
        """
        logger.debug("_draw_rivers")

        for river in self._rivers:
            self.scene.removeItem(river)
        self._rivers = []

        # draw rivers
        river_pen = QtGui.QPen(QtGui.QColor(64, 64, 255))
        river_pen.setWidth(5)
        for river in self.generic_scenario.scenario.get_rivers():
            path = QtGui.QPainterPath()
            for index, tile in enumerate(river.tiles):
                sx, sy = scene_position(tile[0], tile[1])
                x = (sx + 0.5) * display.TILE_SIZE
                y = (sy + 0.5) * display.TILE_SIZE
                if index == 0:
                    path.moveTo(x, y)
                else:
                    path.lineTo(x, y)
            item = self.scene.addPath(path, pen=river_pen)
            item.setZValue(2)

            self._rivers.append(item)

    def _draw_roads(self) -> None:
        """
        Draw roads.
        """
        logger.debug("_draw_roads")
        for road in self._roads:
            self.scene.removeItem(road)
        self._roads = []

        for road_section in self.generic_scenario.scenario.get_roads():
            self.draw_road(road_section[0], road_section[1])

    def _draw_structures(self) -> None:
        """
        Draw structures.
        """
        logger.debug("_draw_structures")
        for structure_item in self._structures:
            self.scene.removeItem(structure_item)
        self._structures = []

        for row, structure_in_row in self.generic_scenario.scenario.get_structures().items():
            for column, structures in structure_in_row.items():
                for structure in structures:
                    self.draw_structure(row, column, structure)

    def draw_structure(self, row, column, structure) -> None:
        """
        Draw a structure in the middle of its tile. Structures that can be upgraded show their level in a badge in the
        lower, right corner of the tile.

        Args:
            row: Row of the tile.
            column: Column of the tile.
            structure: The structure.
        """
        mapper = self.generic_scenario.get_structure_type_to_pixmap_mapper()
        pixmap = mapper.get_pixmap_of_type(structure.get_type())
        if pixmap is None:
            logger.warning("No pixmap defined for type:%s, col:%s, row:%s", structure.get_type(), column, row)
            return

        logger.debug("Draw structure:%s, row:%s, col:%s", structure.get_type(), row, column)
        sx, sy = scene_position(column, row)
        self._structures.append(scene_utils.put_pixmap_in_tile_center(self.scene, pixmap, sx, sy, 20))
        if structure.get_max_level() > 1:
            badge = _level_badge(structure.get_level())
            badge.setPos((sx + 1) * display.TILE_SIZE - _BADGE_SIZE - _BADGE_MARGIN,
                         (sy + 1) * display.TILE_SIZE - _BADGE_SIZE - _BADGE_MARGIN)
            badge.setZValue(21)
            self.scene.addItem(badge)
            self._structures.append(badge)

    def draw_road(self, start: typing.Sequence[int], stop: typing.Sequence[int]) -> None:
        """
        Draw road.

        Args:
            start: Value used for start.
            stop: Value used for stop.
        """
        logger.debug("Draw road from:%s, to:%s", start, stop)

        road_pen = QtGui.QPen(QtGui.QColor(164, 64, 155))
        road_pen.setWidth(15)

        path = QtGui.QPainterPath()
        startx, starty = scene_position(start[1], start[0])
        startx = (startx + 0.5) * display.TILE_SIZE
        starty = (starty + 0.5) * display.TILE_SIZE
        path.moveTo(startx, starty)

        stopx, stopy = scene_position(stop[1], stop[0])
        stopx = (stopx + 0.5) * display.TILE_SIZE
        stopy = (stopy + 0.5) * display.TILE_SIZE
        path.lineTo(stopx, stopy)

        item = self.scene.addPath(path, pen=road_pen)
        item.setZValue(2)

        self._roads.append(item)

    def visible_rect(self) -> QtCore.QRectF:
        """
        Returns the visible part of the map view relative to the total scene rectangle as a rectangle with normalized
        values between 0 and 1, relative to the total size of the map.

        Returns:
            Result produced by this operation.
        """
        logger.debug('visible_rect')

        # total rectangle of the scene (0, 0, width, height)
        s = self.scene.sceneRect()
        # visible rectangle of the view
        v = self.mapToScene(self.rect()).boundingRect()
        return QtCore.QRectF(v.x() / s.width(), v.y() / s.height(), v.width() / s.width(), v.height() / s.height())

    def set_center_position(self, x, y) -> None:
        """
        Changes the visible part of the view by centering the map on normalized positions [0,1) (x,y).

        Args:
            x: Value used for x.
            y: Value used for y.
        """
        logger.debug('set_center_position x:%s, y:%s', x, y)

        # total rectangle of the scene (0, 0, width, height)
        s = self.scene.sceneRect()
        # visible rectangle of the view
        v = self.mapToScene(self.rect()).boundingRect()
        # adjust x, y to scene coordinates and find center
        x = x * s.width() + v.width() / 2
        y = y * s.height() + v.height() / 2
        # center on it
        self.centerOn(x, y)

    def center_on_tile(self, column: int, row: int) -> None:
        """
        Center the visible part of the view on a tile, as far as the edges of the map allow.

        Args:
            column: Column of the tile.
            row: Row of the tile.
        """
        x, y = scene_position(column, row)
        self.centerOn((x + 0.5) * display.TILE_SIZE, (y + 0.5) * display.TILE_SIZE)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        """
        The mouse on the view has been moved. Emit signal mouse_position_changed if we now hover over a different tile.

        Args:
            event: Event handled by this method.
        """
        if self.generic_scenario.scenario is not None:
            # get mouse position in scene coordinates
            scene_position = self.mapToScene(event.pos()) / display.TILE_SIZE
            column, row = self.generic_scenario.scenario.map_position(scene_position.x(), scene_position.y())

            if column != self.current_column or row != self.current_row:
                self.current_column = column
                self.current_row = row
                self.mouse_move_event.emit(column, row)

        super().mouseMoveEvent(event)

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:
        """
        Handle the mouse press event.

        Args:
            event: Event handled by this method.
        """
        logger.debug("mousePressEvent")

        self.mouse_press_event.emit(self, event)

        super().mousePressEvent(event)
