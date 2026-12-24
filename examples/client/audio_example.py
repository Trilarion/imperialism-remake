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
Starts an audio player.
"""

import os
import sys

from PySide6 import QtWidgets


def playlist_index_changed(position) -> None:
    """
    Perform the playlist index changed operation.

    Args:
        position: Value used for position.
    """
    print('Next song')
    animations.Notification(window, 'Next song',
                    position_constraint=layouts.RelativeLayoutConstraint().center_horizontal().south(20))


if __name__ == '__main__':

    # add source directory to path if needed
    source_directory = os.path.realpath(
        os.path.join(os.path.abspath(os.path.dirname(__file__)), os.path.pardir, os.path.pardir, 'source'))
    if source_directory not in sys.path:
        sys.path.insert(0, source_directory)

    from imperialism_remake.client import audio
    from imperialism_remake.lib.gui import animations, layouts


    app = QtWidgets.QApplication([])

    window = QtWidgets.QWidget()
    window.show()

    # setup sound system and start playing
    audio.load_soundtrack_playlist()
    print(audio.soundtrack_playlist.media_count())
    audio.setup_soundtrack_player()
    audio.soundtrack_playlist.currentIndexChanged.connect(playlist_index_changed)
    audio.soundtrack_player.play()

    app.exec()
