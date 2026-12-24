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
The dialog of the game with its icons and style.
"""

from imperialism_remake.client.shell import icons
from imperialism_remake.lib.gui import dialogs


class GameDialog(dialogs.FramelessDialog):
    """
    A frameless dialog with the icons of the game.

    Reference it in stylesheets with 'game-dialog'.
    """

    def __init__(self, parent, content, **kwargs) -> None:
        """
        Initialize the instance.

        Args:
            parent: Parent widget.
            content: Widget shown in the dialog.
            **kwargs: Further arguments of the frameless dialog, for example title, modal or close_callback.
        """
        super().__init__(parent, content, icons.load_ui_icon('icon.help.svg'), icons.load_ui_icon('icon.close.svg'),
                         object_name='game-dialog', **kwargs)
