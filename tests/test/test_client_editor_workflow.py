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
Tests creating and completing scenarios in the editor with the map and the dialogs together.
"""

from unittest import mock

import pytest
import server_helpers
from PySide6 import QtCore, QtWidgets

from imperialism_remake.client.editor.change_terrain_resource_widget import ChangeTerrainResourceWidget
from imperialism_remake.client.editor.change_terrain_widget import ChangeTerrainWidget
from imperialism_remake.client.editor.editor_screen import EditorScreen
from imperialism_remake.client.editor.nation_properties_widget import NationPropertiesWidget
from imperialism_remake.client.editor.new_scenario_widget import NewScenarioWidget
from imperialism_remake.client.editor.province_property_widget import ProvincePropertiesWidget
from imperialism_remake.client.editor.scenario_properties_widget import ScenarioPropertiesWidget
from imperialism_remake.client.editor.set_nation_widget import SetNationWidget
from imperialism_remake.client.shell import display
from imperialism_remake.client.shell.dialogs import GameDialog
from imperialism_remake.domain import editing
from imperialism_remake.domain.enums import TerrainResourceType, TerrainType
from imperialism_remake.lib.common.staggered_grid import scene_position
from imperialism_remake.protocol import identifiers, messages
from imperialism_remake.server.server_game import GameReceiver
from imperialism_remake.server.server_lobby import LobbyReceiver

Button = QtWidgets.QMessageBox.StandardButton


@pytest.fixture
def question(monkeypatch) -> mock.Mock:
    """
    Replaces the question about unsaved changes, which would block. The answer is to discard them, also when the window
    closes at the end of a test.
    """
    question = mock.Mock(return_value=Button.Discard)
    monkeypatch.setattr(QtWidgets.QMessageBox, 'question', question)
    return question


@pytest.fixture
def screen(qtbot, question) -> EditorScreen:
    """
    The editor without a scenario.
    """
    main_window = QtWidgets.QWidget()
    qtbot.addWidget(main_window)
    client = mock.Mock(main_window=main_window, show_help_browser=lambda: None)
    screen = EditorScreen(client)
    qtbot.addWidget(screen)
    return screen


def _create_scenario(screen) -> None:
    """
    Create a new scenario, which is all sea.
    """
    screen.editor_scenario.create('New', 6, 5)


def _menu(screen, column: int, row: int) -> dict:
    """
    The actions in the context menu of a tile by text.
    """
    return {action.text(): action for action in screen.main_map._create_context_menu(column, row).actions()}


def _open(screen, open_dialog, widget_class) -> QtWidgets.QWidget:
    """
    Open a dialog and return its content.
    """
    open_dialog()
    [widget] = screen._client.main_window.findChildren(widget_class)
    return widget


def _close(qtbot, screen) -> None:
    """
    Close the open dialog.
    """
    [dialog] = screen._client.main_window.findChildren(GameDialog)
    dialog.close()
    qtbot.waitUntil(lambda: not screen._client.main_window.findChildren(GameDialog))


def test_create_complete_scenario(qtbot, screen, monkeypatch, tmp_path) -> None:
    """
    From a new scenario to a game, only with the functions of the editor.
    """
    toolbar = {action.text(): action for action in screen._toolbar.actions()}
    file_name = str(tmp_path / 'new.scenario')
    monkeypatch.setattr(QtWidgets.QFileDialog, 'getSaveFileName', lambda *args: (file_name, ''))
    _create_scenario(screen)
    scenario = screen.editor_scenario.scenario
    widget = _open(screen, toolbar['Edit general properties'].trigger, ScenarioPropertiesWidget)
    qtbot.keyClicks(widget.description_edit, 'A small world')
    widget.game_year_to.setValue(1850)
    _close(qtbot, screen)
    tiles = [(0, 0), (1, 0), (5, 4)]
    for column, row in tiles:
        scenario.set_terrain_at(column, row, TerrainType.PLAIN)
        screen.main_map.change_texture_tile(row, column)

    monkeypatch.setattr(QtWidgets.QInputDialog, 'getText', lambda *args: ('Prussia', True))
    _open(screen, toolbar['Edit nations'].trigger, NationPropertiesWidget).add_nation()
    _close(qtbot, screen)
    toolbar['Save scenario'].trigger()
    assert 'Prussia: no capital' in screen._client.show_warning.call_args.args[0]

    monkeypatch.setattr(QtWidgets.QInputDialog, 'getText', lambda *args: ('Berlin', True))
    widget = _open(screen, toolbar['Edit provinces'].trigger, ProvincePropertiesWidget)
    widget.add_province()
    qtbot.keyClicks(widget.nation_combobox, 'Prussia')
    _close(qtbot, screen)

    for column, row in tiles:
        assert 'Set town' not in _menu(screen, column, row)
        widget = _open(screen, _menu(screen, column, row)['Set nation'].trigger, SetNationWidget)
        qtbot.keyClicks(widget.nation_combobox, 'Prussia')
        _close(qtbot, screen)
    assert scenario.province(0).tiles == [list(tile) for tile in tiles]

    # both ids are 0
    menu = _menu(screen, 0, 0)
    assert {'Province info', 'Nation info', 'Set town', 'Add worker'} <= set(menu)
    menu['Set town'].trigger()
    assert 'Set town' not in _menu(screen, 0, 0)
    assert len(screen.main_map._towns) == 3

    widget = _open(screen, _menu(screen, 0, 0)['Nation info'].trigger, NationPropertiesWidget)
    qtbot.keyClicks(widget.capital_combobox, 'Berlin')
    _close(qtbot, screen)

    screen._client.show_warning.reset_mock()
    toolbar['Save scenario'].trigger()
    screen._client.show_warning.assert_not_called()
    screen._client.schedule_notification.assert_called_once_with('Saved to new.scenario')

    # the editor can load it again and the server offers and starts it
    screen._load_scenario(file_name)
    assert screen.editor_scenario.scenario is not scenario
    assert screen.editor_scenario.scenario.properties.description == 'A small world'
    assert screen.editor_scenario.scenario.properties.game_year_range == (1814, 1850)
    client = server_helpers.RecordingClient(is_local=True)
    receivers = [LobbyReceiver([]), GameReceiver()]
    for receiver in receivers:
        receiver.connect(client)
    server_helpers.deliver(client, identifiers.C.LOBBY, identifiers.M.LOBBY_SCENARIO_PREVIEW,
                           messages.ScenarioPreviewRequest(file_name=file_name))
    server_helpers.deliver(client, identifiers.C.SYSTEM, identifiers.M.GAME_LOAD_REQUEST,
                           messages.GameLoadRequest(file_name=file_name, nation=0))
    # the capital is at the edge of the map
    server_helpers.deliver(client, identifiers.C.GAME, identifiers.M.GAME_TURN_PROCESS_REQUEST,
                           messages.TurnPlannedContent(nation=0, workforces=[]))
    assert [action for action, _ in client.sent] == [
        identifiers.M.LOBBY_SCENARIO_PREVIEW, identifiers.M.GAME_LOAD_RESPONSE, identifiers.M.GAME_TURN_PROCESS_RESPONSE]


def test_context_menu_of_every_tile(screen) -> None:
    """
    The menu works on all land and sea tiles without a province, also at the edges.
    """
    _create_scenario(screen)
    scenario = screen.editor_scenario.scenario
    for row in range(5):
        for column in range(6):
            assert set(_menu(screen, column, row)) == {'Set terrain', 'Add fish'}
            scenario.set_terrain_at(column, row, TerrainType.PLAIN)
            menu = _menu(screen, column, row)
            assert 'Set nation' in menu
            assert not {'Set town', 'Add worker', 'Province info', 'Nation info'} & set(menu)
            scenario.set_terrain_at(column, row, TerrainType.SEA)


def test_town_in_sea_is_removed(screen) -> None:
    """
    If the tile of a town becomes sea, the province has no town and it is not drawn anymore.
    """
    screen._load_scenario(server_helpers.SAVED_GAME)
    scenario = screen.editor_scenario.scenario
    drawn = len(screen.main_map._towns)
    column, row = scenario.town_location(0)

    editing.set_terrain(scenario, column, row, TerrainType.SEA)
    screen.main_map.change_texture_tile(row, column)

    assert scenario.town_location(0) is None
    assert len(screen.main_map._towns) == drawn - 3


def test_river_is_started_extended_and_removed(screen) -> None:
    """
    The context menu starts a river next to the sea, extends it at its first tile and removes it tile by tile.
    """
    _create_scenario(screen)
    scenario = screen.editor_scenario.scenario
    for column in range(3):
        for row in range(3):
            scenario.set_terrain_at(column, row, TerrainType.PLAIN)
    assert not [text for text in _menu(screen, 0, 1) if 'river' in text]

    _menu(screen, 2, 1)['Start river from Sea (random tail)'].trigger()
    _menu(screen, 1, 1)['Add river'].trigger()
    river, = scenario.get_rivers()
    assert river.tiles[:2] == [[1, 1], [2, 1]]
    assert not [text for text in _menu(screen, 2, 1) if 'river' in text]
    assert screen.main_map._rivers

    _menu(screen, 1, 1)['Remove river'].trigger()
    _menu(screen, 2, 1)['Remove river'].trigger()
    assert river.tiles == []


def _road_entries(screen, column: int, row: int) -> set:
    """
    The road actions in the context menu of a tile.
    """
    return {text for text in _menu(screen, column, row) if 'road' in text}


@pytest.fixture
def land(screen):
    """
    A new scenario whose first row is land.
    """
    _create_scenario(screen)
    scenario = screen.editor_scenario.scenario
    for column in range(6):
        scenario.set_terrain_at(column, 0, TerrainType.PLAIN)
    return scenario


def test_roads_are_joined(land, screen) -> None:
    """
    Two roads whose ends are neighbors are joined into one.
    """
    land.add_road((0, 0), (0, 1))
    land.add_road((0, 2), (0, 3))
    assert _road_entries(screen, 1, 0) == {'Remove road to west', 'Connect road to east'}

    _menu(screen, 1, 0)['Connect road to east'].trigger()

    assert land.has_road((0, 1), (0, 2))
    assert _road_entries(screen, 1, 0) == {'Remove road to west', 'Remove road to east'}


def test_road_starts_next_to_a_town(land, screen) -> None:
    """
    A road can start next to a town, also one of another province, but not far away from towns and roads.
    """
    province = land.add_province()
    land.change_province_map_tile(province, [2, 0])
    land.set_town(province, 2, 0)

    assert _road_entries(screen, 3, 0) == {'Connect road to west'}
    assert not _road_entries(screen, 5, 0)

    _menu(screen, 3, 0)['Connect road to west'].trigger()

    assert land.get_roads() == [((0, 3), (0, 2))]


def test_only_the_chosen_road_is_removed(land, screen) -> None:
    """
    Of two road sections of a tile only the chosen one is removed.
    """
    land.add_road((0, 0), (0, 1))
    land.add_road((0, 1), (0, 2))

    _menu(screen, 1, 0)['Remove road to east'].trigger()

    assert land.get_roads() == [((0, 0), (0, 1))]


def _top_pixmap(screen, column: int, row: int) -> int:
    """
    The cache key of the picture that is visible on a tile, without grid and borders.
    """
    x, y = scene_position(column, row)
    centre = QtCore.QPointF((x + 0.5) * display.TILE_SIZE, (y + 0.5) * display.TILE_SIZE)
    items = screen.main_map.scene.items(centre)
    return next(item.pixmap().cacheKey() for item in items if isinstance(item, QtWidgets.QGraphicsPixmapItem))


def test_fish_is_added_and_removed(screen) -> None:
    """
    Fish can only be set at sea. It stays when sea is chosen again and disappears when the tile becomes land.
    """
    _create_scenario(screen)
    scenario = screen.editor_scenario.scenario
    terrains = screen.editor_scenario.get_terrain_type_to_pixmap_mapper()
    resources = screen.editor_scenario.get_terrain_resource_to_pixmap_mapper()
    fish = resources.get_pixmap_of_type(TerrainResourceType.FISH)

    _menu(screen, 1, 1)['Add fish'].trigger()
    assert scenario.terrain_resource_at(1, 1) == TerrainResourceType.FISH.value
    assert _top_pixmap(screen, 1, 1) == fish.cacheKey()
    assert screen.editor_scenario.has_unsaved_changes()

    _menu(screen, 1, 1)['Remove fish'].trigger()
    assert scenario.terrain_resource_at(1, 1) == 0
    assert _top_pixmap(screen, 1, 1) == terrains.get_pixmap_of_type(TerrainType.SEA).cacheKey()

    _menu(screen, 1, 1)['Add fish'].trigger()
    for terrain, resource, pixmap in ((TerrainType.SEA, TerrainResourceType.FISH.value, fish),
                                      (TerrainType.PLAIN, 0, terrains.get_pixmap_of_type(TerrainType.PLAIN))):
        editing.set_terrain(scenario, 1, 1, terrain)
        screen.main_map.fill_texture(1, 1, terrains, terrain)
        screen.main_map.change_texture_tile(1, 1)
        assert scenario.terrain_resource_at(1, 1) == resource
        assert _top_pixmap(screen, 1, 1) == pixmap.cacheKey()
    assert 'Add fish' not in _menu(screen, 1, 1)


@pytest.mark.parametrize('widget_class, types, value_at', [
    (ChangeTerrainWidget, list(TerrainType), 'terrain_at'),
    (ChangeTerrainResourceWidget, [kind for kind in TerrainResourceType if kind is not TerrainResourceType.FISH],
     'terrain_resource_at'),
])
def test_every_kind_can_be_chosen(qtbot, screen, widget_class, types, value_at) -> None:
    """
    The dialogs for terrains and resources show a picture of each kind, a click sets it. Next to them nothing happens.
    """
    _create_scenario(screen)
    scenario = screen.editor_scenario.scenario
    scenario.set_terrain_at(1, 1, TerrainType.PLAIN)
    widget = widget_class(screen, 1, 1)
    qtbot.addWidget(widget)
    widget.resize(400, 300)
    assert len(widget.scene().items()) == len(types)

    chosen = []
    rows = -(-len(types) // 4)
    for index in range(len(types)):
        widget.change_texture_tile(index % 4 * 100 + 50, (index // 4 + 0.5) * 300 / rows)
        chosen.append(getattr(scenario, value_at)(1, 1))
    # resources are still numbers in the scenario
    assert [getattr(value, 'value', value) for value in chosen] == sorted(kind.value for kind in types)

    widget.change_texture_tile(350, 299)
    assert getattr(scenario, value_at)(1, 1) == chosen[-1]


def test_load_several_scenarios(screen) -> None:
    """
    Scenarios can be loaded and created one after the other.
    """
    screen._load_scenario(server_helpers.SAVED_GAME)
    drawn = len(screen.main_map._towns)
    screen._load_scenario(server_helpers.SAVED_GAME)
    assert len(screen.main_map._towns) == drawn > 0
    _create_scenario(screen)
    assert screen.main_map._towns == []


def test_general_properties_without_title(qtbot, screen) -> None:
    """
    A scenario without a title can get one.
    """
    _create_scenario(screen)
    properties = screen.editor_scenario.scenario.properties
    properties.title = None
    widget = _open(screen, screen.general_properties_dialog, ScenarioPropertiesWidget)
    assert widget.title_edit.text() == ''
    widget.title_edit.setText('Atlantis')
    _close(qtbot, screen)

    assert properties.title == 'Atlantis'


def test_general_properties(qtbot, screen) -> None:
    """
    The years are in order and an empty title is not stored. Only looking at the defaults changes nothing.
    """
    _create_scenario(screen)
    scenario = screen.editor_scenario.scenario
    widget = _open(screen, screen.general_properties_dialog, ScenarioPropertiesWidget)
    assert (widget.game_year_from.value(), widget.game_year_to.value()) == (1814, 1914)
    _close(qtbot, screen)
    assert not screen.editor_scenario.has_unsaved_changes()

    widget = _open(screen, screen.general_properties_dialog, ScenarioPropertiesWidget)
    widget.title_edit.setText(' ')
    widget.game_year_from.setValue(1920)
    assert widget.game_year_to.value() == 1920
    widget.game_year_to.setValue(1900)
    _close(qtbot, screen)

    assert scenario.properties.title == 'New'
    assert scenario.properties.game_year_range == (1920, 1920)
    assert screen.editor_scenario.has_unsaved_changes()


def _set_nation(screen) -> None:
    """
    Open the dialog to set the nation of a land tile.
    """
    scenario = screen.editor_scenario.scenario
    scenario.set_terrain_at(0, 0, TerrainType.PLAIN)
    scenario.add_nation()
    _menu(screen, 0, 0)['Set nation'].trigger()


@pytest.mark.parametrize('open_dialog', [EditorScreen.new_scenario_dialog, EditorScreen.general_properties_dialog,
                                         EditorScreen.nations_dialog, EditorScreen.provinces_dialog, _set_nation])
def test_dialog_fits_its_content(qtbot, screen, open_dialog) -> None:
    """
    The dialogs of the editor take the size their content needs.
    """
    _create_scenario(screen)
    open_dialog(screen)
    [dialog] = screen._client.main_window.findChildren(GameDialog)

    assert dialog.size() == dialog.sizeHint()
    assert dialog.size().expandedTo(dialog.minimumSizeHint()) == dialog.size()
    _close(qtbot, screen)


@pytest.mark.parametrize('typed, expected', [('0', 100), ('5000', 500), ('1.000', 1000), ('1,000', 1000),
                                             ('abc', 100), ('42', 42)])
def test_new_scenario_has_a_valid_map_size(qtbot, screen, typed: str, expected: int) -> None:
    """
    Whatever is typed as width, the new map is 1 to 1000 tiles wide: keys that would leave the range are ignored and
    a width that is not complete keeps the previous one. Height and title have defaults.
    """
    widget = _open(screen, screen.new_scenario_dialog, NewScenarioWidget)
    width = widget.width_box
    width.lineEdit().selectAll()
    qtbot.keyClicks(width, typed)
    width.interpretText()

    widget.on_ok()
    qtbot.waitUntil(lambda: not screen._client.main_window.findChildren(GameDialog))

    scenario = screen.editor_scenario.scenario
    assert scenario.properties.title == 'Unnamed'
    assert (scenario.properties.map_columns, scenario.properties.map_rows) == (expected, 60)


def test_unsaved_changes_are_detected(qtbot, screen, tmp_path) -> None:
    """
    Only changes of the content count, not looking at it, and not after they were taken back or saved.
    """
    assert not screen.editor_scenario.has_unsaved_changes()
    screen._load_scenario(server_helpers.SAVED_GAME)
    for open_dialog, widget_class in ((screen.general_properties_dialog, ScenarioPropertiesWidget),
                                      (screen.nations_dialog, NationPropertiesWidget),
                                      (screen.provinces_dialog, ProvincePropertiesWidget)):
        _open(screen, open_dialog, widget_class)
        _close(qtbot, screen)
    assert not screen.editor_scenario.has_unsaved_changes()

    scenario = screen.editor_scenario.scenario
    nation = scenario.add_nation()
    assert screen.editor_scenario.has_unsaved_changes()
    scenario.remove_nation(nation)
    assert not screen.editor_scenario.has_unsaved_changes()

    scenario.add_road((1, 1), (1, 2))
    assert screen.editor_scenario.has_unsaved_changes()
    screen._save_scenario(str(tmp_path / 'saved.scenario'))
    assert not screen.editor_scenario.has_unsaved_changes()


def _exit_to_menu(screen) -> bool:
    """
    Exit to the main menu and return whether that happened.
    """
    {action.text(): action for action in screen._toolbar.actions()}['Exit to main menu'].trigger()
    return screen._client.switch_to_start_screen.called


def _load(screen) -> bool:
    """
    Load a scenario and return whether that happened.
    """
    before = screen.editor_scenario.scenario
    with mock.patch.object(QtWidgets.QFileDialog, 'getOpenFileName', lambda *args: (server_helpers.SAVED_GAME, '')):
        screen.load_scenario_dialog()
    return screen.editor_scenario.scenario is not before


def _new(screen) -> bool:
    """
    Open the dialog for a new scenario and return whether that happened.
    """
    screen.new_scenario_dialog()
    dialogs = screen._client.main_window.findChildren(GameDialog)
    for dialog in dialogs:
        # an open modal dialog would become the parent of the warnings in later tests
        dialog.close()
    return bool(dialogs)


def _close_window(screen) -> bool:
    """
    Close the application window and return whether that happened.
    """
    screen._client.main_window.show()
    return screen._client.main_window.close()


@pytest.mark.parametrize('leave', [_exit_to_menu, _load, _new, _close_window])
@pytest.mark.parametrize('answer, complete, file_chosen, leaves', [
    (Button.Discard, True, True, True),
    (Button.Cancel, True, True, False),
    (Button.Save, True, True, True),
    (Button.Save, True, False, False),
    (Button.Save, False, True, False),
])
def test_question_about_unsaved_changes(screen, question, monkeypatch, tmp_path, leave, answer, complete, file_chosen,
                                        leaves) -> None:
    """
    The scenario is only closed or replaced if the changes are saved or may be discarded.
    """
    _create_scenario(screen)
    scenario = screen.editor_scenario.scenario
    scenario.set_terrain_at(0, 0, TerrainType.PLAIN)
    if not complete:
        scenario.add_nation()
    saved_file = tmp_path / 'saved.scenario'
    monkeypatch.setattr(QtWidgets.QFileDialog, 'getSaveFileName',
                        lambda *args: (str(saved_file) if file_chosen else '', ''))
    question.return_value = answer

    assert leave(screen) == leaves

    question.assert_called_once()
    assert saved_file.exists() == (answer == Button.Save and leaves)
    assert screen._client.show_warning.called == (not complete)
    # the window closes at the end of the test
    question.return_value = Button.Discard


@pytest.mark.parametrize('leave', [_exit_to_menu, _load, _new, _close_window])
def test_no_question_without_changes(screen, question, leave) -> None:
    """
    A scenario without changes is closed or replaced without a question.
    """
    _create_scenario(screen)

    assert leave(screen)
    question.assert_not_called()
