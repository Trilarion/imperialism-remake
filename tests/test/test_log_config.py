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
Tests that debug mode decides the log level and what is printed on the console, and the log files of the server.
"""

import logging
import os
import sys

import pytest

from imperialism_remake import start
from imperialism_remake.config import user_directory
from imperialism_remake.lib.common import logging_setup
from imperialism_remake.server import server_process
from imperialism_remake.server.server_process import ServerProcess


@pytest.mark.parametrize('file_names', [
    {'file': 'process.log'},
    {'file': 'process.log', 'file_error': 'process_error.log'},
])
@pytest.mark.parametrize('debug, level, console_level', [
    (False, logging.INFO, logging.ERROR),
    (True, logging.DEBUG, logging.DEBUG),
])
def test_log_config(file_names, debug, level, console_level) -> None:
    """
    Without debug mode information messages are logged and only errors printed on the console, in debug mode debug
    messages are logged and everything is printed. The error log file is optional.
    """
    config = logging_setup.log_config(debug, *file_names.values())

    assert config['root']['level'] == level
    assert config['root']['handlers'] == ['console', *file_names]
    assert config['handlers']['console']['level'] == console_level
    assert config['handlers']['file']['level'] == level
    for handler, file_name in file_names.items():
        assert config['handlers'][handler]['filename'] == file_name


def test_server_log_files_are_in_user_folder() -> None:
    """
    The server process has its own log file and error log file in the user folder.
    """
    handlers = server_process.log_config(False)['handlers']

    folder = user_directory.get_user_directory()
    assert handlers['file']['filename'] == os.path.join(folder, 'remake_server.log')
    assert handlers['file_error']['filename'] == os.path.join(folder, 'remake_server_error.log')


def test_server_error_log_has_errors_only() -> None:
    """
    The error log of the server gets errors only, in debug mode too.
    """
    for debug in (False, True):
        assert server_process.log_config(debug)['handlers']['file_error']['level'] == logging.ERROR


@pytest.mark.parametrize('arguments, debug', [([], False), (['--debug'], True)])
def test_debug_mode_is_off_by_default(monkeypatch, arguments, debug) -> None:
    """
    Debug mode is off unless the command-line option --debug turns it on.
    """
    monkeypatch.setattr(sys, 'argv', ['imperialism_remake', *arguments])

    assert start.get_arguments().debug is debug


def test_server_process_gets_debug_mode() -> None:
    """
    The server process logs without debug mode by default and keeps the debug mode it is given, since it does not
    share anything with the process that starts it.
    """
    assert ServerProcess().debug is False
    assert ServerProcess(debug=True).debug is True
