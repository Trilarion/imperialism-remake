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
A clickable image in a graphics scene that fades in on hover and announces its description.
"""

import logging

from PySide6 import QtCore

from imperialism_remake.lib.gui import animations, graphics_items

logger: logging.Logger = logging.getLogger(__name__)


class DescribedPixmapItem(QtCore.QObject):
    """
    Holds together a clickable QPixmapItem and a description text.

    Emits description_change with the description when the mouse enters the item and with an
    empty string when it leaves.
    """
    description_change = QtCore.Signal(str)

    def __init__(self, parent, pixmap, description) -> None:
        """
        Initialize the instance.

        Args:
            parent: Parent QObject that owns this item.
            pixmap: Pixmap shown by the clickable item.
            description: Text announced while the mouse hovers over the item.
        """
        super().__init__(parent)
        self.description = description

        # create clickable pixmap item and create fade animation
        self.item = graphics_items.ClickablePixmapItem(pixmap)
        self.fade = animations.FadeAnimation(self.item)
        self.fade.set_duration(300)

        # wire to fade in/out
        self.item.signaller.entered.connect(self.fade.fadein)
        self.item.signaller.left.connect(self.fade.fadeout)

        # wire to show/hide description
        self.item.signaller.entered.connect(self.show_description)
        self.item.signaller.left.connect(self.hide_description)

    def show_description(self) -> None:
        """
        Announces the description.
        """
        self.description_change.emit(self.description)

    def hide_description(self) -> None:
        """
        Announces that no description is shown anymore.
        """
        self.description_change.emit('')
