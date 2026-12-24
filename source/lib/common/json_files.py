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
Reading and writing JSON files.
"""

import json
import typing


def read_as_json(file_name: str) -> typing.Any:
    """
    Read a JSON value from a UTF-8 encoded file.

    Args:
        file_name: File to read.

    Returns:
        The decoded JSON value.
    """
    with open(file_name, encoding='utf-8') as file:
        return json.load(file)


def write_as_json(file_name: str, value: typing.Any) -> None:
    """
    Write a value as indented, UTF-8 encoded JSON.

    Args:
        file_name: File to write.
        value: JSON-serializable value.
    """
    with open(file_name, 'w', encoding='utf-8') as file:
        json.dump(value, file, ensure_ascii=False, indent=2)
        file.write('\n')
