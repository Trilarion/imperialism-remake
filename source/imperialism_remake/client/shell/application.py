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
What the screens may use of the running application, without knowing the class that provides it.
"""

import typing

from PySide6 import QtWidgets

from imperialism_remake.client.shell.connection import ClientNetworkConnection
from imperialism_remake.lib.gui import widgets


class Application(typing.Protocol):
    """
    The running application as seen by its screens.
    """

    #: the window that contains the screens, the parent of dialogs
    main_window: QtWidgets.QWidget
    #: exchanges the screen shown in the main window
    widget_switcher: widgets.WidgetSwitcher
    #: the connection to the server
    connection: ClientNetworkConnection

    def switch_to_start_screen(self) -> None:
        """
        Leave the current screen for the start screen.
        """

    def load_saved_game(self, file_name: str) -> None:
        """
        Ask the server to load a saved game. The new game is shown and confirmed once the server has loaded it.

        Args:
            file_name: The file.
        """

    def show_help_browser(self, path: str | None = None, section: str | None = None) -> None:
        """
        Show a page of the help in the browser.

        Args:
            path: The page, the index if there is none.
            section: Optional id of the section of the page to show.
        """

    def show_warning(self, text: str) -> None:
        """
        Show a warning without blocking.

        Args:
            text: The text of the warning.
        """

    def schedule_notification(self, text: str) -> None:
        """
        Show a notification, after those that are already waiting.

        Args:
            text: The text of the notification.
        """
