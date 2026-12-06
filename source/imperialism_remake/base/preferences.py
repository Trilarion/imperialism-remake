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
Pydantic schema for application preferences.
"""

import pydantic

from imperialism_remake.base import constants


class ApplicationPreferences(pydantic.BaseModel):
    """
    Validated JSON representation of application preferences.
    """

    model_config = pydantic.ConfigDict(extra='ignore', populate_by_name=True)

    localserver_open: bool = pydantic.Field(
        default=constants.Option.LOCALSERVER_OPEN.default,
        alias='LOCALSERVER_OPEN',
    )
    localserver_name: str = pydantic.Field(
        default=constants.Option.LOCALSERVER_NAME.default,
        alias='LOCALSERVER_NAME',
    )
    localclient_name: str = pydantic.Field(
        default=constants.Option.LOCALCLIENT_NAME.default,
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
        default=constants.Option.MAINWINDOW_FULLSCREEN.default,
        alias='MAINWINDOW_FULLSCREEN',
    )
    mainwindow_fullscreen_supported: bool = pydantic.Field(
        default=constants.Option.MAINWINDOW_FULLSCREEN_SUPPORTED.default,
        alias='MAINWINDOW_FULLSCREEN_SUPPORTED',
    )
    soundtrack_mute: bool = pydantic.Field(
        default=constants.Option.SOUNDTRACK_MUTE.default,
        alias='SOUNDTRACK_MUTE',
    )
    soundtrack_volume: int = pydantic.Field(
        default=constants.Option.SOUNDTRACK_VOLUME.default,
        alias='SOUNDTRACK_VOLUME',
        ge=0,
        le=100,
    )
