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
Tests the order of the tracks in a playlist and playing them.
"""

import types
import unittest

from PySide6 import QtCore, QtMultimedia

from imperialism_remake.lib.gui.music_player import Playlist, PlaylistPlayer


class TestPlaylist(unittest.TestCase):

    """
    Represent test playlist.
    """
    def test_next_and_previous_wrap_around(self) -> None:
        """
        Test next and previous wrap around.
        """
        playlist = Playlist()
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
        playlist = Playlist()
        changes = []
        playlist.currentIndexChanged.connect(changes.append)

        playlist.next()
        playlist.previous()

        self.assertEqual(changes, [])


def test_player_continues_with_the_next_track(qapp) -> None:
    """
    The first track is selected at the start, at its end the next one is played.
    """
    playlist = Playlist()
    urls = [QtCore.QUrl('file:///first.ogg'), QtCore.QUrl('file:///second.ogg')]
    for url in urls:
        playlist.add_track(url)
    player = PlaylistPlayer(playlist)
    assert player._media_player.source() == urls[0]

    player.set_volume(20)
    assert round(player._media_player.audioOutput().volume(), 3) == 0.2

    played = []
    media_player = player._media_player
    player._media_player = types.SimpleNamespace(
        play=lambda: played.append(media_player.source()), setSource=media_player.setSource,
        playbackState=lambda: QtMultimedia.QMediaPlayer.PlaybackState.StoppedState)
    player._handle_media_status(QtMultimedia.QMediaPlayer.MediaStatus.EndOfMedia)

    assert played == [urls[1]]
