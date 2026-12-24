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
Server network code. Only deals with the network connection, client connection management and message distribution.
"""
import logging
import logging.config
import multiprocessing
import os

from PySide6 import QtCore

from imperialism_remake.config import user_directory
from imperialism_remake.lib.common import logging_setup
from imperialism_remake.server.server_manager import ServerManager

logger: logging.Logger = logging.getLogger(__name__)


def log_config(debug: bool) -> dict:
    """
    The logging configuration of the server process. The log files are in the user folder.

    Args:
        debug: Whether debug mode is on.

    Returns:
        The configuration dictionary for logging.config.dictConfig.
    """
    user_folder = user_directory.get_user_directory()
    return logging_setup.log_config(debug, os.path.join(user_folder, 'remake_server.log'),
                                    os.path.join(user_folder, 'remake_server_error.log'))


class ServerProcess(multiprocessing.Process):
    """
    A Process that inside its run method executes a QCoreApplication which runs the server.
    """

    def __init__(self, debug: bool = False) -> None:
        """
        Initialize the instance.

        Args:
            debug: Whether the server logs in debug mode (from the command line, which the process does not share
                because it is started with spawn).
        """
        # daemon: terminated with the client process, so a crashing client does not leave an orphaned server
        # process holding the network port
        super().__init__(daemon=True)
        self.debug = debug

    def run(self) -> None:
        """
        Runs the server process by starting its own QCoreApplication.
        """
        logging.config.dictConfig(log_config(self.debug))

        app = QtCore.QCoreApplication([])

        # server manager, signal shutdown stops the app
        server_manager = ServerManager()
        server_manager.shutdown.connect(app.quit)
        # noinspection PyCallByClass
        QtCore.QTimer.singleShot(100, server_manager.start)

        logger.info("Server process is started (pid=%d)", os.getpid())

        # run event loop of app
        app.exec()
