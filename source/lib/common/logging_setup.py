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
Logging configuration of a process that logs to the console and to files.
"""

import logging

LOG_FILE_SIZE = 100 * 1024 ** 2  # 100 MB
LOG_BACKUP_COUNT = 5


def _file_handler(file_name: str, level: int) -> dict:
    """
    The configuration of a handler that writes to a log file, which is replaced when it gets too large.

    Args:
        file_name: Path of the log file.
        level: Lowest level that is logged.

    Returns:
        The handler configuration.
    """
    return {
        'class': 'logging.handlers.RotatingFileHandler',
        'level': level,
        'formatter': 'detailed',
        'filename': file_name,
        'mode': 'a',
        'maxBytes': LOG_FILE_SIZE,
        'backupCount': LOG_BACKUP_COUNT,
    }


def log_config(debug: bool, log_file: str, error_log_file: str | None = None) -> dict:
    """
    The logging configuration of a process, for logging.config.dictConfig.

    Without debug mode, information messages and above go to the log file and only errors to the console. In debug
    mode, debug messages and above go to both. Errors always also go to the error log file, if there is one.

    Args:
        debug: Whether debug mode is on.
        log_file: Path of the log file.
        error_log_file: Path of a log file for errors only.

    Returns:
        The configuration dictionary.
    """
    level = logging.DEBUG if debug else logging.INFO
    handlers = {
        'console': {
            'class': 'logging.StreamHandler',
            'level': logging.DEBUG if debug else logging.ERROR,
            'formatter': 'detailed',
        },
        'file': _file_handler(log_file, level),
    }
    if error_log_file is not None:
        handlers['file_error'] = _file_handler(error_log_file, logging.ERROR)
    return {
        'disable_existing_loggers': False,
        'version': 1,
        'formatters': {
            'detailed': {
                'class': 'logging.Formatter',
                'format': '%(asctime)s [%(levelname)-8s] [%(name)-10s] %(message)s'
            }
        },
        'handlers': handlers,
        'root': {
            'level': level,
            'handlers': list(handlers),
        }
    }
