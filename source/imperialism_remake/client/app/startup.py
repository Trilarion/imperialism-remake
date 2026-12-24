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
Starts the client: creates the Qt application with its window and connects to the local server.
"""

import logging
import os
import sys
from functools import partial

from PySide6 import QtCore, QtGui, QtWidgets

from imperialism_remake.client.app.application import Client
from imperialism_remake.client.shell import audio, display, icons, options
from imperialism_remake.client.shell.connection import ClientNetworkConnection
from imperialism_remake.config import paths, version
from imperialism_remake.protocol import messages
from imperialism_remake.protocol.network_client import NetworkClient

logger: logging.Logger = logging.getLogger(__name__)


def local_network_connect(connection: ClientNetworkConnection) -> None:
    """
    Connect to a server running locally.

    Args:
        connection: The connection to the server.
    """

    # connect network client of client
    logger.info('client tries to connect to server')
    try:
        # retries several times before giving up
        connection.start()
    except RuntimeError as error:
        logger.error('client could not connect to server: %s', error)
        # noinspection PyTypeChecker
        QtWidgets.QMessageBox.critical(None, 'Error',
                                       'Could not connect to the local server.\n\n{}'.format(error))
        QtWidgets.QApplication.quit()
        return

    # tell name
    connection.send_client_name()


def start_client() -> None:
    """
    Creates the Qt application and shows the main window.

    Raises:
        RuntimeError: Raised when the operation cannot complete.
    """

    logger.debug('start_client')

    # on Windows, set the app id so the taskbar groups and shows the app with its own icon
    if sys.platform == 'win32':
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(version.WINDOWS_APP_ID)

    # create app
    app = QtWidgets.QApplication([])
    app.setApplicationName(version.APPLICATION_NAME)

    # test for desktop availability
    screen = QtGui.QGuiApplication.primaryScreen()
    if screen is None:
        raise RuntimeError('No display screen is available.')
    rect = screen.geometry()
    if ((rect.width() < display.MINIMAL_SCREEN_SIZE[0])
            or (rect.height() < display.MINIMAL_SCREEN_SIZE[1])):
        # noinspection PyTypeChecker
        QtWidgets.QMessageBox.warning(None, 'Warning',
                                      'Actual screen size below minimal screen size {}.'
                                      .format(display.MINIMAL_SCREEN_SIZE))
        return

    # if no bounds are set, set reasonable bounds
    if options.get_option(options.Option.MAINWINDOW_BOUNDS) is None:
        options.set_option(options.Option.MAINWINDOW_BOUNDS,
                           screen.availableGeometry().adjusted(50, 50, -100, -100))
        options.set_option(options.Option.MAINWINDOW_MAXIMIZED, True)
        logger.info('No previous bounds of the main window stored, start maximized')

    # load global stylesheet to app
    # open is 'r' by default
    with open(paths.GLOBAL_STYLESHEET_FILE, encoding='utf-8') as file:
        style_sheet = file.read()
    app.setStyleSheet(style_sheet)

    # set icon
    app.setWindowIcon(icons.load_ui_icon('window.icon.ico'))

    # setup sound system
    audio.setup_soundtrack_player()
    soundtrack_player = audio.soundtrack_player
    if soundtrack_player is None:
        raise RuntimeError('Soundtrack player was not initialized.')
    soundtrack_player.set_volume(options.get_option(options.Option.SOUNDTRACK_VOLUME))

    # start audio player if wished
    if not options.get_option(options.Option.SOUNDTRACK_MUTE):
        soundtrack_player.play()

    # create client object and switch to start screen
    connection = ClientNetworkConnection(NetworkClient(messages.TO_CLIENT))
    client = Client(connection)
    client.switch_to_start_screen()

    # start Qt app execution and immediately try to connect to local server
    logger.info('client initialized (pid=%d), start Qt app execution', os.getpid())

    # noinspection PyCallByClass
    QtCore.QTimer.singleShot(0, partial(local_network_connect, connection))
    app.exec()
