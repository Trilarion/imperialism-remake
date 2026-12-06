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
Tests soundtrack playlist behavior.
"""

import unittest

from PySide6 import QtCore

from imperialism_remake.client.audio import SoundtrackPlaylist


class TestSoundtrackPlaylist(unittest.TestCase):

    """
    Represent test soundtrack playlist.
    """
    def test_next_and_previous_wrap_around(self) -> None:
        """
        Test next and previous wrap around.
        """
        playlist = SoundtrackPlaylist()
        playlist.add_track(QtCore.QUrl('file:///first.ogg'))
        playlist.add_track(QtCore.QUrl('file:///second.ogg'))
        changes = []
        playlist.currentIndexChanged.connect(changes.append)

        playlist.next()
        playlist.next()
        playlist.next()
        playlist.previous()

        self.assertEqual(changes, [0, 1, 0, 1])

    def test_empty_playlist_does_not_emit_index(self) -> None:
        """
        Test empty playlist does not emit index.
        """
        playlist = SoundtrackPlaylist()
        changes = []
        playlist.currentIndexChanged.connect(changes.append)

        playlist.next()
        playlist.previous()

        self.assertEqual(changes, [])
