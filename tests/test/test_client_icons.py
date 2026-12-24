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
Tests the user interface icons loaded by client/shell/icons.
"""

import pathlib
import re

import pytest

from remake.client.shell import icons
from remake.config import paths
from remake.protocol import identifiers

#: contains the packages remake and lib, both refer to icons
SOURCE_FOLDER = pathlib.Path(identifiers.__file__).resolve().parents[2]
UI_FOLDER = pathlib.Path(paths.GRAPHICS_UI_FOLDER)
ICON_REFERENCE = re.compile(r"(?:load_ui_icon|icon_provider)\('([^']+)'\)")


def _referenced_icon_names() -> list[str]:
    """
    Collect the icon file names that the source code loads by name.

    Returns:
        Sorted, unique file names passed to load_ui_icon or to an icon provider.
    """
    names = set()
    for path in SOURCE_FOLDER.rglob('*.py'):
        names.update(ICON_REFERENCE.findall(path.read_text(encoding='utf-8')))
    return sorted(names)


def test_icons_are_referenced() -> None:
    """
    The source code loads icons by name, so the search for references must find them.
    """
    assert len(_referenced_icon_names()) > 40


@pytest.mark.parametrize('name', _referenced_icon_names())
def test_referenced_icon_exists(name: str) -> None:
    """
    Every icon the source code loads exists in the user interface graphics folder.
    """
    assert (UI_FOLDER / name).is_file()


@pytest.mark.parametrize('name', sorted(path.name for path in UI_FOLDER.glob('icon.*.svg')))
def test_svg_icon_renders(qapp, name: str) -> None:
    """
    Every SVG icon loads and renders, which needs the Qt SVG icon engine.
    """
    icon = icons.load_ui_icon(name)
    assert not icon.isNull()
    pixmap = icon.pixmap(32, 32)
    assert not pixmap.isNull()
    image = pixmap.toImage()
    assert any(image.pixelColor(x, y).alpha() > 0 for x in range(image.width()) for y in range(image.height()))
