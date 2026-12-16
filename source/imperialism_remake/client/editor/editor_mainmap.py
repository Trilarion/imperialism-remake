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
Render and edit the map in the scenario editor.
"""

import logging
import random
from functools import partial

from PySide6 import QtWidgets, QtCore

from imperialism_remake.base import constants, tools
from imperialism_remake.client.common.main_map import MainMap
from imperialism_remake.lib import qt
from imperialism_remake.server.models.terrain_resource_type import TerrainResourceType
from imperialism_remake.server.models.terrain_type import TerrainType

logger: logging.Logger = logging.getLogger(__name__)


class EditorMainMap(MainMap):
    #: signal, emitted if the change terrain context menu action is called on a terrain
    """
    Represent editor main map.
    """
    change_terrain = QtCore.Signal(int, int)

    #: signal, emitted if the change terrain resource context menu action is called on a terrain
    change_terrain_resource = QtCore.Signal(int, int)

    #: signal, emitted if a province info is requested
    province_info = QtCore.Signal(object)

    #: signal, emitted if a nation info is requested
    nation_info = QtCore.Signal(object)

    set_nation_event = QtCore.Signal(int, int, object, object)

    add_workforce_event = QtCore.Signal(int, int)

    remove_workforce_event = QtCore.Signal(object)

    def contextMenuEvent(self, event):  # noqa: N802
        """
        Right click (context click) on a tile. Shows the context menu, depending on the tile position

        Args:
            event: Event handled by this method.
        """

        logger.debug('contextMenuEvent event.pos:%s', event.pos())

        # if there is no scenario existing, don't process the context click
        if not self.scenario.server_scenario:
            return

        # get mouse position in scene coordinates
        scene_position = self.mapToScene(event.pos()) / constants.TILE_SIZE
        column, row = self.scenario.server_scenario.map_position(scene_position.x(), scene_position.y())
        if column < 0:
            # outside the map
            return

        self._create_context_menu(column, row).exec(event.globalPos())

    def _create_context_menu(self, column: int, row: int) -> QtWidgets.QMenu:
        """
        Create the context menu of a tile.

        Args:
            column: Column of the tile.
            row: Row of the tile.

        Returns:
            The menu.
        """
        menu = QtWidgets.QMenu(self)

        # change terrain
        a = qt.create_action(tools.load_ui_icon('icon.editor.change_terrain.png'), 'Set terrain', self,
                             partial(self.change_terrain.emit, column, row))
        menu.addAction(a)

        terrain_type = self.scenario.server_scenario.terrain_at(column, row)
        if terrain_type != TerrainType.SEA.value:
            self._add_menu_item_set_resource(column, menu, row)

            province = self._add_menu_item_province_info(column, menu, row)

            self._add_menu_item_set_town(column, menu, province, row)

            nation = self._add_menu_item_nation_info(column, menu, row)

            self._add_menu_item_set_nation(column, menu, nation, province, row)

            self._add_menu_item_river(column, menu, row)

            self._add_menu_item_roads(column, menu, row)

            self._add_menu_item_workforce(column, menu, row)
        else:
            self._add_menu_item_fish(column, menu, row)

        return menu

    def _add_menu_item_fish(self, column: int, menu: QtWidgets.QMenu, row: int) -> None:
        """
        Add the menu item to add fish to a sea tile or to remove it.

        Args:
            column: Column of the tile.
            menu: The menu.
            row: Row of the tile.
        """
        has_fish = self.scenario.server_scenario.terrain_resource_at(column, row) == TerrainResourceType.FISH.value
        a = qt.create_action(tools.load_ui_icon('icon.editor.change_terrain_resource.png'),
                             'Remove fish' if has_fish else 'Add fish', self,
                             partial(self._set_fish_event, column, row, not has_fish))
        menu.addAction(a)

    def _set_fish_event(self, column: int, row: int, has_fish: bool) -> None:
        """
        Add fish to a sea tile or remove it.

        Args:
            column: Column of the tile.
            row: Row of the tile.
            has_fish: Whether the tile has fish afterwards.
        """
        scenario = self.scenario.server_scenario
        scenario.set_terrain_resource_at(column, row, TerrainResourceType.FISH.value if has_fish else 0)

        # the sea covers the fish that was there
        self.fill_texture(column, row, self.scenario.get_terrain_type_to_pixmap_mapper(),
                          scenario.terrain_at(column, row))
        self._draw_fish(column, row)

    def _draw_fish(self, column: int, row: int) -> None:
        """
        Draw the fish of a tile, if it has any.

        Args:
            column: Column of the tile.
            row: Row of the tile.
        """
        if self.scenario.server_scenario.terrain_resource_at(column, row) == TerrainResourceType.FISH.value:
            self.fill_texture(column, row, self.scenario.get_terrain_resource_to_pixmap_mapper(),
                              TerrainResourceType.FISH.value)

    def _add_menu_item_workforce(self, column, menu, row) -> None:
        """
        Add menu item workforce. Workers belong to the nation of the tile, without a nation there is no item.

        Args:
            column: Value used for column.
            menu: Value used for menu.
            row: Value used for row.
        """
        on_workforce = None

        selected_nation = self.scenario.server_scenario.nation_at(row, column)
        if selected_nation is None:
            return
        workforces = self.scenario.server_scenario.get_nation_asset(selected_nation).get_workforces()

        for id, w in workforces.items():
            if w.get_current_position() == (row, column):
                on_workforce = w
                break

        if on_workforce:
            a = qt.create_action(tools.load_ui_icon('icon.editor.change_terrain_resource.png'),
                                 'Delete ' + str(on_workforce.get_type()),
                                 self,
                                 partial(self.remove_workforce_event.emit, on_workforce))
            menu.addAction(a)
        else:
            a = qt.create_action(tools.load_ui_icon('icon.editor.change_terrain_resource.png'),
                                 'Add worker',
                                 self,
                                 partial(self.add_workforce_event.emit, row, column))
            menu.addAction(a)

    def _add_menu_item_roads(self, column, menu, row) -> None:
        """
        Add menu item roads.

        Args:
            column: Value used for column.
            menu: Value used for menu.
            row: Value used for row.
        """
        server_scenario = self.scenario.server_scenario
        not_on_road = not server_scenario.is_on_road(row, column)

        # neighbored tiles (column, row) that are on a road
        road_tiles = [[neighbor[0], neighbor[1]]
                      for neighbor in server_scenario.neighbored_tiles(column, row)
                      if server_scenario.is_on_road(neighbor[1], neighbor[0])]

        if not_on_road:
            # None, if the tile has no province or the province has no town
            city_position = server_scenario.town_location(server_scenario.province_at(column, row))
            if city_position in server_scenario.neighbored_tiles(column, row):
                a = qt.create_action(tools.load_ui_icon('icon.editor.change_terrain_resource.png'),
                                     'Start road from city',
                                     self,
                                     partial(self._start_road_event, column, row, city_position))
                menu.addAction(a)

            if len(road_tiles) > 0:
                a = qt.create_action(tools.load_ui_icon('icon.editor.change_terrain_resource.png'), 'Add road',
                                     self,
                                     partial(self._add_road_event, column, row, road_tiles))
                menu.addAction(a)

        else:
            if len(road_tiles) > 0:
                a = qt.create_action(tools.load_ui_icon('icon.editor.change_terrain_resource.png'), 'Remove road',
                                     self,
                                     partial(self._remove_road_event, column, row, road_tiles))
                menu.addAction(a)

            # TODO allow road merge

    def _add_road_event(self, column, row, road_tiles) -> None:
        """
        Handle the add road event.

        Args:
            column: Value used for column.
            row: Value used for row.
            road_tiles: Value used for road tiles.
        """
        rand_road_index = random.randint(0, len(road_tiles) - 1)
        self.scenario.server_scenario.add_road((row, column),
                                               (road_tiles[rand_road_index][1], road_tiles[rand_road_index][0]))

        self._draw_roads()

    def _remove_road_event(self, column, row, road_tiles) -> None:
        """
        Handle the remove road event.

        Args:
            column: Value used for column.
            row: Value used for row.
            road_tiles: Value used for road tiles.
        """
        for road_tile in road_tiles:
            if self.scenario.server_scenario.remove_road((row, column), (road_tile[1], road_tile[0])):
                self._draw_roads()
                return

    def _start_road_event(self, column, row, city_position) -> None:
        """
        Handle the start road event.

        Args:
            column: Value used for column.
            row: Value used for row.
            city_position: Value used for city position.
        """
        self.scenario.server_scenario.add_road((row, column), (city_position[1], city_position[0]))

        self._draw_roads()

    def _add_menu_item_river(self, column, menu, row) -> None:
        """
        Add menu item river.

        Args:
            column: Value used for column.
            menu: Value used for menu.
            row: Value used for row.
        """
        rivers = self.scenario.server_scenario.get_rivers()

        for river in rivers:
            if len(river['tiles']) > 0:
                if river['tiles'][0][0] == column and river['tiles'][0][1] == row:
                    a = qt.create_action(tools.load_ui_icon('icon.editor.change_terrain_resource.png'), 'Remove river',
                                         self,
                                         partial(self._remove_river_event, column, row, river['tiles']))
                    menu.addAction(a)
                    return

        not_on_river = True
        for river in rivers:
            if [column, row] in river['tiles']:
                not_on_river = False

        if not_on_river:
            for river in rivers:
                if len(river['tiles']) > 0:
                    neighbors = self.scenario.server_scenario.neighbored_tiles(column, row)
                    if river['tiles'][0] in neighbors:
                        a = qt.create_action(tools.load_ui_icon('icon.editor.change_terrain_resource.png'), 'Add river',
                                             self,
                                             partial(self._add_river_event, column, row, river['tiles']))
                        menu.addAction(a)
                        return

            neighbors = self.scenario.server_scenario.neighbored_tiles(column, row)
            sea_tiles = []
            for neighbor in neighbors:
                terrain_type = self.scenario.server_scenario.terrain_at(neighbor[0], neighbor[1])
                if terrain_type == TerrainType.SEA.value:
                    sea_tiles.append([neighbor[0], neighbor[1]])

            if len(sea_tiles) > 0:
                a = qt.create_action(tools.load_ui_icon('icon.editor.change_terrain_resource.png'),
                                     'Start river from Sea (random tail)',
                                     self,
                                     partial(self._start_river_event, column, row, sea_tiles))
                menu.addAction(a)
                return

    def _start_river_event(self, column, row, sea_tiles) -> None:
        """
        Handle the start river event.

        Args:
            column: Value used for column.
            row: Value used for row.
            sea_tiles: Value used for sea tiles.
        """
        self.scenario.server_scenario.add_river('Unknown',
                                                [[column, row], sea_tiles[random.randint(0, len(sea_tiles) - 1)]])

        self._draw_rivers()

    def _add_river_event(self, column, row, river_tiles) -> None:
        """
        Handle the add river event.

        Args:
            column: Value used for column.
            row: Value used for row.
            river_tiles: Value used for river tiles.
        """
        river_tiles.insert(0, [column, row])

        self._draw_rivers()

    def _remove_river_event(self, column, row, river_tiles) -> None:
        """
        Handle the remove river event.

        Args:
            column: Value used for column.
            row: Value used for row.
            river_tiles: Value used for river tiles.
        """
        if len(river_tiles) > 2:
            river_tiles.remove([column, row])
        else:
            river_tiles.clear()

        self._draw_rivers()

    def _add_menu_item_set_nation(self, column, menu, nation, province, row) -> None:
        """
        Add menu item set nation.

        Args:
            column: Value used for column.
            menu: Value used for menu.
            nation: Value used for nation.
            province: Value used for province.
            row: Value used for row.
        """
        a = qt.create_action(tools.load_ui_icon('icon.editor.nation_info.png'), 'Set nation', self,
                             partial(self.set_nation_event.emit, row, column, nation, province))
        menu.addAction(a)

    def _add_menu_item_nation_info(self, column, menu, row):
        """
        Add menu item nation info.

        Args:
            column: Value used for column.
            menu: Value used for menu.
            row: Value used for row.

        Returns:
            Result produced by this operation.
        """
        nation = self.scenario.server_scenario.nation_at(row, column)
        if nation is not None:
            a = qt.create_action(tools.load_ui_icon('icon.editor.nation_info.png'), 'Nation info', self,
                                 partial(self.nation_info.emit, nation))
            menu.addAction(a)
        return nation

    def _add_menu_item_province_info(self, column, menu, row):
        """
        Add menu item province info.

        Args:
            column: Value used for column.
            menu: Value used for menu.
            row: Value used for row.

        Returns:
            Result produced by this operation.
        """
        province = self.scenario.server_scenario.province_at(column, row)
        if province is not None:
            a = qt.create_action(tools.load_ui_icon('icon.editor.province_info.png'), 'Province info', self,
                                 partial(self.province_info.emit, province))
            menu.addAction(a)
        return province

    def _add_menu_item_set_town(self, column, menu, province, row) -> None:
        """
        Add the menu item that places the town of a province, unless the tile has no province or is the town already.

        Args:
            column: Column of the tile.
            menu: The menu.
            province: Province of the tile or None.
            row: Row of the tile.
        """
        if province is None or self.scenario.server_scenario.town_location(province) == [column, row]:
            return
        a = qt.create_action(tools.load_ui_icon('icon.editor.province_info.png'), 'Set town', self,
                             partial(self._set_town_event, column, row, province))
        menu.addAction(a)

    def _set_town_event(self, column, row, province) -> None:
        """
        Place the town of a province.

        Args:
            column: Column of the tile.
            row: Row of the tile.
            province: The province.
        """
        self.scenario.server_scenario.set_town(province, column, row)

        self.redraw_provinces()

    def _add_menu_item_set_resource(self, column, menu, row) -> None:
        """
        Add menu item set resource.

        Args:
            column: Value used for column.
            menu: Value used for menu.
            row: Value used for row.
        """
        a = qt.create_action(tools.load_ui_icon('icon.editor.change_terrain_resource.png'), 'Set resource', self,
                             partial(self.change_terrain_resource.emit, column, row))
        menu.addAction(a)

    def change_texture_tile(self, row, column) -> None:
        """
        Perform the change texture tile operation.

        Args:
            row: Value used for row.
            column: Value used for column.
        """
        logger.debug(f"change_texture {row}, {column}")

        terrain = self.scenario.server_scenario.terrain_at(column, row)
        province = self.scenario.server_scenario.province_at(column, row)
        if province is not None and terrain == TerrainType.SEA.value:
            self.scenario.server_scenario.remove_province_map_tile(province, [column, row])

        # fish cannot stay on land, and at sea the new terrain was drawn over it
        if terrain == TerrainType.SEA.value:
            self._draw_fish(column, row)
        elif self.scenario.server_scenario.terrain_resource_at(column, row) == TerrainResourceType.FISH.value:
            self.scenario.server_scenario.set_terrain_resource_at(column, row, 0)

        self.redraw_provinces()

    def change_nation_tile(self, row, column, province) -> None:
        """
        Perform the change nation tile operation.

        Args:
            row: Value used for row.
            column: Value used for column.
            province: Value used for province.
        """
        logger.debug(f"change_nation_tile {row}, {column}, province:{province}")

        self.scenario.server_scenario.change_province_map_tile(province, [column, row])

        self.redraw_provinces()
