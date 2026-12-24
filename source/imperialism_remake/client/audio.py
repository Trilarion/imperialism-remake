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
Plays soundtrack music.

soundtrack_player.play/stop
soundtrack_playlist.next/previous
"""

from PySide6 import QtCore, QtMultimedia

from imperialism_remake.base import constants
from imperialism_remake.client.config.configuration import SoundtrackConfiguration
from imperialism_remake.lib.common import json_files
from imperialism_remake.lib.gui import widgets


class SoundtrackPlaylist(QtCore.QObject):
    """
    Stores soundtrack URLs and advances through them in a loop.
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

    mediaCount = media_count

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


soundtrack_player: QtMultimedia.QMediaPlayer | None = None
soundtrack_playlist: SoundtrackPlaylist | None = None


def load_soundtrack_playlist() -> None:
    """
    Load soundtrack entries from the configured JSON file.

    Each entry's file path is resolved against the configured soundtrack folder.

    Raises:
        pydantic.ValidationError: If the configuration does not match its schema.
        OSError: If the configuration file cannot be read.
    """
    global soundtrack_playlist

    soundtrack_playlist = SoundtrackPlaylist()
    data = SoundtrackConfiguration.model_validate(
        json_files.read_as_json(constants.SOUNDTRACK_JSON_FILE)
    )

    for entry in data.tracks:
        file = constants.extend(constants.SOUNDTRACK_FOLDER, entry.filename)
        soundtrack_playlist.add_track(widgets.local_url(file))


def setup_soundtrack_player() -> None:
    """
    Initialize the singleton soundtrack player and connect its signals.

    Raises:
        RuntimeError: If the player was already set up or the playlist is missing.
    """
    global soundtrack_player

    if soundtrack_player:
        raise RuntimeError('Should setup the player only once')
    if soundtrack_playlist is None:
        raise RuntimeError('Need to load the playlist before')

    soundtrack_player = QtMultimedia.QMediaPlayer()
    soundtrack_player.setAudioOutput(QtMultimedia.QAudioOutput(soundtrack_player))
    soundtrack_playlist.currentIndexChanged.connect(_set_player_source)
    soundtrack_player.mediaStatusChanged.connect(_handle_media_status)
    if soundtrack_playlist.media_count():
        soundtrack_playlist.next()


def set_soundtrack_volume(volume: int) -> None:
    """
    Set the volume of the soundtrack, also while it is playing.

    Args:
        volume: Volume from 0 to 100.

    Raises:
        RuntimeError: If the player has not been initialized.
    """
    if soundtrack_player is None:
        raise RuntimeError('Soundtrack player is not initialized.')
    soundtrack_player.audioOutput().setVolume(volume / 100)


def _set_player_source(index: int) -> None:
    """
    Load the selected track and resume playback if it was already active.

    Args:
        index: Index of the selected playlist track.

    Raises:
        RuntimeError: If the player or playlist has not been initialized.
    """
    if soundtrack_player is None or soundtrack_playlist is None:
        raise RuntimeError('Soundtrack player is not initialized.')
    was_playing = soundtrack_player.playbackState() == QtMultimedia.QMediaPlayer.PlaybackState.PlayingState
    soundtrack_player.setSource(soundtrack_playlist.track(index))
    if was_playing:
        soundtrack_player.play()


def _handle_media_status(status: QtMultimedia.QMediaPlayer.MediaStatus) -> None:
    """
    Advance to the next soundtrack when the current track ends.

    Args:
        status: Playback status reported by the media player.

    Raises:
        RuntimeError: If the player or playlist has not been initialized.
    """
    if soundtrack_player is None or soundtrack_playlist is None:
        raise RuntimeError('Soundtrack player is not initialized.')
    if status == QtMultimedia.QMediaPlayer.MediaStatus.EndOfMedia:
        soundtrack_playlist.next()
        soundtrack_player.play()
