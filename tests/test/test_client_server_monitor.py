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
Tests that closing the server monitor stops its updates without disturbing other receivers of the system channel, and
that at most one server monitor is open.
"""

from types import SimpleNamespace

from PySide6 import QtWidgets

from imperialism_remake.base import constants
from imperialism_remake.base.network import NetworkClient
from imperialism_remake.client import server_monitor
from imperialism_remake.client.client.client import Client
from imperialism_remake.client.client.client_network_connection import ClientNetworkConnection
from imperialism_remake.client.graphics.game_dialog import GameDialog
from imperialism_remake.server import messages


def test_closing_monitor_keeps_game_start_receiver(qapp, monkeypatch) -> None:
    """
    Closing the monitor dialog stops the timer and removes only the monitor from the system channel; the client's
    receiver of game load responses stays connected.
    """
    network_client = NetworkClient(messages.TO_CLIENT)
    connection = ClientNetworkConnection(network_client)
    requests = []
    monkeypatch.setattr(connection, 'request_monitor_update_from_system', lambda: requests.append(True))
    monkeypatch.setattr(server_monitor, 'network_connection', connection)

    def game_start_receiver(*letter) -> None:
        pass

    connection.connect_to_system(game_start_receiver)
    main_window = QtWidgets.QWidget()
    monitor = server_monitor.ServerMonitorWidget()
    dialog = GameDialog(main_window, monitor, modal=False, title='Server Monitor', close_callback=monitor.cleanup)
    dialog.show()
    assert requests == [True]

    dialog.close()

    assert not monitor.timer.isActive()
    assert network_client.channels[constants.C.SYSTEM].callbacks == [game_start_receiver]


def test_status_line_fits_from_the_start(qtbot, monkeypatch) -> None:
    """
    The status line is wide enough for every update from the start, so the dialog does not grow with the first one.
    """
    connection = ClientNetworkConnection(NetworkClient(messages.TO_CLIENT))
    monkeypatch.setattr(connection, 'request_monitor_update_from_system', lambda: None)
    monkeypatch.setattr(server_monitor, 'network_connection', connection)
    monitor = server_monitor.ServerMonitorWidget()
    qtbot.addWidget(monitor)
    width = monitor.status.minimumWidth()

    monitor.update_monitor(None, constants.C.SYSTEM, constants.M.SYSTEM_MONITOR_UPDATE,
                           messages.MonitorUpdate(number_connected_clients=12))
    monitor.cleanup(None)

    assert monitor.status.sizeHint().width() <= width


def test_second_show_reuses_open_monitor(qtbot, monkeypatch) -> None:
    """
    Showing the server monitor while it is open does not open a second one; after closing it, a new one opens.
    """
    connection = ClientNetworkConnection(NetworkClient(messages.TO_CLIENT))
    requests = []
    monkeypatch.setattr(connection, 'request_monitor_update_from_system', lambda: requests.append(True))
    monkeypatch.setattr(server_monitor, 'network_connection', connection)
    main_window = QtWidgets.QWidget()
    qtbot.addWidget(main_window)
    fake_client = SimpleNamespace(main_window=main_window, show_help_browser=lambda: None,
                                  server_monitor_dialog=None, server_monitor_open=False)

    Client.show_server_monitor(fake_client)
    dialog = fake_client.server_monitor_dialog
    Client.show_server_monitor(fake_client)

    assert fake_client.server_monitor_dialog is dialog
    assert requests == [True]

    dialog.close()
    assert not fake_client.server_monitor_open

    Client.show_server_monitor(fake_client)
    assert fake_client.server_monitor_open
    assert fake_client.server_monitor_dialog is not dialog
    assert requests == [True, True]
    fake_client.server_monitor_dialog.close()
