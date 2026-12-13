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
General utility functions (not graphics related) only based on Python or common libraries (not Qt) and not specific
to the project.
"""
import json
import zipfile
from enum import Enum
import typing

from ruamel.yaml import YAML

yaml = YAML()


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


class AutoNumberedEnum(Enum):
    """
    Enum that is automatically numbered with increasing integers. Automatically ensures uniqueness of values.
    """

    def __new__(cls):
        """
        Create an instance.

        Returns:
            Result produced by this operation.
        """
        value = len(cls.__members__) + 1
        obj = object.__new__(cls)
        obj._value_ = value
        return obj


def read_as_yaml(file_name):
    """
    Read YAML serialized Python value from file.

    Args:
        file_name: File name

    Returns:
        Python value
    """
    with open(file_name) as file:  # open is 'r' by default
        return yaml.load(file)


def write_as_yaml(file_name, value) -> None:
    """
    Writes Python value as YAML serialization to a file.

    Args:
        file_name: File name.
        value: Python value
    """
    with open(file_name, 'w') as file:
        yaml.dump(value, file)
        # TODO are keys of dictionaries in YAML sorted automatically? If not we might want to do that here.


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


class List2D:
    """
    Implements an 2D array with getter and setter for two indices (x,y). Based on a list but with a mapping of the
    two-dimensional indices into a one-dimensional index.
    """

    def __init__(self, dimension) -> None:
        """
        Creates an empty array with a given 2D dimension (tuple - width/height).

        Args:
            dimension: Dimension
        """
        # create empty list
        size = dimension[0] * dimension[1]
        self._array = [0] * size
        # store dimension
        self.dimension = dimension

    def get(self, x, y):
        """
        Returns the element at position (x,y).

        Args:
            x: x position
            y: y position

        Returns:
            value
        """
        index = x + self.dimension[0] * y
        return self._array[index]

    def set(self, x, y, v) -> None:
        """
        Sets the element at position (x,y).

        Args:
            x: x position
            y: y position
            v: value
        """
        index = x + self.dimension[0] * y
        self._array[index] = v


def index_of_element(sequence, element):
    """
    Finds the index of a certain element in a list. Returns the index of the first occurrence or ValueError if the
    element is not contained in the list. Raises a ValueError if the element is not contained in the sequence.

    Note: This is a slow operation (O(n)).

    Args:
        sequence: iterable
        element: single element

    Returns:
        the index of the element

    Raises:
        ValueError: Raised when the operation cannot complete.
    """
    for index, e in enumerate(sequence):
        if e == element:
            return index
    raise ValueError('element not contained in sequence')
