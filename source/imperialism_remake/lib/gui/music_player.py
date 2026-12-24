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
Plays the tracks of a playlist in a loop.
"""

from PySide6 import QtCore, QtMultimedia


class Playlist(QtCore.QObject):
    """
    Stores the URLs of tracks and advances through them in a loop.
    """

    currentIndexChanged = QtCore.Signal(int)

    def __init__(self) -> None:
        """
        Initialize an empty playlist with no selected track.
        """
        super().__init__()
        self._tracks: list[QtCore.QUrl] = []
        self._current_index = -1

    def add_track(self, url: QtCore.QUrl) -> None:
        """
        Add a track URL to the end of the playlist.

        Args:
            url: URL of the track to add.
        """
        self._tracks.append(url)

    def media_count(self) -> int:
        """
        Return the number of tracks in the playlist.

        Returns:
            Result produced by this operation.
        """
        return len(self._tracks)

    def track(self, index: int) -> QtCore.QUrl:
        """
        Return the URL at a playlist position.

        Args:
            index: Zero-based position of the requested track.

        Returns:
            URL stored at the requested position.

        Raises:
            IndexError: If the index is outside the playlist.
        """
        return self._tracks[index]

    def next(self) -> None:
        """
        Select the next track, wrapping to the first track when needed.
        """
        self._select(self._current_index + 1)

    def previous(self) -> None:
        """
        Select the previous track, wrapping to the last track when needed.
        """
        self._select(self._current_index - 1)

    def _select(self, index: int) -> None:
        """
        Select a track and emit its updated index.

        Args:
            index: Candidate index, wrapped to the playlist length.
        """
        if not self._tracks:
            return
        self._current_index = index % len(self._tracks)
        self.currentIndexChanged.emit(self._current_index)


class PlaylistPlayer(QtCore.QObject):
    """
    Plays a playlist. When a track ends or another track is selected, the player continues with the selected track.
    """

    def __init__(self, playlist: Playlist) -> None:
        """
        Select the first track of the playlist without playing it.

        Args:
            playlist: The tracks to play.
        """
        super().__init__()
        self.playlist = playlist
        self._media_player = QtMultimedia.QMediaPlayer(self)
        self._media_player.setAudioOutput(QtMultimedia.QAudioOutput(self._media_player))
        self.playlist.currentIndexChanged.connect(self._set_source)
        self._media_player.mediaStatusChanged.connect(self._handle_media_status)
        if self.playlist.media_count():
            self.playlist.next()

    def play(self) -> None:
        """
        Start playing the current track.
        """
        self._media_player.play()

    def stop(self) -> None:
        """
        Stop playing.
        """
        self._media_player.stop()

    def set_volume(self, volume: int) -> None:
        """
        Set the volume, also while a track is playing.

        Args:
            volume: Volume from 0 to 100.
        """
        self._media_player.audioOutput().setVolume(volume / 100)

    def _set_source(self, index: int) -> None:
        """
        Load the selected track and resume playback if it was already active.

        Args:
            index: Index of the selected playlist track.
        """
        was_playing = self._media_player.playbackState() == QtMultimedia.QMediaPlayer.PlaybackState.PlayingState
        self._media_player.setSource(self.playlist.track(index))
        if was_playing:
            self._media_player.play()

    def _handle_media_status(self, status: QtMultimedia.QMediaPlayer.MediaStatus) -> None:
        """
        Advance to the next track when the current track ends.

        Args:
            status: Playback status reported by the media player.
        """
        if status == QtMultimedia.QMediaPlayer.MediaStatus.EndOfMedia:
            self.playlist.next()
            self._media_player.play()
