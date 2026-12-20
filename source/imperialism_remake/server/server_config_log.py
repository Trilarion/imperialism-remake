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
Configure logging for the server process.
"""

import logging
import os

from imperialism_remake.base import constants

LOG_FILE_SIZE = 100 * 1024 ** 2  # 100 MB
LOG_BACKUP_COUNT = 5


def log_config(debug: bool) -> dict:
    """
    The logging configuration of the server process, for logging.config.dictConfig.

    Without debug mode, information messages and above go to the log file and only errors to the console. In debug
    mode, debug messages and above go to both. Errors always also go to the error log file.

    Args:
        debug: Whether debug mode is on.

    Returns:
        The configuration dictionary.
    """
    level = logging.DEBUG if debug else logging.INFO
    return {
        'disable_existing_loggers': False,
        'version': 1,
        'formatters': {
            'detailed': {
                'class': 'logging.Formatter',
                'format': '%(asctime)s [%(levelname)-8s] [%(name)-10s] %(message)s'
            }
        },
        'handlers': {
            'console': {
                'class': 'logging.StreamHandler',
                'level': logging.DEBUG if debug else logging.ERROR,
                'formatter': 'detailed',
            },
            'file': {
                'class': 'logging.handlers.RotatingFileHandler',
                'level': level,
                'formatter': 'detailed',
                'filename': os.path.join(constants.get_user_directory(), 'remake_server.log'),
                'mode': 'a',
                'maxBytes': LOG_FILE_SIZE,
                'backupCount': LOG_BACKUP_COUNT,
            },
            'file_error': {
                'class': 'logging.handlers.RotatingFileHandler',
                'level': logging.ERROR,
                'formatter': 'detailed',
                'filename': os.path.join(constants.get_user_directory(), 'remake_server_error.log'),
                'mode': 'a',
                'maxBytes': LOG_FILE_SIZE,
                'backupCount': LOG_BACKUP_COUNT,
            }
        },
        'root': {
            'level': level,
            'handlers': ['console', 'file', 'file_error']
        }
    }
