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
Tests opening the preferences widget and saving changed preferences.
"""

import pytest
from PySide6 import QtCore, QtNetwork, QtWidgets

from imperialism_remake.client import preferences
from imperialism_remake.client.shell import audio, options
from imperialism_remake.client.shell.connection import ClientNetworkConnection
from imperialism_remake.lib.net import addresses
from imperialism_remake.protocol import messages
from imperialism_remake.protocol.network_client import NetworkClient


class _Reply:
    """
    A finished reply of the public IP address service.
    """

    def __init__(self, data: bytes, error=QtNetwork.QNetworkReply.NetworkError.NoError) -> None:
        self.data = data
        self.error_code = error
        self.deleted = False

    def error(self) -> QtNetwork.QNetworkReply.NetworkError:
        return self.error_code

    def errorString(self) -> str:
        return 'offline'

    def readAll(self) -> QtCore.QByteArray:
        return QtCore.QByteArray(self.data)

    def deleteLater(self) -> None:
        self.deleted = True


@pytest.fixture(autouse=True)
def default_options(monkeypatch) -> None:
    """
    Use the default options.
    """
    monkeypatch.setattr(options, '_options', {option: option.default for option in options.Option})


class _Signal:
    """
    A signal that is never emitted.
    """

    def connect(self, slot) -> None:
        pass


class _PendingReply:
    """
    A reply of the public IP address service that never finishes.
    """

    def __init__(self) -> None:
        self.finished = _Signal()


@pytest.fixture(autouse=True)
def requested_urls(monkeypatch) -> list[str]:
    """
    Records the requests for the public IP address instead of sending them to the internet.
    """
    urls = []

    def get(self, request) -> _PendingReply:
        urls.append(request.url().toString())
        return _PendingReply()
    monkeypatch.setattr(QtNetwork.QNetworkAccessManager, 'get', get)
    return urls


@pytest.fixture
def connection(qapp) -> ClientNetworkConnection:
    """
    A connection that is not connected to a server.
    """
    return ClientNetworkConnection(NetworkClient(messages.TO_CLIENT))


@pytest.fixture
def open_preferences(qtbot, connection):
    """
    Returns a function that opens the preferences and returns the texts of all labels.
    """
    def open_widget() -> list[str]:
        widget = preferences.PreferencesWidget(connection)
        qtbot.addWidget(widget)
        return [label.text() for label in widget.findChildren(QtWidgets.QLabel)]

    return open_widget


def test_opens_while_connected(open_preferences, connection, monkeypatch) -> None:
    """
    With a connection, the normal case, the address of the server is shown.
    """
    network_client = connection._network_client
    monkeypatch.setattr(network_client, 'is_connected', lambda: True)
    monkeypatch.setattr(network_client, 'peer_address', lambda: (QtNetwork.QHostAddress('127.0.0.1'), 42932))

    assert 'Connected to 127.0.0.1:42932' in open_preferences()


def test_opens_while_disconnected(open_preferences) -> None:
    """
    Without a connection this is shown instead of an address.
    """
    assert 'Disconnected' in open_preferences()


def test_local_addresses_are_shown(open_preferences, monkeypatch) -> None:
    """
    The local IP addresses are shown, or unknown if there are none.
    """
    monkeypatch.setattr(addresses, 'local_addresses', lambda: ['192.168.1.5', '10.0.0.2'])
    assert 'Local IP addresses: 192.168.1.5, 10.0.0.2' in open_preferences()

    monkeypatch.setattr(addresses, 'local_addresses', lambda: [])
    assert 'Local IP addresses: unknown' in open_preferences()


def test_local_addresses_are_reachable_from_others() -> None:
    """
    Loopback and link-local addresses, which other computers cannot reach, are left out.
    """
    for address in addresses.local_addresses():
        assert not address.startswith(('127.', '169.254.'))


def test_public_address_is_not_looked_up_on_opening(open_preferences, requested_urls) -> None:
    """
    Opening the preferences does not contact the internet.
    """
    assert 'Public IP address: not looked up' in open_preferences()
    assert requested_urls == []


def test_public_address_is_looked_up_on_request(widget, requested_urls) -> None:
    """
    The button asks the service once and is disabled until the answer arrives.
    """
    widget._public_address_button.click()

    assert requested_urls == [preferences.PUBLIC_ADDRESS_URL]
    assert not widget._public_address_button.isEnabled()
    assert widget._public_address_label.text() == 'Public IP address: looking up …'


@pytest.mark.parametrize('reply, shown', [
    (_Reply(b'192.0.2.1\n'), '192.0.2.1'),
    (_Reply(b'2001:db8::1'), '2001:db8::1'),
    (_Reply(b'<html>error</html>'), 'unknown'),
    (_Reply(b'', QtNetwork.QNetworkReply.NetworkError.HostNotFoundError), 'unknown'),
])
def test_public_address_is_shown(widget, reply, shown) -> None:
    """
    The answer of the service is shown if it is an address, otherwise unknown; the button can be used again.
    """
    widget._public_address_button.click()
    widget._show_public_address(reply)

    assert widget._public_address_label.text() == 'Public IP address: {}'.format(shown)
    assert widget._public_address_button.isEnabled()
    assert reply.deleted


class _Player:
    """
    A soundtrack player that plays nothing and only remembers its state.
    """

    def __init__(self) -> None:
        self.volume = None
        self.playing = True

    def set_volume(self, volume: int) -> None:
        self.volume = volume

    def play(self) -> None:
        self.playing = True

    def stop(self) -> None:
        self.playing = False


@pytest.fixture
def player(qapp, monkeypatch) -> _Player:
    """
    Replaces the soundtrack player.
    """
    player = _Player()
    monkeypatch.setattr(audio, 'soundtrack_player', player)
    return player


@pytest.fixture
def widget(qtbot, player, connection) -> preferences.PreferencesWidget:
    """
    The preferences widget.
    """
    widget = preferences.PreferencesWidget(connection)
    qtbot.addWidget(widget)
    return widget


def _input(widget: preferences.PreferencesWidget, option: options.Option) -> QtWidgets.QWidget:
    """
    The input widget of an option.
    """
    return next(entry for entry, entry_option in widget._check_boxes + widget._line_edits + widget._sliders
                if entry_option == option)


def _close(widget: preferences.PreferencesWidget, monkeypatch, answer: str) -> int:
    """
    Close the preferences, answering the question whether to save. Returns how often it was asked.
    """
    questions = []

    def question(*args):
        questions.append(args)
        return QtWidgets.QMessageBox.StandardButton[answer]
    monkeypatch.setattr(QtWidgets.QMessageBox, 'question', question)
    assert widget.close_request(None) is True
    return len(questions)


def test_changed_names_and_volume_are_saved(widget, player, monkeypatch, tmp_path) -> None:
    """
    Alias and volume are still changed after the options are written and read again; the volume is heard immediately.
    """
    _input(widget, options.Option.LOCALCLIENT_NAME).setText(' Carol ')
    _input(widget, options.Option.LOCALSERVER_NAME).setText('Server')
    _input(widget, options.Option.SOUNDTRACK_VOLUME).setValue(20)

    assert _close(widget, monkeypatch, 'Yes') == 1

    assert player.volume == 20
    assert player.playing
    file_name = str(tmp_path / 'options.json')
    options.save_options(file_name)
    options.load_options(file_name)
    assert options.get_option(options.Option.LOCALCLIENT_NAME) == 'Carol'
    assert options.get_option(options.Option.LOCALSERVER_NAME) == 'Server'
    assert options.get_option(options.Option.SOUNDTRACK_VOLUME) == 20


def test_changes_can_be_discarded(widget, monkeypatch) -> None:
    """
    Answering no keeps the options.
    """
    unchanged = dict(options._options)
    _input(widget, options.Option.LOCALCLIENT_NAME).setText('Carol')

    assert _close(widget, monkeypatch, 'No') == 1

    assert options._options == unchanged


def test_blank_alias_becomes_the_default(qtbot, player, connection, monkeypatch) -> None:
    """
    A blank alias is saved as the default name.
    """
    options.set_option(options.Option.LOCALCLIENT_NAME, 'Carol')
    widget = preferences.PreferencesWidget(connection)
    qtbot.addWidget(widget)
    _input(widget, options.Option.LOCALCLIENT_NAME).setText('  ')

    assert _close(widget, monkeypatch, 'Yes') == 1

    assert options.get_option(options.Option.LOCALCLIENT_NAME) == options.Option.LOCALCLIENT_NAME.default


@pytest.mark.parametrize('volume', [0, 50, 100])
def test_no_question_without_changes(qtbot, player, connection, monkeypatch, volume) -> None:
    """
    Closing unchanged preferences asks nothing, whatever the volume is.
    """
    options.set_option(options.Option.SOUNDTRACK_VOLUME, volume)
    widget = preferences.PreferencesWidget(connection)
    qtbot.addWidget(widget)

    assert _close(widget, monkeypatch, 'Yes') == 0


def test_muting_stops_the_music(widget, player, monkeypatch) -> None:
    """
    Saving the mute option stops the music.
    """
    _input(widget, options.Option.SOUNDTRACK_MUTE).setChecked(True)

    assert _close(widget, monkeypatch, 'Yes') == 1

    assert not player.playing
    assert options.get_option(options.Option.SOUNDTRACK_MUTE) is True
