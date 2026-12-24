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
The soundtrack of the game.
"""

import pydantic

from imperialism_remake.config import paths
from imperialism_remake.lib.common import json_files
from imperialism_remake.lib.gui import music_player, widgets

#: plays the soundtrack, there is only one throughout the application
soundtrack_player: music_player.PlaylistPlayer | None = None


class SoundtrackTrack(pydantic.BaseModel):
    """
    One soundtrack file and its display title.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    filename: str
    title: str


class SoundtrackConfiguration(pydantic.BaseModel):
    """
    Validated soundtrack playlist metadata.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    tracks: list[SoundtrackTrack]


def load_soundtrack_playlist() -> music_player.Playlist:
    """
    Load soundtrack entries from the configured JSON file.

    Each entry's file path is resolved against the configured soundtrack folder.

    Returns:
        The playlist with all tracks of the soundtrack.

    Raises:
        pydantic.ValidationError: If the configuration does not match its schema.
        OSError: If the configuration file cannot be read.
    """
    playlist = music_player.Playlist()
    data = SoundtrackConfiguration.model_validate(
        json_files.read_as_json(paths.SOUNDTRACK_JSON_FILE)
    )

    for entry in data.tracks:
        file = paths.extend(paths.SOUNDTRACK_FOLDER, entry.filename)
        playlist.add_track(widgets.local_url(file))
    return playlist


def setup_soundtrack_player() -> None:
    """
    Initialize the singleton soundtrack player with the soundtrack.

    Raises:
        RuntimeError: If the player was already set up.
    """
    global soundtrack_player

    if soundtrack_player:
        raise RuntimeError('Should setup the player only once')
    soundtrack_player = music_player.PlaylistPlayer(load_soundtrack_playlist())
