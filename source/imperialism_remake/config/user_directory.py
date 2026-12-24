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
Location of the user directory with the settings and logs, and its migration from earlier versions.
"""

import logging
import os
import shutil

from PySide6 import QtCore

from imperialism_remake.config import version

logger: logging.Logger = logging.getLogger(__name__)


def get_user_directory() -> str:
    """
    Determines the location of the user folder.

    This is Qt's application configuration location (`QStandardPaths.AppConfigLocation`) for
    the application name in `version.APPLICATION_NAME`. No organization name is set, so the
    folder is not nested in an organization folder (for example
    `%LOCALAPPDATA%/Imperialism Remake` on Windows and `~/.config/Imperialism Remake` on Linux).

    Returns:
        Absolute path of the user folder (it is not created).

    Raises:
        RuntimeError: Raised when Qt cannot provide a location.
    """

    # the location depends on the application name, which is also required in processes
    # without a QApplication (for example the server process)
    QtCore.QCoreApplication.setApplicationName(version.APPLICATION_NAME)
    location = QtCore.QStandardPaths.writableLocation(QtCore.QStandardPaths.StandardLocation.AppConfigLocation)
    if not location:
        raise RuntimeError('Qt provides no application configuration location.')
    return os.path.abspath(location)


def get_legacy_user_directories() -> list[str]:
    """
    Determines the locations earlier versions used as user folder, most likely first.

    Returns:
        Absolute paths of the former user folders (they might not exist).
    """

    home = os.path.expanduser('~')
    legacy_folders = []
    if os.name == 'posix':
        config_basedir = os.getenv('XDG_CONFIG_HOME', os.path.join(home, '.config'))
        legacy_folders.append(os.path.join(config_basedir, 'imperialism_remake'))
    else:
        legacy_folders.append(os.path.join(os.getenv('USERPROFILE', home), 'Imperialism Remake User Data'))
        legacy_folders.append(os.path.join(home, 'Imperialism Remake User Data'))
    return [os.path.abspath(folder) for folder in dict.fromkeys(legacy_folders)]


def migrate_legacy_user_directory(user_folder: str) -> str | None:
    """
    Copies a former user folder to the user folder, if the latter does not exist yet.

    The former folder is left untouched. A failed copy is removed again, so that it is retried at
    the next start.

    Args:
        user_folder: Absolute path of the (new) user folder.

    Returns:
        Path of the former folder that was copied, or None if nothing was copied.
    """

    if os.path.exists(user_folder):
        return None
    for legacy_folder in get_legacy_user_directories():
        if legacy_folder != os.path.abspath(user_folder) and os.path.isdir(legacy_folder):
            try:
                shutil.copytree(legacy_folder, user_folder)
            except OSError:
                shutil.rmtree(user_folder, ignore_errors=True)
                logger.exception('could not copy former user folder %s to %s', legacy_folder, user_folder)
                return None
            return legacy_folder
    return None
