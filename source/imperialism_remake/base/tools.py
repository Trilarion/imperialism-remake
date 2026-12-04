# Imperialism remake
# Copyright (C) The remake team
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

Non-specific independent helper functions. Do not depend on any other part of the project except on package lib
and base.constants and is specifically used by the project.

Copyright (c) 2026 The Imperialism Remake team
"""

from PySide6 import QtGui, QtCore

from imperialism_remake.base import constants
from imperialism_remake.base.preferences import ApplicationPreferences
from imperialism_remake.lib import utils


def load_ui_icon(name) -> QtGui.QIcon:
    """
    Loads an ui icon from a base icon path.

    Args:
        name: Value used for name.

    Returns:
        Result produced by this operation.
    """
    file_name = constants.extend(constants.GRAPHICS_UI_FOLDER, name)
    return QtGui.QIcon(file_name)


def find_unused_resources() -> None:
    """
    Report on unused resources.
    """
    pass  # TODO not implemented yet


# singleton options dictionary (we only need one throughout the application)
options = {}


def load_options(file_name) -> None:
    """
    Load options from a JSON file and apply some conversions like changing the main window bounding rectangle
    from list to QtCore.QRect.

    Args:
        file_name: Value used for file name.
    """
    global options
    preferences = ApplicationPreferences.model_validate(utils.read_as_json(file_name))
    bounds = preferences.mainwindow_bounds
    options = {
        constants.Option.LOCALSERVER_OPEN: preferences.localserver_open,
        constants.Option.LOCALSERVER_NAME: preferences.localserver_name,
        constants.Option.LOCALCLIENT_NAME: preferences.localclient_name,
        constants.Option.MAINWINDOW_BOUNDS: QtCore.QRect(*bounds) if bounds is not None else None,
        constants.Option.MAINWINDOW_MAXIMIZED: preferences.mainwindow_maximized,
        constants.Option.MAINWINDOW_FULLSCREEN: preferences.mainwindow_fullscreen,
        constants.Option.MAINWINDOW_FULLSCREEN_SUPPORTED: preferences.mainwindow_fullscreen_supported,
        constants.Option.SOUNDTRACK_MUTE: preferences.soundtrack_mute,
        constants.Option.SOUNDTRACK_VOLUME: preferences.soundtrack_volume,
    }


def get_option(option):
    """
    For an option (OptionEnum in Constants), returns the entry in the options dictionary stored here.

    Args:
        option: Value used for option.

    Returns:
        Result produced by this operation.
    """

    return options[option]


def set_option(option, value) -> None:
    """
    For an option (OptionEnum in Constants), sets the entry of the options dictionary store here to a certain value.

    Args:
        option: Value used for option.
        value: Value used for value.
    """

    options[option] = value


def save_options(file_name) -> None:
    """
    Saves the options into a file

    Args:
        file_name: Value used for file name.
    """

    serialized_options = {option.name: value for option, value in options.items()}
    bounds = serialized_options.get(constants.Option.MAINWINDOW_BOUNDS.name)
    if isinstance(bounds, QtCore.QRect):
        serialized_options[constants.Option.MAINWINDOW_BOUNDS.name] = (
            bounds.x(),
            bounds.y(),
            bounds.width(),
            bounds.height(),
        )

    preferences = ApplicationPreferences.model_validate(serialized_options)
    utils.write_as_json(file_name, preferences.model_dump(mode='json', by_alias=True))

