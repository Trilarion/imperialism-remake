# Imperialism remake
# Copyright (C) The remake team
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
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

    def test_write_read(self):
        value = {
            "One": [2, 3, 'Four', None],
            2: ("Cat", "Dog")
        }
        temp_file = 'temporary_file'
        if os.path.exists(temp_file):
            raise RuntimeError('temporary file already existing')
        utils.write_as_yaml(temp_file, value)
        copy = utils.read_as_yaml(temp_file)
        os.remove(temp_file)
        self.assertEqual(value, copy)


class TestJSON(unittest.TestCase):

    def test_write_read(self):
        value = {'title': 'Imperialism — résumé', 'tracks': ['one.ogg', 'two.ogg']}
        with tempfile.TemporaryDirectory() as directory:
            file_name = os.path.join(directory, 'metadata.json')
            utils.write_as_json(file_name, value)
            self.assertEqual(value, utils.read_as_json(file_name))


if __name__ == '__main__':
    unittest.main()
