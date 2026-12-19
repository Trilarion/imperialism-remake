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
Build the player manual and copy its HTML into the application data directory.
"""

import pathlib
import shutil

from sphinx.cmd.build import build_main


def build_manual() -> None:
    """
    Build the HTML manual and replace the bundled manual with the result.

    Raises:
        FileNotFoundError: Raised when the operation cannot complete.
        SystemExit: Raised when the operation cannot complete.
    """
    manual_directory = pathlib.Path(__file__).resolve().parent
    repository_directory = manual_directory.parent.parent
    build_directory = manual_directory / '_build' / 'html'
    data_directory = repository_directory / 'source' / 'imperialism_remake' / 'data' / 'manual'

    return_code = build_main(
        argv=[
            '-b',
            'html',
            '-W',
            '--keep-going',
            str(manual_directory),
            str(build_directory),
        ]
    )
    if return_code != 0:
        raise SystemExit(return_code)

    if not (build_directory / 'index.html').is_file():
        raise FileNotFoundError(f'Manual build did not produce {build_directory / "index.html"}')

    if data_directory.exists():
        shutil.rmtree(data_directory)
    shutil.copytree(build_directory, data_directory, ignore=shutil.ignore_patterns('.*'))
    print(f'Manual copied to {data_directory}')


if __name__ == '__main__':
    build_manual()
