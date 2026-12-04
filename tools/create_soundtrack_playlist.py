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

Generates the playlist of the soundtrack (file names and titles displayed
in the game).

Phonon cannot read metadata under Windows sometimes, see:
http://stackoverflow.com/questions/23288557/phonon-cant-get-meta-data-of-audio-files-in-python

Copyright (c) 2026 The Imperialism Remake team
"""

import os
import sys

if __name__ == '__main__':

    # add source directory to path if needed
    source_directory = os.path.realpath(
        os.path.join(os.path.abspath(os.path.dirname(__file__)), os.path.pardir, 'source'))
    if source_directory not in sys.path:
        sys.path.insert(0, source_directory)

    from imperialism_remake.client.config.configuration import (
        SoundtrackConfiguration,
        SoundtrackTrack,
    )
    from imperialism_remake.lib import utils
    from imperialism_remake.base import constants

    playlist = SoundtrackConfiguration(
        tracks=[
            SoundtrackTrack(filename='01 Imperialism Theme.ogg', title='Imperialism Theme'),
            SoundtrackTrack(filename='02 Silent Ashes.ogg', title='Silent Ashes'),
        ]
    )

    # write
    print('write to {}'.format(constants.SOUNDTRACK_JSON_FILE))
    utils.write_as_json(
        constants.SOUNDTRACK_JSON_FILE,
        playlist.model_dump(mode='json'),
    )
