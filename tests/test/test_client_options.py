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
Tests application preference serialization and validation.
"""

import json

import pytest
from PySide6 import QtCore
import pydantic

from imperialism_remake.client.shell import options
from imperialism_remake.lib.common import json_files


def test_load_and_save_application_preferences(tmp_path) -> None:
    """
    Load JSON preferences into runtime values and serialize them back to JSON.

    Args:
        tmp_path: Value used for tmp path.
    """
    file_name = tmp_path / 'preferences.json'
    json_files.write_as_json(
        str(file_name),
        {
            'LOCALSERVER_NAME': 'Test server',
            'MAINWINDOW_BOUNDS': [10, 20, 800, 600],
            'SOUNDTRACK_VOLUME': 35,
        },
    )
    previous_options = options._options.copy()

    try:
        options.load_options(str(file_name))

        assert options.get_option(options.Option.LOCALSERVER_NAME) == 'Test server'
        assert options.get_option(options.Option.MAINWINDOW_BOUNDS) == QtCore.QRect(10, 20, 800, 600)
        assert options.get_option(options.Option.SOUNDTRACK_VOLUME) == 35

        options.save_options(str(file_name))
        saved = json.loads(file_name.read_text(encoding='utf-8'))
        assert saved['LOCALSERVER_NAME'] == 'Test server'
        assert saved['MAINWINDOW_BOUNDS'] == [10, 20, 800, 600]
    finally:
        options._options = previous_options


def test_invalid_preference_is_reported(tmp_path) -> None:
    """
    Reject preference values outside their declared schema.

    Args:
        tmp_path: Value used for tmp path.
    """
    file_name = tmp_path / 'preferences.json'
    json_files.write_as_json(str(file_name), {'SOUNDTRACK_VOLUME': 101})

    with pytest.raises(pydantic.ValidationError):
        options.load_options(str(file_name))
