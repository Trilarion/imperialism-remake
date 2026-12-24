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
Tests validation of client metadata stored as JSON.
"""

import pytest
import pydantic

from imperialism_remake.client.config.configuration import StartScreenMap
from imperialism_remake.client.shell.audio import SoundtrackConfiguration
from imperialism_remake.config import paths
from imperialism_remake.lib.common import json_files


def test_builtin_client_metadata_is_valid() -> None:
    """
    Validate the soundtrack and start-screen JSON resources.
    """
    soundtrack = SoundtrackConfiguration.model_validate(
        json_files.read_as_json(paths.SOUNDTRACK_JSON_FILE)
    )
    start_screen = StartScreenMap.model_validate(
        json_files.read_as_json(paths.START_SCREEN_MAP_FILE)
    )

    assert soundtrack.tracks[0].filename == '01 Imperialism Theme.ogg'
    assert start_screen.root['options'].offset == (832, 505)


def test_start_screen_requires_two_integer_offsets() -> None:
    """
    Reject incomplete start-screen positioning data.
    """
    with pytest.raises(pydantic.ValidationError):
        StartScreenMap.model_validate({
            'options': {
                'overlay': 'start.overlay.fireplace.png',
                'offset': [832],
                'label': 'Preferences',
            },
        })
