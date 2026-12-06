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
Pydantic schemas for client metadata stored as JSON.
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
