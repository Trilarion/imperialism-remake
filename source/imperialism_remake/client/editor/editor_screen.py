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
Provide the main scenario editor screen.
"""

import logging
import os
import uuid
from collections.abc import Callable
from functools import partial

from PySide6 import QtCore, QtWidgets

from imperialism_remake.client.editor.add_workforce_widget import AddWorkforceWidget
from imperialism_remake.client.editor.change_terrain_resource_widget import ChangeTerrainResourceWidget
from imperialism_remake.client.editor.change_terrain_widget import ChangeTerrainWidget
from imperialism_remake.client.editor.editor_mainmap import EditorMainMap
from imperialism_remake.client.editor.editor_scenario import EditorScenario
from imperialism_remake.client.editor.nation_properties_widget import NationPropertiesWidget
from imperialism_remake.client.editor.new_scenario_widget import NewScenarioWidget
from imperialism_remake.client.editor.province_property_widget import ProvincePropertiesWidget
from imperialism_remake.client.editor.scenario_properties_widget import ScenarioPropertiesWidget
from imperialism_remake.client.editor.set_nation_widget import SetNationWidget
from imperialism_remake.client.map.generic_screen import GenericScreen
from imperialism_remake.client.map.info_panel import InfoPanel
from imperialism_remake.client.map.workforce_animated_widget import WorkforceAnimatedWidget
from imperialism_remake.client.shell import icons
from imperialism_remake.client.shell.application import Application
from imperialism_remake.client.shell.dialogs import GameDialog
from imperialism_remake.config import paths
from imperialism_remake.domain import enums
from imperialism_remake.domain.enums import WorkforceAction, WorkforceType
from imperialism_remake.domain.scenario_files import SCENARIO_ERRORS
from imperialism_remake.domain.workers.workforce_factory import WorkforceFactory
from imperialism_remake.domain.workforce import Workforce
from imperialism_remake.lib.gui import widgets

logger: logging.Logger = logging.getLogger(__name__)


class EditorScreen(GenericScreen):
    """
    The screen the contains the whole scenario editor. Is copied into the application main window if the user
    clicks on the editor pixmap in the client main screen.
    """

    def __init__(self, client: Application) -> None:
        """
        Create and setup all the elements.

        Args:
            client: The running application.
        """
        self.editor_scenario = EditorScenario()

        super().__init__(client, self.editor_scenario, EditorMainMap(self.editor_scenario, None),
                         InfoPanel(self.editor_scenario))

        # new, load, save scenario actions
        a = widgets.create_action(icons.load_ui_icon('icon.scenario.new.svg'), 'Create new scenario', self,
                                  self.new_scenario_dialog)
        self._toolbar.addAction(a)
        a = widgets.create_action(icons.load_ui_icon('icon.scenario.load.svg'), 'Load scenario', self,
                                  self.load_scenario_dialog)
        self._toolbar.addAction(a)
        a = widgets.create_action(icons.load_ui_icon('icon.scenario.save.svg'), 'Save scenario', self,
                                  self.save_scenario_dialog)
        self._toolbar.addAction(a)

        # main map
        self.main_map.change_terrain.connect(self.map_change_terrain)
        self.main_map.change_terrain_resource.connect(self.map_change_terrain_resource)
        self.main_map.province_info.connect(self.provinces_dialog)
        self.main_map.nation_info.connect(self.nations_dialog)
        self.main_map.set_nation_event.connect(self.set_nation_dialog)
        self.main_map.add_workforce_event.connect(self.add_workforce_dialog)
        self.main_map.remove_workforce_event.connect(self.remove_workforce_event_impl)

        # edit properties (general, nations, provinces) actions, the lambdas drop the checked state of the actions
        a = widgets.create_action(icons.load_ui_icon('icon.editor.general.svg'), 'Edit general properties', self,
                                  self.general_properties_dialog)
        self._toolbar.addAction(a)
        a = widgets.create_action(icons.load_ui_icon('icon.editor.nations.svg'), 'Edit nations', self,
                                  lambda: self.nations_dialog())
        self._toolbar.addAction(a)
        a = widgets.create_action(icons.load_ui_icon('icon.editor.provinces.svg'), 'Edit provinces', self,
                                  lambda: self.provinces_dialog())
        self._toolbar.addAction(a)

        self._layout.addWidget(self._toolbar, 0, 0, 1, 2)
        self._layout.addWidget(self._mini_map, 1, 0)
        self._layout.addWidget(self.main_map, 1, 1, 2, 1)
        self._layout.addWidget(self._info_panel, 2, 0)
        self._layout.setRowStretch(2, 1)  # the info box will take all vertical space left
        self._layout.setColumnStretch(1, 1)  # the main map will take all horizontal space left

        self._add_help_and_exit_buttons(client, 'using-the-editor')

        self._workforce_widgets = {}

        # to ask about unsaved changes before the application window closes
        client.main_window.installEventFilter(self)

    def eventFilter(self, watched: QtCore.QObject, event: QtCore.QEvent) -> bool:  # noqa: N802
        """
        The application window only closes if no unsaved changes are lost or the user agrees.

        Args:
            watched: The application window.
            event: Any event of the window.

        Returns:
            Whether the event is not handled any further, so the window stays open.
        """
        if event.type() == QtCore.QEvent.Type.Close and not self._may_lose_scenario():
            event.ignore()
            return True
        return super().eventFilter(watched, event)

    def _may_lose_scenario(self) -> bool:
        """
        If there are unsaved changes, ask whether to save or discard them before the scenario is closed or replaced.

        Returns:
            Whether to go on. False if the user cancels or chooses to save and the scenario is not saved, because it is
            incomplete, no file was chosen or the file cannot be written.
        """
        if not self.editor_scenario.has_unsaved_changes():
            return True
        buttons = QtWidgets.QMessageBox.StandardButton
        answer = QtWidgets.QMessageBox.question(self, 'Unsaved changes',
                                                'The scenario has unsaved changes. Do you want to save them?',
                                                buttons.Save | buttons.Discard | buttons.Cancel, buttons.Save)
        if answer == buttons.Save:
            self.save_scenario_dialog()
            return not self.editor_scenario.has_unsaved_changes()
        return answer == buttons.Discard

    def _exit(self) -> None:
        """
        Leave the editor, unless the user wants to keep unsaved changes.
        """
        if self._may_lose_scenario():
            super()._exit()

    def load_scenario_dialog(self) -> None:
        """
        Ask for a file and load it, unless the user wants to keep unsaved changes.
        """
        if self._may_lose_scenario():
            super().load_scenario_dialog()

    def _load_scenario(self, file_name: str) -> None:
        """
        Load a scenario to edit and tell the user if that did not work. The edited scenario is kept then.

        Args:
            file_name: The file.
        """
        try:
            super()._load_scenario(file_name)
        except SCENARIO_ERRORS as error:
            logger.warning('scenario not loaded from %r, %r', file_name, error)
            self._client.show_warning('The scenario could not be loaded from {}.\n'
                                      'The file cannot be read or is not a valid scenario.'
                                      .format(os.path.basename(file_name)))
            return
        self._client.schedule_notification('Loaded {}'.format(os.path.basename(file_name)))

    def _save_scenario(self, file_name: str) -> None:
        """
        Save the edited scenario and tell the user whether that worked.

        Args:
            file_name: The file.
        """
        name = os.path.basename(file_name)
        try:
            super()._save_scenario(file_name)
        except (OSError, ValueError, KeyError) as error:
            logger.warning('scenario not saved to %r, %r', file_name, error)
            self._client.show_warning('The scenario could not be saved to {}.\n'
                                      'An existing file with this name was not changed.'.format(name))
            return
        self._client.schedule_notification('Saved to {}'.format(name))

    def save_scenario_dialog(self) -> str:
        """
        Ask for a file and save the scenario there. If nations have no capital with a town, it cannot be saved and the
        user is told what is missing instead.

        Returns:
            The chosen file, empty if the scenario is incomplete or the user chose none.
        """
        missing = self._missing_capitals() if self.editor_scenario.scenario else []
        if missing:
            self._client.show_warning('The scenario cannot be saved yet.\n'
                                      'Every nation needs a capital with a town:\n{}'.format('\n'.join(missing)))
            return ''
        return super().save_scenario_dialog()

    def _missing_capitals(self) -> list[str]:
        """
        Describe what the nations lack before the scenario can be saved.

        Returns:
            One line for each incomplete nation, sorted by name.
        """
        scenario = self.editor_scenario.scenario
        lines = []
        for nation in scenario.nations_without_capital():
            name = scenario.nation_property(nation, enums.NationProperty.NAME)
            capital = scenario.nation_property(nation, enums.NationProperty.CAPITAL_PROVINCE)
            if capital is None:
                lines.append('{}: no capital'.format(name))
            else:
                capital_name = scenario.province_property(capital, enums.ProvinceProperty.NAME)
                lines.append('{}: no town in the capital {}'.format(name, capital_name))
        return sorted(lines)

    def _refresh_maps(self, parent_widget) -> bool:
        """
        A dialog that changes nations or provinces closes, show the changes in the maps.

        Args:
            parent_widget: The closing dialog.

        Returns:
            True, the dialog may close.
        """
        self.main_map.redraw_provinces()
        self._mini_map.redraw()
        return True

    def _help(self, section: str) -> Callable[[], None]:
        """
        The help of an editor dialog.

        Args:
            section: Id of the section of the tutorial to show.

        Returns:
            A callback that shows the section in the manual.
        """
        return partial(self._client.show_help_browser, path=paths.DOCUMENTATION_TUTORIAL_FILE, section=section)

    def new_scenario_dialog(self) -> None:
        """
        Shows the dialog for creation of a new scenario dialog and connect the "create new scenario" signal, unless the
        user wants to keep unsaved changes.
        """
        if not self._may_lose_scenario():
            return

        content_widget = NewScenarioWidget()
        content_widget.finished.connect(self.editor_scenario.create)
        dialog = GameDialog(self._client.main_window, content_widget, title='New Scenario',
                            delete_on_close=True, help_callback=self._help('new-scenario'))
        dialog.show()

    def map_change_terrain(self, column, row) -> None:
        """
        Args:
            column: Value used for column.
            row: Value used for row.
        """
        content_widget = ChangeTerrainWidget(self, column, row)
        dialog = GameDialog(self._client.main_window, content_widget, title='Change terrain',
                            delete_on_close=True, help_callback=self._help('using-the-editor'))
        dialog.show()

    def map_change_terrain_resource(self, column, row) -> None:
        """
        Args:
            column: Value used for column.
            row: Value used for row.
        """
        content_widget = ChangeTerrainResourceWidget(self, column, row)
        dialog = GameDialog(self._client.main_window, content_widget, title='Change resource',
                            delete_on_close=True, help_callback=self._help('using-the-editor'))
        dialog.show()

    def general_properties_dialog(self) -> None:
        """
        Display the modify general properties dialog.
        """
        if not self.editor_scenario.scenario:
            return

        content_widget = ScenarioPropertiesWidget(self.editor_scenario)
        dialog = GameDialog(self._client.main_window, content_widget, title='General Properties',
                            delete_on_close=True, help_callback=self._help('general-properties'),
                            close_callback=content_widget.close_request)
        dialog.show()

    def add_workforce_dialog(self, row, col) -> None:
        """
        Add workforce dialog.

        Args:
            row: Value used for row.
            col: Value used for col.
        """
        if not self.editor_scenario.scenario:
            return

        content_widget = AddWorkforceWidget(row, col, self.editor_scenario.scenario.rules.workforce_settings,
                                            self.editor_scenario.get_workforce_to_texture_mapper(),
                                            self.create_workforce_widget)
        dialog = GameDialog(self._client.main_window, content_widget, title='Workers', delete_on_close=True,
                            help_callback=self._help('using-the-editor'))
        dialog.show()

    def remove_workforce_event_impl(self, workforce) -> None:
        """
        Remove workforce event impl.

        Args:
            workforce: Value used for workforce.
        """
        self.editor_scenario.scenario.get_nation_asset(workforce.get_nation()).delete_workforce(workforce)

        self._workforce_widgets[workforce.get_id()].destroy()
        del self._workforce_widgets[workforce.get_id()]

    def set_nation_dialog(self, row, col, nation, province) -> None:
        """
        Set nation dialog.

        Args:
            row: Value used for row.
            col: Value used for col.
            nation: Value used for nation.
            province: Value used for province.
        """
        if not self.editor_scenario.scenario:
            return

        content_widget = SetNationWidget(self.editor_scenario, self.main_map, row, col, nation, province)
        dialog = GameDialog(self._client.main_window, content_widget, title='Nations', delete_on_close=True,
                            help_callback=self._help('provinces'), close_callback=self._refresh_maps)
        dialog.show()

    def nations_dialog(self, nation=None) -> None:
        """
        Show the modify nations dialog.

        Args:
            nation: Value used for nation.
        """
        if not self.editor_scenario.scenario:
            return

        content_widget = NationPropertiesWidget(self.editor_scenario, self.main_map, nation)
        dialog = GameDialog(self._client.main_window, content_widget, title='Nations', delete_on_close=True,
                            help_callback=self._help('nations'), close_callback=self._refresh_maps)
        dialog.show()

    def provinces_dialog(self, province=None) -> None:
        """
        Display the modify provinces dialog.

        Args:
            province: Value used for province.
        """
        if not self.editor_scenario.scenario:
            return

        content_widget = ProvincePropertiesWidget(self.editor_scenario, province)
        dialog = GameDialog(self._client.main_window, content_widget, title='Provinces', delete_on_close=True,
                            help_callback=self._help('provinces'), close_callback=self._refresh_maps)
        dialog.show()

    def create_workforce_widget(self, row, col, workforce_type) -> None:
        """
        Create workforce widget.

        Args:
            row: Value used for row.
            col: Value used for col.
            workforce_type: Value used for workforce type.
        """
        if workforce_type not in WorkforceType:
            logger.warning(f"Wrong workforce type: {workforce_type}")
            return

        selected_nation = self.editor_scenario.scenario.nation_at(row, col)

        workforce_primitive = Workforce(uuid.uuid4(), row, col, selected_nation, workforce_type)
        workforce = WorkforceFactory.create_new_workforce(self.editor_scenario.scenario,
                                                          None,
                                                          workforce_primitive)
        if not workforce:
            logger.warning(f"Was not able to create workforce type: {workforce_type}")
            return

        workforce_widget = WorkforceAnimatedWidget(self.main_map, workforce)
        workforce_widget.hovered.connect(self._info_panel.update_workforce_info)
        workforce_widget.plan_action(row, col, WorkforceAction.EDITOR)

        self._workforce_widgets[workforce_widget.get_workforce().get_id()] = workforce_widget

        self.editor_scenario.scenario.get_nation_asset(selected_nation).add_or_update_workforce(workforce_primitive)
