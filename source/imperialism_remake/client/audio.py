# Imperialism remake
# Copyright (C) The remake team
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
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
from imperialism_remake.lib import utils, qt


class SoundtrackPlaylist(QtCore.QObject):
    """Stores soundtrack URLs and advances through them in a loop."""

    currentIndexChanged = QtCore.Signal(int)

    def __init__(self):
        super().__init__()
        self._tracks: list[QtCore.QUrl] = []
        self._current_index = -1

    def add_track(self, url: QtCore.QUrl) -> None:
        """Add a track URL to the playlist."""
        self._tracks.append(url)

    def mediaCount(self) -> int:
        """Return the number of tracks."""
        return len(self._tracks)

    def track(self, index: int) -> QtCore.QUrl:
        """Return the URL at a playlist position."""
        return self._tracks[index]

    def next(self) -> None:
        """Select the next track, wrapping to the first track."""
        self._select(self._current_index + 1)

    def previous(self) -> None:
        """Select the previous track, wrapping to the last track."""
        self._select(self._current_index - 1)

    def _select(self, index: int) -> None:
        if not self._tracks:
            return
        self._current_index = index % len(self._tracks)
        self.currentIndexChanged.emit(self._current_index)


soundtrack_player: QtMultimedia.QMediaPlayer | None = None
soundtrack_playlist: SoundtrackPlaylist | None = None


def load_soundtrack_playlist():
    """
    Loads the playlist of soundtracks and resolves each file to a full path.

    Each soundtrack entry contains a file path and a title.
    """
    global soundtrack_playlist

    soundtrack_playlist = SoundtrackPlaylist()
    data = SoundtrackConfiguration.model_validate(
        utils.read_as_json(constants.SOUNDTRACK_JSON_FILE)
    )

    for entry in data.tracks:
        file = constants.extend(constants.SOUNDTRACK_FOLDER, entry.filename)
        soundtrack_playlist.add_track(qt.local_url(file))


def setup_soundtrack_player():
    """Initialize the singleton soundtrack player."""
    global soundtrack_player

    if soundtrack_player:
        raise RuntimeError('Should setup the player only once')
    if soundtrack_playlist is None:
        raise RuntimeError('Need to load the playlist before')

    soundtrack_player = QtMultimedia.QMediaPlayer()
    soundtrack_player.setAudioOutput(QtMultimedia.QAudioOutput(soundtrack_player))
    soundtrack_playlist.currentIndexChanged.connect(_set_player_source)
    soundtrack_player.mediaStatusChanged.connect(_handle_media_status)
    if soundtrack_playlist.mediaCount():
        soundtrack_playlist.next()


def _set_player_source(index: int) -> None:
    """Load a selected track and keep playback running when switching tracks."""
    if soundtrack_player is None or soundtrack_playlist is None:
        raise RuntimeError('Soundtrack player is not initialized.')
    was_playing = soundtrack_player.playbackState() == QtMultimedia.QMediaPlayer.PlaybackState.PlayingState
    soundtrack_player.setSource(soundtrack_playlist.track(index))
    if was_playing:
        soundtrack_player.play()


def _handle_media_status(status: QtMultimedia.QMediaPlayer.MediaStatus) -> None:
    """Advance the soundtrack after the current track finishes."""
    if soundtrack_player is None or soundtrack_playlist is None:
        raise RuntimeError('Soundtrack player is not initialized.')
    if status == QtMultimedia.QMediaPlayer.MediaStatus.EndOfMedia:
        soundtrack_playlist.next()
        soundtrack_player.play()
