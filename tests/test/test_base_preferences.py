"""

Tests application preference serialization and validation.

Copyright (c) 2026 The Imperialism Remake team
"""

import json

import pytest
from PySide6 import QtCore
import pydantic

from imperialism_remake.base import constants, tools
from imperialism_remake.lib import utils


def test_load_and_save_application_preferences(tmp_path) -> None:
    """
    Load JSON preferences into runtime values and serialize them back to JSON.

    Args:
        tmp_path: Value used for tmp path.
    """
    file_name = tmp_path / 'preferences.json'
    utils.write_as_json(
        str(file_name),
        {
            'LOCALSERVER_NAME': 'Test server',
            'MAINWINDOW_BOUNDS': [10, 20, 800, 600],
            'SOUNDTRACK_VOLUME': 35,
        },
    )
    previous_options = tools.options.copy()

    try:
        tools.load_options(str(file_name))

        assert tools.get_option(constants.Option.LOCALSERVER_NAME) == 'Test server'
        assert tools.get_option(constants.Option.MAINWINDOW_BOUNDS) == QtCore.QRect(10, 20, 800, 600)
        assert tools.get_option(constants.Option.SOUNDTRACK_VOLUME) == 35

        tools.save_options(str(file_name))
        saved = json.loads(file_name.read_text(encoding='utf-8'))
        assert saved['LOCALSERVER_NAME'] == 'Test server'
        assert saved['MAINWINDOW_BOUNDS'] == [10, 20, 800, 600]
    finally:
        tools.options = previous_options


def test_invalid_preference_is_reported(tmp_path) -> None:
    """
    Reject preference values outside their declared schema.

    Args:
        tmp_path: Value used for tmp path.
    """
    file_name = tmp_path / 'preferences.json'
    utils.write_as_json(str(file_name), {'SOUNDTRACK_VOLUME': 101})

    with pytest.raises(pydantic.ValidationError):
        tools.load_options(str(file_name))
