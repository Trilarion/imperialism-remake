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
from functools import partial

from PySide6 import QtWidgets, QtCore

from imperialism_remake.client.map.main_map import MainMap
from imperialism_remake.client.shell import display, icons
from imperialism_remake.domain import editing
from imperialism_remake.domain.enums import TerrainResourceType, TerrainType
from imperialism_remake.lib.common import staggered_grid
from imperialism_remake.lib.gui import widgets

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
        if not self.generic_scenario.scenario:
            return

        # get mouse position in scene coordinates
        scene_position = self.mapToScene(event.pos()) / display.TILE_SIZE
        column, row = self.generic_scenario.scenario.map_position(scene_position.x(), scene_position.y())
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
        a = widgets.create_action(icons.load_ui_icon('icon.editor.change_terrain.svg'), 'Set terrain', self,
                                  partial(self.change_terrain.emit, column, row))
        menu.addAction(a)

        terrain_type = self.generic_scenario.scenario.terrain_at(column, row)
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
        has_fish = editing.has_fish(self.generic_scenario.scenario, column, row)
        a = widgets.create_action(icons.load_ui_icon('icon.editor.change_terrain_resource.svg'),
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
        scenario = self.generic_scenario.scenario
        editing.set_fish(scenario, column, row, has_fish)

        # the sea covers the fish that was there
        self.fill_texture(column, row, self.generic_scenario.get_terrain_type_to_pixmap_mapper(),
                          scenario.terrain_at(column, row))
        self._draw_fish(column, row)

    def _draw_fish(self, column: int, row: int) -> None:
        """
        Draw the fish of a tile, if it has any.

        Args:
            column: Column of the tile.
            row: Row of the tile.
        """
        if editing.has_fish(self.generic_scenario.scenario, column, row):
            self.fill_texture(column, row, self.generic_scenario.get_terrain_resource_to_pixmap_mapper(),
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

        selected_nation = self.generic_scenario.scenario.nation_at(row, column)
        if selected_nation is None:
            return
        workforces = self.generic_scenario.scenario.get_nation_asset(selected_nation).get_workforces()

        for id, w in workforces.items():
            if w.get_current_position() == (row, column):
                on_workforce = w
                break

        if on_workforce:
            a = widgets.create_action(icons.load_ui_icon('icon.editor.change_terrain_resource.svg'),
                                      'Delete ' + str(on_workforce.get_type()),
                                      self,
                                      partial(self.remove_workforce_event.emit, on_workforce))
            menu.addAction(a)
        else:
            a = widgets.create_action(icons.load_ui_icon('icon.editor.change_terrain_resource.svg'),
                                      'Add worker',
                                      self,
                                      partial(self.add_workforce_event.emit, row, column))
            menu.addAction(a)

    def _add_menu_item_roads(self, column, menu, row) -> None:
        """
        Add a menu item for every neighbored tile: remove the road section to it if there is one, otherwise connect a
        road to it if that is possible.

        Args:
            column: Column of the tile.
            menu: The context menu.
            row: Row of the tile.
        """
        scenario = self.generic_scenario.scenario
        for direction in staggered_grid.TileDirections:
            neighbor = scenario.neighbor_position(column, row, direction)
            if neighbor is None:
                continue
            name = direction.name.lower().replace('_', '-')
            if scenario.has_road((row, column), (neighbor[1], neighbor[0])):
                a = widgets.create_action(icons.load_ui_icon('icon.editor.change_terrain_resource.svg'),
                                          'Remove road to ' + name, self,
                                          partial(self._remove_road_event, column, row, neighbor))
                menu.addAction(a)
            elif editing.can_connect_road(scenario, *neighbor):
                a = widgets.create_action(icons.load_ui_icon('icon.editor.change_terrain_resource.svg'),
                                          'Connect road to ' + name, self,
                                          partial(self._connect_road_event, column, row, neighbor))
                menu.addAction(a)

    def _connect_road_event(self, column, row, neighbor) -> None:
        """
        Add the road section from a tile to a neighbored tile.

        Args:
            column: Column of the tile.
            row: Row of the tile.
            neighbor: The neighbored tile [column, row].
        """
        self.generic_scenario.scenario.add_road((row, column), (neighbor[1], neighbor[0]))
        self._draw_roads()

    def _remove_road_event(self, column, row, neighbor) -> None:
        """
        Remove the road section from a tile to a neighbored tile.

        Args:
            column: Column of the tile.
            row: Row of the tile.
            neighbor: The neighbored tile [column, row].
        """
        self.generic_scenario.scenario.remove_road((row, column), (neighbor[1], neighbor[0]))
        self._draw_roads()

    def _add_menu_item_river(self, column, menu, row) -> None:
        """
        Add the menu item to shorten, extend or start a river, if one of these is possible on the tile.

        Args:
            column: Column of the tile.
            menu: The context menu.
            row: Row of the tile.
        """
        scenario = self.generic_scenario.scenario
        if (river := editing.river_starting_at(scenario, column, row)) is not None:
            text, change = 'Remove river', partial(editing.shorten_river, river)
        elif (river := editing.river_to_extend(scenario, column, row)) is not None:
            text, change = 'Add river', partial(editing.extend_river, river, column, row)
        elif editing.can_start_river(scenario, column, row):
            text, change = 'Start river from Sea (random tail)', partial(editing.start_river, scenario, column, row)
        else:
            return
        menu.addAction(widgets.create_action(icons.load_ui_icon('icon.editor.change_terrain_resource.svg'), text, self,
                                             partial(self._change_river_event, change)))

    def _change_river_event(self, change) -> None:
        """
        Change a river and draw the rivers again.

        Args:
            change: Function without arguments that changes the river.
        """
        change()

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
        a = widgets.create_action(icons.load_ui_icon('icon.editor.nation_info.svg'), 'Set nation', self,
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
        nation = self.generic_scenario.scenario.nation_at(row, column)
        if nation is not None:
            a = widgets.create_action(icons.load_ui_icon('icon.editor.nation_info.svg'), 'Nation info', self,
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
        province = self.generic_scenario.scenario.province_at(column, row)
        if province is not None:
            a = widgets.create_action(icons.load_ui_icon('icon.editor.province_info.svg'), 'Province info', self,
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
        if province is None or self.generic_scenario.scenario.town_location(province) == [column, row]:
            return
        a = widgets.create_action(icons.load_ui_icon('icon.editor.province_info.svg'), 'Set town', self,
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
        self.generic_scenario.scenario.set_town(province, column, row)

        self.redraw_provinces()

    def _add_menu_item_set_resource(self, column, menu, row) -> None:
        """
        Add menu item set resource.

        Args:
            column: Value used for column.
            menu: Value used for menu.
            row: Value used for row.
        """
        a = widgets.create_action(icons.load_ui_icon('icon.editor.change_terrain_resource.svg'), 'Set resource', self,
                                  partial(self.change_terrain_resource.emit, column, row))
        menu.addAction(a)

    def change_texture_tile(self, row, column) -> None:
        """
        Draw what may have changed besides the picture of a tile, after its terrain or resource was changed.

        Args:
            row: Row of the tile.
            column: Column of the tile.
        """
        logger.debug(f"change_texture {row}, {column}")

        # at sea the new terrain was drawn over the fish
        self._draw_fish(column, row)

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

        self.generic_scenario.scenario.change_province_map_tile(province, [column, row])

        self.redraw_provinces()
