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
Tests the user directory location and the migration of the former user directory.
"""

import os
import pathlib

import pytest

from imperialism_remake.config import user_directory, version


def test_user_directory_is_named_after_application() -> None:
    """The user directory is the last path segment `version.APPLICATION_NAME` without an organization folder."""
    user_folder = pathlib.Path(user_directory.get_user_directory())

    assert user_folder.is_absolute()
    assert user_folder.name == version.APPLICATION_NAME


def test_legacy_directories_are_absolute() -> None:
    """The former user directories are absolute paths and not the new user directory."""
    legacy_folders = user_directory.get_legacy_user_directories()

    assert legacy_folders
    assert all(os.path.isabs(folder) for folder in legacy_folders)
    assert user_directory.get_user_directory() not in legacy_folders


@pytest.fixture
def legacy_folder(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> pathlib.Path:
    """
    Create a former user directory with content and make it the only known one.

    Args:
        tmp_path: Per-test temporary directory provided by pytest.
        monkeypatch: Pytest fixture used to replace the lookup of former directories.

    Returns:
        The former user directory.
    """
    folder = tmp_path / 'legacy'
    (folder / 'saves').mkdir(parents=True)
    (folder / 'options.json').write_text('{"a": 1}', encoding='utf-8')
    (folder / 'saves' / 'game.json').write_text('{}', encoding='utf-8')
    monkeypatch.setattr(user_directory, 'get_legacy_user_directories', lambda: [str(folder)])
    return folder


def test_migration_copies_legacy_directory(tmp_path: pathlib.Path, legacy_folder: pathlib.Path) -> None:
    """The former directory is copied completely and left untouched."""
    user_folder = tmp_path / 'new' / 'user'

    migrated_from = user_directory.migrate_legacy_user_directory(str(user_folder))

    assert migrated_from == str(legacy_folder)
    assert (user_folder / 'options.json').read_text(encoding='utf-8') == '{"a": 1}'
    assert (user_folder / 'saves' / 'game.json').is_file()
    assert (legacy_folder / 'options.json').is_file()


def test_migration_keeps_existing_user_directory(tmp_path: pathlib.Path, legacy_folder: pathlib.Path) -> None:
    """An existing user directory is never overwritten or merged."""
    user_folder = tmp_path / 'user'
    user_folder.mkdir()
    (user_folder / 'options.json').write_text('{"b": 2}', encoding='utf-8')

    assert user_directory.migrate_legacy_user_directory(str(user_folder)) is None
    assert (user_folder / 'options.json').read_text(encoding='utf-8') == '{"b": 2}'
    assert not (user_folder / 'saves').exists()


def test_migration_without_legacy_directory(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Nothing happens, and nothing is created, if no former directory exists."""
    monkeypatch.setattr(user_directory, 'get_legacy_user_directories', lambda: [str(tmp_path / 'missing')])
    user_folder = tmp_path / 'user'

    assert user_directory.migrate_legacy_user_directory(str(user_folder)) is None
    assert not user_folder.exists()
