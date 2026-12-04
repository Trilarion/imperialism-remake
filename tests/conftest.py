"""

Shared pytest configuration for the test suite.

Copyright (c) 2026 The Imperialism Remake team
"""

import pathlib

import pytest


@pytest.fixture(autouse=True)
def isolated_user_directory(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> pathlib.Path:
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
    return home
