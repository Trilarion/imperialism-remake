"""

Tests soundtrack playlist behavior.

Copyright (c) 2026 The Imperialism Remake team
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
