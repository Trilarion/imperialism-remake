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
Tests the game lobby: which scenario or saved game is previewed and started, that only the awaited replies are shown
and that pages stop their network communication when they are left.
"""

import gc

import pytest
from PySide6 import QtWidgets

from imperialism_remake.client.client import client_network_connection
from imperialism_remake.client.lobby.game_lobby_widget import GameLobbyWidget
from imperialism_remake.client.lobby.single_player_scenario_preview import SinglePlayerScenarioPreview
from imperialism_remake.client.lobby.single_player_scenario_title_selection import SinglePlayerScenarioTitleSelection
from imperialism_remake.lib.gui.hover_path_item import HoverPathItem
from imperialism_remake.protocol import identifiers, messages
from imperialism_remake.protocol.network_client import NetworkClient

SCENARIO_LIST = messages.ScenarioList(scenarios=[
    messages.ScenarioEntry(title='Africa', scenario='a.scenario'),
    messages.ScenarioEntry(title='Europe 1814', scenario='Europe1814.scenario')])


def make_preview(**source) -> messages.ScenarioPreview:
    """
    A preview of a 2x1 map with two nations, which are not sorted by name.

    Args:
        **source: The scenario id or file name.
    """
    return messages.ScenarioPreview(
        **source, title='Title', description='About the scenario', map_columns=2, map_rows=1, map=[3, 2],
        nations=[messages.PreviewNation(id=3, name='Sweden', color='#0000ff', description='About Sweden'),
                 messages.PreviewNation(id=2, name='France', color='#ff0000', description='About France')])


def receive(lobby, action: identifiers.M, content) -> None:
    """
    Deliver a message on the lobby channel directly to the lobby.
    """
    lobby._receive_lobby_messages(None, identifiers.C.LOBBY, action, content)


@pytest.fixture
def lobby(qapp, monkeypatch):
    """
    A game lobby whose network requests are recorded instead of sent.
    """
    connection = client_network_connection.network_connection
    for name in ['connect_to_lobby', 'disconnect_from_lobby', 'request_scenario_list_from_lobby']:
        monkeypatch.setattr(connection, name, lambda *args: None)
    lobby = GameLobbyWidget()
    lobby.preview_requests = []
    lobby.started = []
    monkeypatch.setattr(connection, 'request_scenario_preview_from_lobby', lobby.preview_requests.append)
    lobby.single_player_start.connect(lobby.started.append)
    return lobby


def test_new_game_uses_scenario_id(lobby) -> None:
    """
    A scenario selected from the list is previewed and started by its id.
    """
    lobby.toggled_single_player_scenario_selection(True)
    receive(lobby, identifiers.M.LOBBY_SCENARIO_CORE_LIST, SCENARIO_LIST)
    lobby.content.list.setCurrentRow(1)

    assert lobby.preview_requests == [messages.ScenarioPreviewRequest(scenario='Europe1814.scenario')]
    receive(lobby, identifiers.M.LOBBY_SCENARIO_PREVIEW, make_preview(scenario='Europe1814.scenario'))
    assert isinstance(lobby.content, SinglePlayerScenarioPreview)
    lobby.content.nations_list.setCurrentRow(1)
    lobby.content.start_scenario_clicked()
    assert lobby.started == [messages.GameLoadRequest(scenario='Europe1814.scenario', nation=3)]


def test_continue_saved_game_uses_file_name(lobby, monkeypatch) -> None:
    """
    A saved game chosen in the file dialog is previewed and started by its file name.
    """
    monkeypatch.setattr(QtWidgets.QFileDialog, 'getOpenFileName', lambda *args: ('C:/saves/game.scenario', ''))

    lobby.toggled_single_player_load_scenario(True)

    assert lobby.preview_requests == [messages.ScenarioPreviewRequest(file_name='C:/saves/game.scenario')]
    receive(lobby, identifiers.M.LOBBY_SCENARIO_PREVIEW, make_preview(file_name='C:/saves/game.scenario'))
    lobby.content.nations_list.setCurrentRow(0)
    lobby.content.start_scenario_clicked()
    assert lobby.started == [messages.GameLoadRequest(file_name='C:/saves/game.scenario', nation=2)]


def test_title_selection_ignores_other_replies(lobby) -> None:
    """
    Client names and a late preview do not disturb the page waiting for the scenario list.
    """
    lobby.single_player_scenario_selection_preview(messages.ScenarioPreviewRequest(scenario='a.scenario'))
    lobby.toggled_single_player_scenario_selection(True)
    loading = lobby.content

    receive(lobby, identifiers.M.LOBBY_CONNECTED_CLIENTS, messages.ClientNames(names=['Alice']))
    receive(lobby, identifiers.M.LOBBY_SCENARIO_PREVIEW, make_preview(scenario='a.scenario'))
    assert lobby.content is loading

    receive(lobby, identifiers.M.LOBBY_SCENARIO_CORE_LIST, SCENARIO_LIST)
    assert isinstance(lobby.content, SinglePlayerScenarioTitleSelection)


def test_map_selects_nation_with_same_name(qtbot) -> None:
    """
    A click on the map selects the clicked nation, also if another one has the same name.
    """
    preview = make_preview(scenario='a.scenario')
    for nation in preview.nations:
        nation.name = 'Prussia'
    widget = SinglePlayerScenarioPreview(preview)
    qtbot.addWidget(widget)
    items = [item for item in widget.map_scene.items() if isinstance(item, HoverPathItem)]
    assert len(items) == 2

    for item in items:
        item.signaller.clicked.emit(None)
        # the map has one row
        assert widget.selected_nation == preview.map[int(item.path().boundingRect().x())]


def test_preview_of_other_request_is_ignored(lobby) -> None:
    """
    Only the preview that was requested last is shown.
    """
    lobby.single_player_scenario_selection_preview(messages.ScenarioPreviewRequest(scenario='a.scenario'))
    lobby.single_player_scenario_selection_preview(messages.ScenarioPreviewRequest(file_name='b.scenario'))
    loading = lobby.content

    receive(lobby, identifiers.M.LOBBY_SCENARIO_PREVIEW, make_preview(scenario='a.scenario'))
    assert lobby.content is loading

    preview = make_preview(file_name='b.scenario')
    receive(lobby, identifiers.M.LOBBY_SCENARIO_PREVIEW, preview)
    assert lobby.content.preview is preview


def _label_and_button(widget) -> tuple[str, QtWidgets.QPushButton]:
    """
    The text and the button of the page shown for a refused preview.
    """
    return widget.findChild(QtWidgets.QLabel).text(), widget.findChild(QtWidgets.QPushButton)


def test_refused_scenario_leads_back_to_list(lobby) -> None:
    """
    If a scenario is not available, the user is told so and can return to the scenario list.
    """
    lobby.single_player_scenario_selection_preview(messages.ScenarioPreviewRequest(scenario='a.scenario'))
    receive(lobby, identifiers.M.LOBBY_SCENARIO_PREVIEW_REFUSED, messages.ScenarioPreviewRefused(scenario='a.scenario'))

    text, button = _label_and_button(lobby.content)
    assert text == 'This scenario is not available.'
    assert button.text() == 'Back to scenario list'
    button.click()
    receive(lobby, identifiers.M.LOBBY_SCENARIO_CORE_LIST, SCENARIO_LIST)
    assert isinstance(lobby.content, SinglePlayerScenarioTitleSelection)


def test_refused_saved_game_offers_another_file(lobby, monkeypatch) -> None:
    """
    If a saved game cannot be opened, the user is told so and can choose another file. Cancelling the file dialog
    keeps the message.
    """
    lobby.single_player_scenario_selection_preview(messages.ScenarioPreviewRequest(file_name='bad.scenario'))
    receive(lobby, identifiers.M.LOBBY_SCENARIO_PREVIEW_REFUSED,
            messages.ScenarioPreviewRefused(file_name='bad.scenario'))

    refused = lobby.content
    text, button = _label_and_button(refused)
    assert text == 'This saved game could not be opened.'
    assert button.text() == 'Choose another file'

    monkeypatch.setattr(QtWidgets.QFileDialog, 'getOpenFileName', lambda *args: ('', ''))
    button.click()
    assert lobby.content is refused

    monkeypatch.setattr(QtWidgets.QFileDialog, 'getOpenFileName', lambda *args: ('good.scenario', ''))
    button.click()
    assert lobby.preview_requests[-1] == messages.ScenarioPreviewRequest(file_name='good.scenario')


def test_late_refusal_is_ignored(lobby) -> None:
    """
    A refusal for another request or after leaving the page is not shown.
    """
    refused = messages.ScenarioPreviewRefused(scenario='a.scenario')
    lobby.single_player_scenario_selection_preview(messages.ScenarioPreviewRequest(scenario='a.scenario'))
    lobby.single_player_scenario_selection_preview(messages.ScenarioPreviewRequest(scenario='b.scenario'))
    loading = lobby.content
    receive(lobby, identifiers.M.LOBBY_SCENARIO_PREVIEW_REFUSED, refused)
    assert lobby.content is loading

    lobby.toggled_single_player_scenario_selection(True)
    loading = lobby.content
    receive(lobby, identifiers.M.LOBBY_SCENARIO_PREVIEW_REFUSED, refused)
    assert lobby.content is loading


def test_destroying_lobby_with_replaced_page(qtbot, monkeypatch) -> None:
    """
    Deleting a replaced page after the lobby was given up does not crash the application, which PySide does if a signal
    of the page is connected to a lambda that holds the last reference to the lobby.
    """
    connection = client_network_connection.network_connection
    for name in ['connect_to_lobby', 'request_scenario_preview_from_lobby']:
        monkeypatch.setattr(connection, name, lambda *args: None)
    lobby = GameLobbyWidget()
    request = messages.ScenarioPreviewRequest(scenario='a.scenario')
    lobby.single_player_scenario_selection_preview(request)
    receive(lobby, identifiers.M.LOBBY_SCENARIO_PREVIEW_REFUSED, messages.ScenarioPreviewRefused(scenario='a.scenario'))
    lobby.single_player_scenario_selection_preview(request)

    del lobby
    gc.collect()
    qtbot.wait(10)


def test_title_selection_shows_scenarios(qtbot) -> None:
    """
    The title selection lists the titles and emits the id of the selected scenario.
    """
    widget = SinglePlayerScenarioTitleSelection(SCENARIO_LIST)
    qtbot.addWidget(widget)

    assert [widget.list.item(row).text() for row in range(widget.list.count())] == ['Africa', 'Europe 1814']
    with qtbot.waitSignal(widget.title_selected) as selected:
        widget.list.setCurrentRow(1)
    assert selected.args == ['Europe1814.scenario']


@pytest.mark.parametrize('count', [2, 100])
def test_title_selection_fits_into_lobby(lobby, qtbot, count) -> None:
    """
    The title list is as high as its titles need and scrolls if the lobby has not enough room for all of them.
    """
    scenario_list = messages.ScenarioList(scenarios=[
        messages.ScenarioEntry(title=f'Scenario {index}', scenario=f'{index}.scenario') for index in range(count)])
    qtbot.addWidget(lobby)
    lobby.setFixedSize(900, 700)  # like the lobby dialog
    lobby.show()
    lobby.toggled_single_player_scenario_selection(True)
    receive(lobby, identifiers.M.LOBBY_SCENARIO_CORE_LIST, scenario_list)
    title_list = lobby.content.list
    qtbot.waitUntil(title_list.isVisible)
    qtbot.wait(10)

    corners = title_list.rect().topLeft(), title_list.rect().bottomRight()
    assert all(lobby.rect().contains(title_list.mapTo(lobby, corner)) for corner in corners)
    last = title_list.visualItemRect(title_list.item(count - 1))
    if count == 2:
        assert title_list.viewport().rect().contains(last)
        assert not title_list.verticalScrollBar().isVisible()
    else:
        assert not title_list.viewport().rect().contains(last)
        assert title_list.verticalScrollBar().isVisible()
        title_list.scrollToItem(title_list.item(count - 1))
        assert title_list.viewport().rect().contains(title_list.visualItemRect(title_list.item(count - 1)))


def test_preview_shows_nations(qtbot) -> None:
    """
    The preview lists the nations by name and emits the id of the selected nation on start.
    """
    widget = SinglePlayerScenarioPreview(make_preview(scenario='a.scenario'))
    qtbot.addWidget(widget)

    assert widget.description.toPlainText() == 'About the scenario'
    assert [widget.nations_list.item(row).text() for row in range(2)] == ['France', 'Sweden']
    with qtbot.assertNotEmitted(widget.nation_selected):
        widget.start_scenario_clicked()
    widget.nations_list.setCurrentRow(1)
    assert widget.nation_info.toPlainText() == 'About Sweden'
    with qtbot.waitSignal(widget.nation_selected) as selected:
        widget.start_scenario_clicked()
    assert selected.args == [3]


@pytest.fixture
def network_lobby(qapp, monkeypatch):
    """
    A game lobby on a fresh network client that pretends to be connected and records what it sends.
    """
    network_client = NetworkClient(messages.TO_CLIENT)
    network_client.sent = []
    monkeypatch.setattr(network_client, 'send',
                        lambda channel, action, content=None: network_client.sent.append(action))
    monkeypatch.setattr(network_client, 'is_connected', lambda: True)
    monkeypatch.setattr(client_network_connection.network_connection, '_network_client', network_client)
    lobby = GameLobbyWidget()
    lobby.network_client = network_client
    return lobby


def test_leaving_server_lobby_ends_chat(network_lobby) -> None:
    """
    Switching from the server lobby to another lobby page unsubscribes from the chat and removes its receivers.
    """
    network_client = network_lobby.network_client
    network_lobby.toggled_server_lobby(True)
    assert identifiers.M.CHAT_SUBSCRIBE in network_client.sent

    network_lobby.toggled_single_player_scenario_selection(True)

    assert identifiers.M.CHAT_UNSUBSCRIBE in network_client.sent
    assert identifiers.C.CHAT not in network_client.channels
    assert network_client.channels[identifiers.C.LOBBY].callbacks == [network_lobby._receive_lobby_messages]


def test_server_lobby_shows_chat_log(network_lobby) -> None:
    """
    The server lobby requests the chat log, which replaces messages shown before it arrived. Messages are plain text.
    """
    network_client = network_lobby.network_client
    network_lobby.toggled_server_lobby(True)
    assert network_client.sent.index(identifiers.M.CHAT_SUBSCRIBE) < network_client.sent.index(identifiers.M.CHAT_LOG)
    channel = network_client.channels[identifiers.C.CHAT]

    for action, content in [(identifiers.M.CHAT_MESSAGE, messages.ChatText(text='second')),
                            (identifiers.M.CHAT_LOG, messages.ChatLog(messages=['first', 'second'])),
                            (identifiers.M.CHAT_MESSAGE, messages.ChatText(text='<b>third</b>'))]:
        channel.received.emit(network_client, identifiers.C.CHAT, action, content)

    assert network_lobby.content.chat_log_text_edit.toPlainText() == 'first\nsecond\n<b>third</b>'


@pytest.mark.parametrize('option, name', [('Alice', 'Alice'), ('', 'Bob'), ('  ', 'Bob')])
def test_blank_client_name_is_replaced(monkeypatch, option, name) -> None:
    """
    The default name is sent instead of a blank one, the server would not let the client use the lobby.
    """
    network_client = NetworkClient(messages.TO_CLIENT)
    sent = []
    monkeypatch.setattr(network_client, 'send', lambda channel, action, content: sent.append((action, content)))
    monkeypatch.setattr(client_network_connection.options, 'get_option', lambda _: option)

    client_network_connection.ClientNetworkConnection(network_client).send_client_name()

    assert sent == [(identifiers.M.GENERAL_NAME, messages.ClientName(name=name))]


def test_late_reply_does_not_replace_server_lobby(network_lobby) -> None:
    """
    A reply arriving after switching to the server lobby is not shown, the server lobby gets its own messages.
    """
    network_lobby.toggled_single_player_scenario_selection(True)
    network_lobby.toggled_server_lobby(True)
    server_lobby = network_lobby.content
    channel = network_lobby.network_client.channels[identifiers.C.LOBBY]

    for action, content in [(identifiers.M.LOBBY_SCENARIO_CORE_LIST, SCENARIO_LIST),
                            (identifiers.M.LOBBY_CONNECTED_CLIENTS, messages.ClientNames(names=['Alice']))]:
        channel.received.emit(network_lobby.network_client, identifiers.C.LOBBY, action, content)

    assert network_lobby.content is server_lobby
    assert server_lobby.client_list_widget.count() == 1


def test_closing_lobby_stops_its_content(network_lobby) -> None:
    """
    Closing the lobby dialog lets the shown page stop its network communication.
    """
    network_client = network_lobby.network_client
    network_lobby.toggled_server_lobby(True)

    assert network_lobby.cleanup(None) is True

    assert identifiers.M.CHAT_UNSUBSCRIBE in network_client.sent
    assert network_client.channels == {}


def test_closing_lobby_while_waiting(network_lobby) -> None:
    """
    Closing the lobby dialog before a reply arrived leaves no receivers behind.
    """
    network_lobby.toggled_single_player_scenario_selection(True)

    assert network_lobby.cleanup(None) is True

    assert network_lobby.network_client.channels == {}


def test_stopping_twice_is_harmless(network_lobby) -> None:
    """
    A page may be stopped again, for example after it already unsubscribed itself.
    """
    network_lobby.toggled_server_lobby(True)
    network_lobby.content.stop()
    network_lobby.content.stop()

    channels = network_lobby.network_client.channels
    assert list(channels) == [identifiers.C.LOBBY]
    assert channels[identifiers.C.LOBBY].callbacks == [network_lobby._receive_lobby_messages]
