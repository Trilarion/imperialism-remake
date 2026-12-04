"""

Pydantic schemas for client metadata stored as JSON.

Copyright (c) 2026 The Imperialism Remake team
"""

import pydantic


class SoundtrackTrack(pydantic.BaseModel):
    """
    One soundtrack file and its display title.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    filename: str
    title: str


class SoundtrackConfiguration(pydantic.BaseModel):
    """
    Validated soundtrack playlist metadata.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    tracks: list[SoundtrackTrack]


class StartScreenAction(pydantic.BaseModel):
    """
    One interactive item on the start screen.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    overlay: str
    offset: tuple[int, int]
    label: str


class StartScreenMap(pydantic.RootModel[dict[str, StartScreenAction]]):
    """
    Validated map of start-screen action names to their display metadata.
    """
