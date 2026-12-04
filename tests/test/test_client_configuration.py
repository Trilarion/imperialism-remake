"""

Tests validation of client metadata stored as JSON.

Copyright (c) 2026 The Imperialism Remake team
"""

import pytest
import pydantic

from imperialism_remake.base import constants
from imperialism_remake.client.config.configuration import (
    SoundtrackConfiguration,
    StartScreenMap,
)
from imperialism_remake.lib import utils


def test_builtin_client_metadata_is_valid() -> None:
    """
    Validate the soundtrack and start-screen JSON resources.
    """
    soundtrack = SoundtrackConfiguration.model_validate(
        utils.read_as_json(constants.SOUNDTRACK_JSON_FILE)
    )
    start_screen = StartScreenMap.model_validate(
        utils.read_as_json(constants.START_SCREEN_MAP_FILE)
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
