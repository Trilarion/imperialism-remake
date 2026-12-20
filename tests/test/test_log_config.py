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
Tests that debug mode decides the log level and what is printed on the console, for the client and the server.
"""

import logging
import os

import pytest

from imperialism_remake.base import constants, switches
from imperialism_remake.client.config import config_log
from imperialism_remake.server import server_config_log
from imperialism_remake.server.server_process import ServerProcess


@pytest.mark.parametrize('module, file_names', [
    (config_log, {'file': 'remake_client.log'}),
    (server_config_log, {'file': 'remake_server.log', 'file_error': 'remake_server_error.log'}),
])
@pytest.mark.parametrize('debug, level, console_level', [
    (False, logging.INFO, logging.ERROR),
    (True, logging.DEBUG, logging.DEBUG),
])
def test_log_config(module, file_names, debug, level, console_level) -> None:
    """
    Without debug mode information messages are logged and only errors printed on the console, in debug mode debug
    messages are logged and everything is printed. The log files are in the user folder.
    """
    config = module.log_config(debug)

    assert config['root']['level'] == level
    assert config['root']['handlers'] == ['console', *file_names]
    assert config['handlers']['console']['level'] == console_level
    assert config['handlers']['file']['level'] == level
    for handler, file_name in file_names.items():
        assert config['handlers'][handler]['filename'] == os.path.join(constants.get_user_directory(), file_name)


def test_server_error_log_has_errors_only() -> None:
    """
    The error log of the server gets errors only, in debug mode too.
    """
    for debug in (False, True):
        assert server_config_log.log_config(debug)['handlers']['file_error']['level'] == logging.ERROR


def test_debug_mode_is_off_by_default() -> None:
    """
    Debug mode is off unless the command-line option --debug turns it on.
    """
    assert switches.DEBUG_MODE is False


def test_server_process_gets_debug_mode() -> None:
    """
    The server process logs without debug mode by default and keeps the debug mode it is given, since it does not
    share the switch with the process that starts it.
    """
    assert ServerProcess().debug is False
    assert ServerProcess(debug=True).debug is True
