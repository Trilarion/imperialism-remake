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
Blends the top and bottom edges of the land tiles so that rows of tiles join without seams on the main map.
Every second row of the map is shifted by half a tile, so the bottom edge of a tile meets the top edge of the tile
below shifted by half a tile. All land tiles have the plains texture at their edges, which matches itself only without
that shift. A correction computed once from the plains texture makes both edges meet at the average of the two pixels
that touch, fading out over a few rows, and is added to every land tile, so any two of them join. The correction of
already blended tiles is zero, so running this again changes nothing. Run tools/create_placeholder_map_graphics.py
afterwards, which draws some resources on these tiles.
"""

import os
import sys

from PySide6 import QtGui

# number of rows at the top and at the bottom of a tile over which the correction fades out
BAND = 8

# land tiles in the terrain folder and the resource folder, all with the plains texture at their edges
TERRAINS = ['terrain.plains.png', 'terrain.desert.outer.png', 'terrain.hills.outer.png', 'terrain.mountains.outer.png',
            'terrain.swamp.outer.png', 'terrain.tundra.outer.png']
RESOURCES = ['resource.buffalo.outer.png', 'resource.cotton.outer.png', 'resource.forest.outer.png',
             'resource.grain.outer.png', 'resource.orchard.outer.png', 'resource.scrubforest.outer.png',
             'resource.sheep.outer.png', 'resource.horse.png']


def _channels(pixel: int) -> tuple[int, int, int]:
    """
    Split a pixel into its color channels.

    Args:
        pixel: The pixel as returned by QImage.pixel().

    Returns:
        Red, green and blue.
    """
    return (pixel >> 16) & 255, (pixel >> 8) & 255, pixel & 255


def compute_correction(plains: QtGui.QImage) -> dict[tuple[int, int], tuple[float, float, float]]:
    """
    Compute the correction of the rows near the top and bottom edges from the plains texture. The bottom edge at x and
    the top edge at x + half a tile both move to the average of the two, the correction fades out over BAND rows.

    Args:
        plains: The plains texture, as a square image.

    Returns:
        The correction of each corrected pixel, by (x, y), as differences of red, green and blue.
    """
    size = plains.width()
    half = size // 2
    correction = {}
    for x in range(size):
        bottom = _channels(plains.pixel(x, size - 1))
        top_below = _channels(plains.pixel((x + half) % size, 0))
        top = _channels(plains.pixel(x, 0))
        bottom_above = _channels(plains.pixel((x - half) % size, size - 1))
        meet_below = [(b + t) / 2 for b, t in zip(bottom, top_below)]
        meet_above = [(b + t) / 2 for b, t in zip(bottom_above, top)]
        for row in range(BAND):
            weight = 1 - row / BAND
            correction[(x, size - 1 - row)] = tuple(weight * (m - b) for m, b in zip(meet_below, bottom))
            correction[(x, row)] = tuple(weight * (m - t) for m, t in zip(meet_above, top))
    return correction


def apply_correction(image: QtGui.QImage,
                     correction: dict[tuple[int, int], tuple[float, float, float]]) -> QtGui.QImage:
    """
    Add the correction to a tile.

    Args:
        image: The tile.
        correction: The correction from compute_correction().

    Returns:
        The corrected tile, opaque.
    """
    result = image.convertToFormat(QtGui.QImage.Format.Format_RGB32)
    for (x, y), delta in correction.items():
        channels = [min(255, max(0, round(c + d))) for c, d in zip(_channels(result.pixel(x, y)), delta)]
        result.setPixel(x, y, QtGui.qRgb(*channels))
    return result


def run() -> None:
    """
    Blend the edges of all land tiles and write them back.

    Raises:
        RuntimeError: Raised when a tile cannot be read or written.
    """
    from imperialism_remake.base import constants

    files = [constants.extend(constants.GRAPHICS_TERRAINS_FOLDER, name) for name in TERRAINS]
    files += [constants.extend(constants.GRAPHICS_TERRAIN_RESOURCES_FOLDER, name) for name in RESOURCES]
    images = {}
    for file_name in files:
        image = QtGui.QImage(file_name)
        if image.isNull():
            raise RuntimeError('Cannot read {}'.format(file_name))
        images[file_name] = image

    # computed before anything is written, the plains texture is one of the corrected tiles
    correction = compute_correction(images[files[0]].convertToFormat(QtGui.QImage.Format.Format_RGB32))
    for file_name, image in images.items():
        if not apply_correction(image, correction).save(file_name, 'PNG'):
            raise RuntimeError('Cannot write {}'.format(file_name))
        print('write to {}'.format(file_name))


if __name__ == '__main__':

    # add source directory to path if needed
    source_directory = os.path.realpath(
        os.path.join(os.path.abspath(os.path.dirname(__file__)), os.path.pardir, 'source'))
    if source_directory not in sys.path:
        sys.path.insert(0, source_directory)

    app = QtGui.QGuiApplication([])
    run()
