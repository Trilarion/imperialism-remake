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
Shared pytest configuration for the test suite.
"""

import collections.abc
import os
import pathlib

import pytest
from PySide6 import QtCore

# no windows on the screen during tests, read by Qt when the application is created; a value that is already set is kept
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')


@pytest.fixture(autouse=True)
def isolated_user_directory(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> collections.abc.Iterator[pathlib.Path]:
    """
    Redirect the user home and configuration locations to a temporary directory.

    The application resolves its user data folder from `USERPROFILE` (Windows), `XDG_CONFIG_HOME`
    (Linux) or the home directory, so overriding these keeps every test away from the user's real
    configuration, logs and saved data.

    Args:
        tmp_path: Per-test temporary directory provided by pytest.
        monkeypatch: Pytest fixture used to override environment variables for one test.

    Returns:
        The temporary directory that replaces the user's home directory.
    """
    home = tmp_path / 'home'
    home.mkdir()
    monkeypatch.setenv('HOME', str(home))
    monkeypatch.setenv('USERPROFILE', str(home))
    monkeypatch.setenv('XDG_CONFIG_HOME', str(home / '.config'))
    # Qt ignores these variables for some locations (for example `%LOCALAPPDATA%` on Windows), test mode
    # redirects its standard paths to a `.qttest` folder in the home directory
    QtCore.QStandardPaths.setTestModeEnabled(True)
    yield home
    QtCore.QStandardPaths.setTestModeEnabled(False)
