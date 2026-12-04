"""

Pydantic schema for application preferences.

Copyright (c) 2026 The Imperialism Remake team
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
