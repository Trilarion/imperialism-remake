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
Global switches (and default values).
"""

#: global switch for DEBUG MODE, set from the command-line option --debug in start.py
# DEBUG ON (True): logs also debug messages, prints all log messages also on the console, reports unused resources at
# the end
# DEBUG OFF (False): logs information messages and above, prints only errors on the console
# The server process is started with spawn and imports its own copy of this module, so it gets the value as an
# argument of ServerProcess instead.
DEBUG_MODE = False

#: global switch for checking existence if files in constants (not needed if we are creating these files)
FILE_EXISTENCE_CHECK = False
