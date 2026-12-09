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
Tests lib/utils
"""

import os
import tempfile
import unittest

from imperialism_remake.lib import utils


class TestYAML(unittest.TestCase):

    """
    Represent test yaml.
    """
    def test_write_read(self) -> None:
        """
        Test write read.

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        value = {
            "One": [2, 3, 'Four', None],
            2: ["Cat", "Dog"]  # YAML has no tuple type, sequences are always read back as lists
        }
        temp_file = 'temporary_file'
        if os.path.exists(temp_file):
            raise RuntimeError('temporary file already existing')
        utils.write_as_yaml(temp_file, value)
        copy = utils.read_as_yaml(temp_file)
        os.remove(temp_file)
        self.assertEqual(value, copy)


class TestJSON(unittest.TestCase):

    """
    Represent test json.
    """
    def test_write_read(self) -> None:
        """
        Test write read.
        """
        value = {'title': 'Imperialism — résumé', 'tracks': ['one.ogg', 'two.ogg']}
        with tempfile.TemporaryDirectory() as directory:
            file_name = os.path.join(directory, 'metadata.json')
            utils.write_as_json(file_name, value)
            self.assertEqual(value, utils.read_as_json(file_name))


if __name__ == '__main__':
    unittest.main()
