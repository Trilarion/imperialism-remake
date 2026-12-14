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
Tests the nation and province dialogs of the scenario editor.
"""

import types
from unittest import mock

import pytest
from PySide6 import QtWidgets

from imperialism_remake.base.constants import NationProperty, ProvinceProperty
from imperialism_remake.client.editor.nation_properties_widget import NationPropertiesWidget
from imperialism_remake.client.editor.province_property_widget import ProvincePropertiesWidget
from imperialism_remake.client.editor.set_nation_widget import SetNationWidget
from imperialism_remake.server.models.server_scenario_base import ServerScenarioBase
from imperialism_remake.server.server_scenario import DEFAULT_NATION_COLOR, ServerScenario

# pytest-qt fails a test if a slot raises


@pytest.fixture
def server_scenario() -> ServerScenario:
    """
    A scenario with the nation Austria and its capital province Vienna.
    """
    server_scenario = ServerScenario(ServerScenarioBase())
    nation = server_scenario.add_nation()
    province = server_scenario.add_province()
    server_scenario.set_province_property(province, ProvinceProperty.NAME, 'Vienna')
    server_scenario.set_province_property(province, ProvinceProperty.TOWN_LOCATION, [0, 0])
    server_scenario.transfer_province_to_nation(province, nation)
    for key, value in ((NationProperty.NAME, 'Austria'), (NationProperty.COLOR, '#ff0000'),
                       (NationProperty.DESCRIPTION, 'An empire'), (NationProperty.CAPITAL_PROVINCE, province)):
        server_scenario.set_nation_property(nation, key, value)
    return server_scenario


@pytest.fixture
def widget(qtbot, server_scenario) -> NationPropertiesWidget:
    """
    The nation dialog, showing Austria.
    """
    widget = NationPropertiesWidget(types.SimpleNamespace(server_scenario=server_scenario), None)
    qtbot.addWidget(widget)
    return widget


def _editable(widget) -> bool:
    """
    Whether the selected nation can be changed and removed. All controls must agree.
    """
    [editable] = {item.isEnabled() for item in (widget.remove_action, widget.description_edit, widget.color_picker,
                                                widget.capital_combobox)}
    return editable


def test_select_nation_without_capital(widget, server_scenario) -> None:
    """
    The capital is empty if the capital province was removed.
    """
    assert widget.capital_combobox.currentText() == 'Vienna'

    server_scenario.remove_province(0)
    widget.reset_content()

    assert widget.description_edit.text() == 'An empire'
    assert widget.capital_combobox.currentIndex() == -1
    assert widget.provinces_combobox.count() == 0


def test_added_nation_is_selected(widget, monkeypatch) -> None:
    """
    A nation that was just added is selected and has default properties.
    """
    monkeypatch.setattr(QtWidgets.QInputDialog, 'getText', lambda *args: ('Prussia', True))
    widget.add_nation()

    assert widget.nation_combobox.currentText() == 'Prussia'
    assert widget.description_edit.text() == ''
    assert widget.capital_combobox.currentIndex() == -1
    assert widget.color.name() == DEFAULT_NATION_COLOR
    assert widget.number_provinces_label.text() == 'Provinces (0)'


def test_remove_last_nation(widget, server_scenario, monkeypatch) -> None:
    """
    Nothing is shown after the last nation was removed.
    """
    monkeypatch.setattr(QtWidgets.QMessageBox, 'question', lambda *args: QtWidgets.QMessageBox.StandardButton.Yes)
    widget.remove_nation()

    assert not server_scenario.nations()
    assert not _editable(widget)
    assert widget.nation_combobox.count() == 0
    assert widget.description_edit.text() == ''
    assert widget.capital_combobox.currentIndex() == -1
    assert widget.provinces_combobox.count() == 0


def _add_nation(server_scenario, name: str, *provinces: str) -> int:
    """
    Add a nation with provinces.
    """
    nation = server_scenario.add_nation()
    server_scenario.set_nation_property(nation, NationProperty.NAME, name)
    for province_name in provinces:
        province = server_scenario.add_province()
        server_scenario.set_province_property(province, ProvinceProperty.NAME, province_name)
        server_scenario.transfer_province_to_nation(province, nation)
    return nation


def _choose(qtbot, combobox: QtWidgets.QComboBox, text: str) -> None:
    """
    The user chooses an item by typing its text.
    """
    qtbot.keyClicks(combobox, text)
    assert combobox.currentText().startswith(text)


def test_set_nation_changes_tile_only_if_chosen(qtbot, server_scenario) -> None:
    """
    Opening the dialog or choosing the same nation or one without provinces does not change the tile.
    """
    _add_nation(server_scenario, 'Prussia', 'Berlin', 'Danzig')
    _add_nation(server_scenario, 'Sweden')
    main_map = mock.Mock()
    widget = SetNationWidget(types.SimpleNamespace(server_scenario=server_scenario), main_map, 2, 3, 1, 2)
    qtbot.addWidget(widget)

    assert (widget.nation_combobox.currentText(), widget.provinces_combobox.currentText()) == ('Prussia', 'Danzig')
    _choose(qtbot, widget.nation_combobox, 'Prussia')
    assert widget.provinces_combobox.currentText() == 'Danzig'
    widget.nation_combobox.setCurrentIndex(0)
    widget.nation_combobox.setCurrentIndex(1)
    main_map.change_nation_tile.assert_not_called()

    _choose(qtbot, widget.provinces_combobox, 'Berlin')
    main_map.change_nation_tile.assert_called_once_with(2, 3, 1)
    main_map.reset_mock()


@pytest.mark.parametrize('name, changes', [('Austria', [mock.call(2, 3, 0)]), ('Sweden', [])])
def test_set_nation_of_unassigned_tile(qtbot, server_scenario, name, changes) -> None:
    """
    Nothing is selected at first. The chosen nation gets the tile if it has a province.
    """
    _add_nation(server_scenario, 'Sweden')
    main_map = mock.Mock()
    widget = SetNationWidget(types.SimpleNamespace(server_scenario=server_scenario), main_map, 2, 3, None, None)
    qtbot.addWidget(widget)
    assert widget.nation_combobox.currentIndex() == -1

    _choose(qtbot, widget.nation_combobox, name)

    assert widget.number_provinces_label.text() == 'Provinces ({})'.format(len(changes))
    assert main_map.change_nation_tile.mock_calls == changes


def test_province_dialog_assigns_nation(qtbot, server_scenario) -> None:
    """
    The nation of a province is shown, also the one with id 0, and the chosen one is stored.
    """
    prussia = _add_nation(server_scenario, 'Prussia')
    berlin = server_scenario.add_province()
    server_scenario.set_province_property(berlin, ProvinceProperty.NAME, 'Berlin')
    widget = ProvincePropertiesWidget(types.SimpleNamespace(server_scenario=server_scenario), 0)
    qtbot.addWidget(widget)
    assert (widget.provinces_combobox.currentText(), widget.nation_combobox.currentText()) == ('Vienna', 'Austria')

    widget.provinces_combobox.setCurrentIndex(0)
    assert widget.nation_combobox.currentIndex() == -1
    assert server_scenario.nation_of_province(berlin) is None
    _choose(qtbot, widget.nation_combobox, 'Prussia')
    assert server_scenario.nation_of_province(berlin) == prussia
    assert server_scenario.provinces_of_nation(prussia) == [berlin]


def test_province_dialog_without_provinces(qtbot, server_scenario, monkeypatch) -> None:
    """
    After the last province was removed nothing can be changed or removed.
    """
    monkeypatch.setattr(QtWidgets.QMessageBox, 'question', lambda *args: QtWidgets.QMessageBox.StandardButton.Yes)
    widget = ProvincePropertiesWidget(types.SimpleNamespace(server_scenario=server_scenario))
    qtbot.addWidget(widget)
    assert widget.remove_action.isEnabled()
    widget.remove_province()

    assert not server_scenario.provinces()
    assert not widget.remove_action.isEnabled()
    assert not widget.nation_combobox.isEnabled()
    assert widget.nation_combobox.currentIndex() == -1


def test_dialog_without_nations(qtbot, monkeypatch) -> None:
    """
    Without nations nothing can be changed or removed until a nation is added.
    """
    scenario = types.SimpleNamespace(server_scenario=ServerScenario(ServerScenarioBase()))
    widget = NationPropertiesWidget(scenario, None)
    qtbot.addWidget(widget)
    assert not _editable(widget)

    monkeypatch.setattr(QtWidgets.QInputDialog, 'getText', lambda *args: ('Prussia', True))
    widget.add_nation()

    assert widget.nation_combobox.currentText() == 'Prussia'
    assert _editable(widget)


@pytest.fixture(params=['nation', 'province'])
def names(request, qtbot, server_scenario) -> types.SimpleNamespace:
    """
    The nation or province dialog: how to add a name, all names and the selected one. Vienna and Austria exist.
    """
    scenario = types.SimpleNamespace(server_scenario=server_scenario)
    if request.param == 'nation':
        widget = NationPropertiesWidget(scenario, None)
        add, combobox, existing = widget.add_nation, widget.nation_combobox, 'Austria'
    else:
        widget = ProvincePropertiesWidget(scenario)
        add, combobox, existing = widget.add_province, widget.provinces_combobox, 'Vienna'
    qtbot.addWidget(widget)
    return types.SimpleNamespace(widget=widget, add=add, existing=existing, selected=combobox.currentText,
                                 all=lambda: [combobox.itemText(index) for index in range(combobox.count())])


def _answer(monkeypatch, *answers: tuple[str, bool]) -> tuple[mock.Mock, mock.Mock]:
    """
    The user gives these answers to the questions for a name.

    Returns:
        The mocks of the question and of the warning.
    """
    question, warning = mock.Mock(side_effect=answers), mock.Mock()
    monkeypatch.setattr(QtWidgets.QInputDialog, 'getText', question)
    monkeypatch.setattr(QtWidgets.QMessageBox, 'warning', warning)
    return question, warning


@pytest.mark.parametrize('refused, message', [('', 'Please enter a name.'), ('  ', 'Please enter a name.'),
                                              ('{}', 'The name {} is already used.'),
                                              (' {} ', 'The name {} is already used.')])
def test_refused_name_can_be_corrected(names, monkeypatch, refused, message) -> None:
    """
    Empty and used names are refused with a message, then the refused text is offered again.
    """
    existing = names.existing.upper()  # case makes no difference
    refused, message = refused.format(existing), message.format(existing)
    question, warning = _answer(monkeypatch, (refused, True), ('Zeta', True))
    names.add()

    assert [call.args[-1] for call in question.call_args_list] == ['', refused]
    assert [call.args[-1] for call in warning.call_args_list] == [message]
    assert names.all() == [names.existing, 'Zeta']


@pytest.mark.parametrize('answers', [[('Zeta', False)], [('', True), ('', False)]])
def test_cancel_adds_nothing(names, monkeypatch, answers) -> None:
    """
    Nothing is added if the user cancels, also not after a refused name.
    """
    question, _ = _answer(monkeypatch, *answers)
    names.add()

    assert question.call_count == len(answers)
    assert names.all() == [names.existing]


@pytest.mark.parametrize('text', ['Österreich-Ungarn', "Côte d'Ivoire", '  Zeta ', 'Aachen'])
def test_added_name_is_selected(names, monkeypatch, text) -> None:
    """
    All characters are allowed, surrounding spaces are removed and the new entry is selected wherever it is sorted.
    """
    _, warning = _answer(monkeypatch, (text, True))
    names.add()

    warning.assert_not_called()
    assert names.selected() == text.strip()
    assert len(names.all()) == 2


def test_edits_are_stored_for_selected_nation(qtbot, server_scenario) -> None:
    """
    The description and the capital are stored for the selected nation, selecting nations changes nothing.
    """
    # Prussia (1) with the provinces Berlin (1) and Danzig (2), without a capital
    prussia = _add_nation(server_scenario, 'Prussia', 'Berlin', 'Danzig')
    widget = NationPropertiesWidget(types.SimpleNamespace(server_scenario=server_scenario), None)
    qtbot.addWidget(widget)
    nations = server_scenario.get_scenario_base().nations

    widget.nation_combobox.setCurrentIndex(1)
    assert widget.capital_combobox.currentIndex() == -1
    widget.nation_combobox.setCurrentIndex(0)
    widget.nation_combobox.setCurrentIndex(1)
    assert NationProperty.DESCRIPTION not in nations[prussia]
    assert NationProperty.CAPITAL_PROVINCE not in nations[prussia]

    qtbot.keyClicks(widget.description_edit, 'A kingdom')
    widget.capital_combobox.setFocus()
    qtbot.keyClicks(widget.capital_combobox, 'Danzig')

    assert nations[prussia][NationProperty.DESCRIPTION] == 'A kingdom'
    assert nations[prussia][NationProperty.CAPITAL_PROVINCE] == 2
    widget.nation_combobox.setCurrentIndex(0)
    assert (widget.description_edit.text(), widget.capital_combobox.currentText()) == ('An empire', 'Vienna')
    assert nations[0][NationProperty.DESCRIPTION] == 'An empire'
    assert nations[0][NationProperty.CAPITAL_PROVINCE] == 0
    widget.nation_combobox.setCurrentIndex(1)
    assert (widget.description_edit.text(), widget.capital_combobox.currentText()) == ('A kingdom', 'Danzig (no town)')
