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
Monitors the server state and updates it regularly
"""

from datetime import datetime

from PySide6 import QtCore, QtWidgets

from imperialism_remake.client.shell.connection import ClientNetworkConnection
from imperialism_remake.protocol import identifiers, network_client

#: Text of the status line, with the time of the last update and the number of connected clients.
STATUS_TEXT = 'Last update: {} - {} connected clients'


class ServerMonitorWidget(QtWidgets.QWidget):
    """
    Displays server stats
    """

    def __init__(self, connection: ClientNetworkConnection, *args, **kwargs) -> None:
        """
        Initialize the instance.

        Args:
            connection: The connection to the server.
            *args: Value used for args.
            **kwargs: Value used for kwargs.
        """
        super().__init__(*args, **kwargs)

        self._connection = connection

        self.layout = QtWidgets.QVBoxLayout(self)

        self.status = QtWidgets.QLabel('No information yet.')
        # wide enough for every status line, so that the dialog does not grow with the first update
        sample = STATUS_TEXT.format('00:00:00', 9999)
        self.status.setMinimumWidth(self.status.fontMetrics().horizontalAdvance(sample))
        self.layout.addWidget(self.status)
        self.layout.addStretch()

        self._connection.connect_to_system(self.update_monitor)

        # one initial update
        self.request_monitor_update()

        # set timer for following updates
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.request_monitor_update)
        self.timer.setInterval(10000)
        self.timer.start()

    def request_monitor_update(self) -> None:
        """
        Sends a request for an update of the system monitor.
        """
        self._connection.request_monitor_update_from_system()

    def update_monitor(self, client: network_client.NetworkClient, channel: identifiers.C,
                       action: identifiers.M, content) -> None:
        """
        Regular updates of the server stats

        Args:
            client: Value used for client.
            channel: Value used for channel.
            action: Value used for action.
            content: Value used for content.
        """
        # the system channel carries other messages too
        if action != identifiers.M.SYSTEM_MONITOR_UPDATE:
            return

        # get time and format it
        now = datetime.now().strftime('%H:%M:%S')

        text = STATUS_TEXT.format(now, content.number_connected_clients)
        self.status.setText(text)

    def cleanup(self, parent_widget) -> bool:
        """
        The dialog closes: stop the updates and stop listening on the system channel.

        Args:
            parent_widget: The closing dialog.

        Returns:
            True, the dialog may close.
        """
        self.timer.stop()
        self._connection.disconnect_from_system(self.update_monitor)
        return True
