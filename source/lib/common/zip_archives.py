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
Reading and writing files, also with JSON content, in zip archives.
"""

import json
import zipfile
import typing


class ZipArchiveReader:
    """
    Encapsulates a zip file and reads binary files from it, or even converts from JSON to a Python object.

    See also: https://docs.python.org/3.4/library/zipfile.html
    """

    def __init__(self, file) -> None:
        """
        Opens the zip file in read-only mode.

        Args:
            file: File name
        """
        self.zip = zipfile.ZipFile(file)  # mode is 'r' by default

    def read(self, name):
        """
        Reads the file name from the zip archive.

        Args:
            name: File name.

        Returns:
            byte array
        """
        return self.zip.read(name)

    def read_as_json(self, name: str) -> typing.Any:
        """
        Reads the file name from the zip archive and decodes the byte array as UTF-8 JSON.

        Args:
            name: File name.

        Returns:
            The decoded JSON value.
        """
        return json.loads(self.read(name).decode('utf-8'))

    def close(self) -> None:
        """
        Closes the zip file.
        """
        self.zip.close()

    def __del__(self) -> None:
        """
        Closes the zip upon deletion, if opening it succeeded.
        """
        if hasattr(self, 'zip'):
            self.zip.close()


class ZipArchiveWriter:
    """
    Encapsulates a zip file to write files into it or even whole Python objects

    See also: https://docs.python.org/3.4/library/zipfile.html
    """

    def __init__(self, file) -> None:
        """
        Open the zip file in write mode with standard zlib compression mode.

        Args:
            file: File name
        """
        self.zip = zipfile.ZipFile(file, mode='w', compression=zipfile.ZIP_DEFLATED)

    def write(self, name, data) -> None:
        """
        Writes a byte array to a file in the archive.

        Args:
            name: File name
            data: byte array
        """
        self.zip.writestr(name, data)

    def write_as_json(self, name: str, value: typing.Any) -> None:
        """
        Writes a value as compact UTF-8 JSON into a file in the archive.

        Args:
            name: File name
            value: JSON-serializable value.
        """
        self.write(name, json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))

    def close(self) -> None:
        """
        Closes the zip file, which completes it.
        """
        self.zip.close()

    def __del__(self) -> None:
        """
        Closes the zip upon deletion, if opening it succeeded.
        """
        if hasattr(self, 'zip'):
            self.zip.close()
