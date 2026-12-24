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
Options of the player: their defaults, their current values and the options file.
"""

import typing
from enum import unique

import pydantic
from PySide6 import QtCore

from imperialism_remake.lib.common import auto_enum, json_files


@unique
class Option(auto_enum.AutoNumberedEnum):
    """
    Options as automatically numbered enum. The members of it are then the Options.
    """
    default: typing.Any

    LOCALSERVER_OPEN = ()
    # local server accepts outside connections
    LOCALSERVER_NAME = ()
    LOCALCLIENT_NAME = ()
    MAINWINDOW_BOUNDS = ()
    MAINWINDOW_MAXIMIZED = ()  # bool
    MAINWINDOW_FULLSCREEN = ()
    MAINWINDOW_FULLSCREEN_SUPPORTED = ()  # is full screen supported

    # soundtrack
    SOUNDTRACK_MUTE = ()  # bool
    SOUNDTRACK_VOLUME = ()  # int from 0 to 100


#: default values for the Options
Option.LOCALSERVER_OPEN.default = False
Option.LOCALSERVER_NAME.default = 'Alice'
Option.LOCALCLIENT_NAME.default = 'Bob'
Option.MAINWINDOW_MAXIMIZED.default = False
# no bounds
Option.MAINWINDOW_BOUNDS.default = None
# we start full screen (can be unset by the program for some linux desktop environments)
Option.MAINWINDOW_FULLSCREEN.default = True
# we assume it is until we detect it isn't
Option.MAINWINDOW_FULLSCREEN_SUPPORTED.default = True
Option.SOUNDTRACK_MUTE.default = False
Option.SOUNDTRACK_VOLUME.default = 50


class ApplicationPreferences(pydantic.BaseModel):
    """
    Validated JSON representation of application preferences.
    """

    model_config = pydantic.ConfigDict(extra='ignore', populate_by_name=True)

    localserver_open: bool = pydantic.Field(
        default=Option.LOCALSERVER_OPEN.default,
        alias='LOCALSERVER_OPEN',
    )
    localserver_name: str = pydantic.Field(
        default=Option.LOCALSERVER_NAME.default,
        alias='LOCALSERVER_NAME',
    )
    localclient_name: str = pydantic.Field(
        default=Option.LOCALCLIENT_NAME.default,
        alias='LOCALCLIENT_NAME',
    )
    mainwindow_bounds: tuple[int, int, int, int] | None = pydantic.Field(
        default=None,
        alias='MAINWINDOW_BOUNDS',
    )
    mainwindow_maximized: bool = pydantic.Field(
        default=False,
        alias='MAINWINDOW_MAXIMIZED',
    )
    mainwindow_fullscreen: bool = pydantic.Field(
        default=Option.MAINWINDOW_FULLSCREEN.default,
        alias='MAINWINDOW_FULLSCREEN',
    )
    mainwindow_fullscreen_supported: bool = pydantic.Field(
        default=Option.MAINWINDOW_FULLSCREEN_SUPPORTED.default,
        alias='MAINWINDOW_FULLSCREEN_SUPPORTED',
    )
    soundtrack_mute: bool = pydantic.Field(
        default=Option.SOUNDTRACK_MUTE.default,
        alias='SOUNDTRACK_MUTE',
    )
    soundtrack_volume: int = pydantic.Field(
        default=Option.SOUNDTRACK_VOLUME.default,
        alias='SOUNDTRACK_VOLUME',
        ge=0,
        le=100,
    )


#: the options with their values (we only need one dictionary throughout the application)
_options = {}


def load_options(file_name) -> None:
    """
    Load options from a JSON file and apply some conversions like changing the main window bounding rectangle
    from list to QtCore.QRect.

    Args:
        file_name: Path of the options file.
    """
    global _options
    preferences = ApplicationPreferences.model_validate(json_files.read_as_json(file_name))
    bounds = preferences.mainwindow_bounds
    _options = {
        Option.LOCALSERVER_OPEN: preferences.localserver_open,
        Option.LOCALSERVER_NAME: preferences.localserver_name,
        Option.LOCALCLIENT_NAME: preferences.localclient_name,
        Option.MAINWINDOW_BOUNDS: QtCore.QRect(*bounds) if bounds is not None else None,
        Option.MAINWINDOW_MAXIMIZED: preferences.mainwindow_maximized,
        Option.MAINWINDOW_FULLSCREEN: preferences.mainwindow_fullscreen,
        Option.MAINWINDOW_FULLSCREEN_SUPPORTED: preferences.mainwindow_fullscreen_supported,
        Option.SOUNDTRACK_MUTE: preferences.soundtrack_mute,
        Option.SOUNDTRACK_VOLUME: preferences.soundtrack_volume,
    }


def get_option(option):
    """
    Return the value of an option.

    Args:
        option: One of Option.

    Returns:
        The value of the option.
    """

    return _options[option]


def set_option(option, value) -> None:
    """
    Set the value of an option.

    Args:
        option: One of Option.
        value: New value of the option.
    """

    _options[option] = value


def save_options(file_name) -> None:
    """
    Saves the options into a file

    Args:
        file_name: Path of the options file.
    """

    serialized_options = {option.name: value for option, value in _options.items()}
    bounds = serialized_options.get(Option.MAINWINDOW_BOUNDS.name)
    if isinstance(bounds, QtCore.QRect):
        serialized_options[Option.MAINWINDOW_BOUNDS.name] = (
            bounds.x(),
            bounds.y(),
            bounds.width(),
            bounds.height(),
        )

    preferences = ApplicationPreferences.model_validate(serialized_options)
    json_files.write_as_json(file_name, preferences.model_dump(mode='json', by_alias=True))
