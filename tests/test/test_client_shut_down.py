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
Tests that every close of the main window, by the exit of the start screen, the close button or Alt+F4, shuts the
client down, and that the shut down closes the server monitor before it stops the server.
"""

from types import SimpleNamespace

from PySide6 import QtCore, QtWidgets

from imperialism_remake.client import server_monitor
from imperialism_remake.client.client import client as client_module
from imperialism_remake.client.client.client import Client, MainWindow
from imperialism_remake.client.client.client_network_connection import ClientNetworkConnection
from imperialism_remake.client.shell import options
from imperialism_remake.protocol import messages
from imperialism_remake.protocol.network_client import NetworkClient


class _RefuseClose(QtCore.QObject):
    """
    Stops every close of the watched window, as the editor does when the user keeps unsaved changes.
    """

    def eventFilter(self, watched: QtCore.QObject, event: QtCore.QEvent) -> bool:  # noqa: N802
        """
        Stops close events.

        Args:
            watched: The window.
            event: Any event of the window.

        Returns:
            Whether the event is not handled any further.
        """
        if event.type() == QtCore.QEvent.Type.Close:
            event.ignore()
            return True
        return super().eventFilter(watched, event)


def test_closing_main_window_emits_closing(qtbot) -> None:
    """
    Closing the main window, as its close button and Alt+F4 do, emits closing.
    """
    main_window = MainWindow()
    qtbot.addWidget(main_window)
    main_window.show()

    with qtbot.waitSignal(main_window.closing, timeout=1000):
        assert main_window.close()


def test_stopped_close_does_not_emit_closing(qtbot) -> None:
    """
    If an event filter stops the close, the window stays open and closing is not emitted.
    """
    main_window = MainWindow()
    qtbot.addWidget(main_window)
    refuse = _RefuseClose()
    main_window.installEventFilter(refuse)
    main_window.show()
    emitted = []
    main_window.closing.connect(lambda: emitted.append(True))

    assert not main_window.close()

    assert main_window.isVisible()
    assert emitted == []
    main_window.removeEventFilter(refuse)


def test_quit_closes_main_window(qtbot) -> None:
    """
    The exit of the start screen closes the main window, which then shuts the client down.
    """
    main_window = MainWindow()
    qtbot.addWidget(main_window)
    main_window.show()
    shut_downs = []
    main_window.closing.connect(lambda: shut_downs.append(True))

    Client.quit(SimpleNamespace(main_window=main_window))

    assert not main_window.isVisible()
    assert shut_downs == [True]


def test_shut_down_closes_monitor_before_stopping_server(qtbot, monkeypatch) -> None:
    """
    The shut down stores the window state, stops the music, closes an open server monitor and only then stops the
    local server.
    """
    connection = ClientNetworkConnection(NetworkClient(messages.TO_CLIENT))
    monkeypatch.setattr(connection, 'request_monitor_update_from_system', lambda: None)
    monkeypatch.setattr(server_monitor, 'network_connection', connection)
    changed_options = {}
    monkeypatch.setattr(options, 'set_option', lambda option, value: changed_options.update({option: value}))
    events = []
    monkeypatch.setattr(client_module.audio, 'soundtrack_player', SimpleNamespace(stop=lambda: events.append('music')))
    monkeypatch.setattr(client_module, 'network_connection', SimpleNamespace(
        stop=lambda: events.append(f'server, monitor open: {fake_client.server_monitor_open}')))
    main_window = QtWidgets.QWidget()
    qtbot.addWidget(main_window)
    fake_client = SimpleNamespace(main_window=main_window, show_help_browser=lambda: None,
                                  server_monitor_dialog=None, server_monitor_open=False)
    Client.show_server_monitor(fake_client)
    monitor = fake_client.server_monitor_dialog.findChild(server_monitor.ServerMonitorWidget)

    Client.shut_down(fake_client)

    assert set(changed_options) == {options.Option.MAINWINDOW_BOUNDS, options.Option.MAINWINDOW_MAXIMIZED}
    assert events == ['music', 'server, monitor open: False']
    assert not monitor.timer.isActive()
