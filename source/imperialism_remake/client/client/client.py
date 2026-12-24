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
Starts the client and delivers most of the code responsible for the main client screen and the diverse dialogs.
"""

import logging
import os
import sys
from functools import partial

from PySide6 import QtCore, QtGui, QtWidgets

from imperialism_remake.client.config import configuration
from imperialism_remake.client.editor.editor_screen import EditorScreen
from imperialism_remake.client.game.game_main_screen import GameMainScreen
from imperialism_remake.client.lobby.game_lobby_widget import GameLobbyWidget
from imperialism_remake.client.preferences import PreferencesWidget
from imperialism_remake.client.server_monitor import ServerMonitorWidget
from imperialism_remake.client.shell import audio, display, icons, options
from imperialism_remake.client.shell.connection import ClientNetworkConnection
from imperialism_remake.client.shell.dialogs import GameDialog
from imperialism_remake.config import paths, version
from imperialism_remake.lib.common import json_files
from imperialism_remake.lib.gui import animations, layouts, widgets
from imperialism_remake.lib.gui.described_pixmap_item import DescribedPixmapItem
from imperialism_remake.protocol import identifiers, messages
from imperialism_remake.protocol.network_client import NetworkClient

logger: logging.Logger = logging.getLogger(__name__)


def create_start_screen_widget(actions):
    """
    Creates the start screen.

    Args:
        actions: Value used for actions.

    Returns:
        Result produced by this operation.

    Raises:
        RuntimeError: Raised when the operation cannot complete.
    """
    logger.debug('create_start_screen_widget actions:%s', actions)

    screen = QtWidgets.QWidget()
    screen.setAttribute(QtCore.Qt.WidgetAttribute.WA_StyledBackground, True)
    screen.setProperty('background', 'black')

    layout = layouts.RelativeLayout(screen)

    path = paths.extend(paths.GRAPHICS_UI_FOLDER, 'start.background.jpg')
    start_image = QtGui.QPixmap(path)
    start_image_item = QtWidgets.QGraphicsPixmapItem(start_image)
    start_image_item.setZValue(1)

    scene = QtWidgets.QGraphicsScene(screen)
    scene.addItem(start_image_item)

    view = QtWidgets.QGraphicsView(scene)
    view.resize(start_image.size())
    view.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    view.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    view.setSceneRect(0, 0, start_image.width(), start_image.height())
    view.layout_constraint = layouts.RelativeLayoutConstraint().center_horizontal() \
        .center_vertical()
    layout.addWidget(view)

    subtitle = QtWidgets.QLabel('')
    # the dark backdrop keeps the text readable where the subtitle overlaps the start image
    subtitle.setStyleSheet('background-color: rgba(0, 0, 0, 160); padding: 2px 10px;')
    subtitle.resize(0, 0)
    subtitle.hide()
    # below the start image, on screens only 768 px high the layout moves it up over the lower edge of the image
    subtitle.layout_constraint = layouts.RelativeLayoutConstraint(
        (0.5, -0.5, 0), (0.5, -0.5, start_image.height() / 2 + 20))
    layout.addWidget(subtitle)

    def show_subtitle(text: str) -> None:
        """
        Shows the description of the hovered map item below the start image.

        Args:
            text: Description to show, empty to clear the subtitle.
        """
        subtitle.setText('<font color=#ffffff size=6>{}</font>'.format(text) if text else '')
        # the relative layout does not resize widgets, so the label has to fit itself to the new text
        subtitle.adjustSize()
        # hidden while empty, otherwise the padding would show an empty backdrop
        subtitle.setVisible(bool(text))

    image_map_file = paths.START_SCREEN_MAP_FILE
    image_map = configuration.StartScreenMap.model_validate(
        json_files.read_as_json(image_map_file)
    ).root

    # security check, they have to be the same
    if actions.keys() != image_map.keys():
        raise RuntimeError('Start screen hot map info file ({}) corrupt.'
                           .format(image_map_file))

    frame_pen = QtGui.QPen(QtGui.QBrush(QtGui.QColor(255, 255, 255, 64)), 6)
    for k, v in image_map.items():
        # add action from our predefined action dictionary
        pixmap = QtGui.QPixmap(paths.extend(paths.GRAPHICS_UI_FOLDER, v.overlay))
        map_item = DescribedPixmapItem(scene, pixmap, description=v.label)
        map_item.description_change.connect(show_subtitle)
        map_item.item.setZValue(3)
        offset = v.offset
        map_item.item.setOffset(QtCore.QPointF(offset[0], offset[1]))
        map_item.item.signaller.clicked.connect(actions[k])

        frame_path = QtGui.QPainterPath()
        frame_path.addRect(map_item.item.boundingRect())
        frame_item = scene.addPath(frame_path, frame_pen)
        frame_item.setZValue(4)
        scene.addItem(map_item.item)

    version_label = QtWidgets.QLabel('<font color=#ffffff>{}</font>'
                                     .format(version.VERSION))
    version_label.resize(version_label.sizeHint())
    version_label.layout_constraint = layouts.RelativeLayoutConstraint().east(20).south(20)
    layout.addWidget(version_label)

    return screen


class MainWindow(QtWidgets.QWidget):
    """
    The application window. Closing it, with the exit of the start screen, its close button or Alt+F4, ends the client.
    """

    #: Emitted when the window closes, after event filters, such as the one of the editor, did not stop the close.
    closing = QtCore.Signal()

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:  # noqa: N802
        """
        The window closes.

        Args:
            event: The close event.
        """
        super().closeEvent(event)
        self.closing.emit()


class Client:
    """
    Main class of the client, holds the help browser, the main window (full screen or not), the
    content of the main window, the audio player
    """

    def __init__(self, connection: ClientNetworkConnection) -> None:
        """
        Create the main window, the help browser dialog, the audio player, ... Logging is configured before, in
        start.py.

        Args:
            connection: The connection to the server.
        """
        self.connection = connection

        # main window
        self.main_window = MainWindow()
        self.main_window.closing.connect(self.shut_down)
        # set geometry
        self.main_window.setGeometry(options.get_option(options.Option.MAINWINDOW_BOUNDS))
        # set title
        self.main_window.setWindowTitle('Imperialism Remake')
        # show in full screen, maximized or normal
        if options.get_option(options.Option.MAINWINDOW_FULLSCREEN):
            self.main_window.setWindowFlags(self.main_window.windowFlags() | QtCore.Qt.WindowType.FramelessWindowHint)
            self.main_window.showFullScreen()
        elif options.get_option(options.Option.MAINWINDOW_MAXIMIZED):
            self.main_window.showMaximized()
        else:
            self.main_window.show()

        # widget switcher
        self.widget_switcher = widgets.WidgetSwitcher(self.main_window)

        # add help browser keyboard shortcut
        action = QtGui.QAction(self.main_window)
        action.setShortcut(QtGui.QKeySequence('F1'))
        action.triggered.connect(self.show_help_browser)
        self.main_window.addAction(action)

        # add server monitor keyboard shortcut
        action = QtGui.QAction(self.main_window)
        action.setShortcut(QtGui.QKeySequence('F2'))
        action.triggered.connect(self.show_server_monitor)
        self.main_window.addAction(action)

        # for the notifications
        self.pending_notifications = []
        self.notification_position_constraint = layouts.RelativeLayoutConstraint().center_horizontal() \
            .south(20)
        self.notification = None
        # the last server monitor dialog and whether it is open, there is at most one open
        self.server_monitor_dialog: GameDialog | None = None
        self.server_monitor_open = False
        # saved game the player loads while playing, to confirm it once the server has loaded it
        self.loading_file_name: str | None = None

        # after the player starts, the main window is not active anymore
        # set it active again or it doesn't get keyboard focus
        self.main_window.activateWindow()

        self.connection.connect_to_system(self._system_messages)

        logger.debug('Client initialized')

    def schedule_notification(self, text) -> None:
        """
        Generic scheduling of a notification. Will be shown immediately if no other
        notification is shown, otherwise it will be shown as soon at the of the current list of
        notifications to be shown.

        Args:
            text: Value used for text.
        """
        logger.debug('schedule_notification text:%s', text)

        self.pending_notifications.append(text)
        if self.notification is None:
            self.show_next_notification()

    def show_next_notification(self) -> None:
        """
        Will be called whenever a notification is shown and was cleared. Tries to show the next
        one if there is one.
        """
        logger.debug('show_next_notification')

        if len(self.pending_notifications) > 0:
            message = self.pending_notifications.pop(0)
            self.notification = animations.Notification(
                self.main_window, message,
                position_constraint=self.notification_position_constraint)
            self.notification.finished.connect(self.show_next_notification)
            self.notification.show()
        else:
            self.notification = None

    def show_help_browser(self, path=None, section: str | None = None) -> None:
        """
        Displays the help browser somewhere on screen. Can set a special page if needed.

        Args:
            path: Value used for path.
            section: Optional id of the section of the page to show.
        """
        logger.debug('show_help_browser path:%s section:%s', path, section)

        # we sometimes wire signals that send parameters for url (mouse events for example) which
        # we do not like
        if isinstance(path, str):
            url = widgets.local_url(path, section)
            QtGui.QDesktopServices.openUrl(url)
        else:
            QtGui.QDesktopServices.openUrl(widgets.local_url(paths.DOCUMENTATION_INDEX_FILE))

    def show_server_monitor(self) -> None:
        """
        Displays the server monitor as a non-modal window, or brings it to the front if it is already open.

        Is invoked when pressing F2.
        """
        logger.debug('show_server_monitor')

        if self.server_monitor_open:
            self.server_monitor_dialog.raise_()
            self.server_monitor_dialog.activateWindow()
            return

        monitor_widget = ServerMonitorWidget(self.connection)

        def close_server_monitor(parent_widget) -> bool:
            # keep the reference to the dialog: if this closure held the last reference to the main window, deleting
            # the dialog without it would crash PySide (see docs/design/pyside6_bugs.md)
            self.server_monitor_open = False
            return monitor_widget.cleanup(parent_widget)

        dialog = GameDialog(self.main_window, monitor_widget, modal=False,
                            delete_on_close=True, title='Server Monitor',
                            help_callback=self.show_help_browser, close_callback=close_server_monitor)
        self.server_monitor_dialog = dialog
        self.server_monitor_open = True
        dialog.show()

    def switch_to_start_screen(self) -> None:
        """
        Switches the content of the main window to the start screen.
        """
        logger.debug('switch_to_start_screen')

        actions = {'exit': self.quit,
                   'help': self.show_help_browser,
                   'lobby': self.show_game_lobby_dialog,
                   'editor': self.switch_to_editor_screen,
                   'options': self.show_preferences_dialog}
        widget = create_start_screen_widget(actions)
        self.widget_switcher.switch(widget)

    def show_game_lobby_dialog(self) -> None:
        """
        Shows the game lobby dialog.
        """
        logger.debug('show_game_lobby_dialog')

        lobby_widget = GameLobbyWidget(self.connection)
        dialog = GameDialog(self.main_window, lobby_widget, delete_on_close=True,
                            title='Game Lobby', help_callback=self.show_help_browser,
                            close_callback=lobby_widget.cleanup)
        # the content changes, a fixed size keeps the dialog from jumping
        dialog.set_relative_size(0.75)
        lobby_widget.single_player_start.connect(self.single_player_start)
        dialog.show()

    def single_player_start(self, request) -> None:
        """
        Asks the server to start a scenario or saved game for the selected nation; the main game screen or, if the
        server refuses, a warning is shown when the server answers.

        Args:
            request: The scenario or saved game and the nation (messages.GameLoadRequest).
        """
        logger.debug('single_player_start request:%s', request)

        # the game screen appearing is confirmation enough
        self.loading_file_name = None
        self.connection.send_game_load_request(request)

    def load_saved_game(self, file_name: str) -> None:
        """
        Asks the server to load a saved game while playing; it is confirmed once the server has loaded it.

        Args:
            file_name: The file.
        """
        logger.debug('load_saved_game file_name:%s', file_name)

        if os.path.isfile(file_name):
            self.loading_file_name = file_name
            self.connection.send_game_to_load(file_name=file_name)

    def switch_to_editor_screen(self) -> None:
        """
        Switches the content of the main window to the editor screen.
        """
        logger.debug('switch_to_editor_screen')

        widget = EditorScreen(self)
        self.widget_switcher.switch(widget)

    def show_preferences_dialog(self) -> None:
        """
        Shows the preferences dialog.
        """
        logger.debug('show_preferences_dialog')

        preferences_widget = PreferencesWidget(self.connection)
        dialog = GameDialog(
            self.main_window, preferences_widget, delete_on_close=True, title='Preferences',
            help_callback=partial(self.show_help_browser,
                                  path=paths.DOCUMENTATION_PREFERENCES_FILE),
            close_callback=preferences_widget.close_request)
        dialog.show()

    def _system_messages(self, client: NetworkClient, channel: identifiers.C, action: identifiers.M, content) -> None:
        """
        Perform the system messages operation.

        Args:
            client: Value used for client.
            channel: Value used for channel.
            action: Value used for action.
            content: Value used for content.
        """
        if action == identifiers.M.GAME_LOAD_RESPONSE:
            logger.debug("_system_messages message action:%s, scenario:%s", action, content)
            server_scenario_base = content.scenario.to_scenario_base()
            selected_nation = content.nation

            self.game_widget = GameMainScreen(self, server_scenario_base, selected_nation)
            self.widget_switcher.switch(self.game_widget)
            if self.loading_file_name:
                self.schedule_notification('Loaded {}'.format(os.path.basename(self.loading_file_name)))
            self.loading_file_name = None

        elif action == identifiers.M.GAME_LOAD_REFUSED:
            self.loading_file_name = None
            if content.file_name is not None:
                self.show_warning('This saved game could not be loaded.')
            else:
                self.show_warning('This scenario could not be started.')

        elif action == identifiers.M.GAME_SAVE_RESPONSE:
            self.schedule_notification('Saved to {}'.format(os.path.basename(content.file_name)))
            self.game_widget.saving_finished(content.file_name, True)

        elif action == identifiers.M.GAME_SAVE_REFUSED:
            self.show_warning('The game could not be saved to {}.\nAn existing file with this name was not changed.'
                              .format(os.path.basename(content.file_name)))
            self.game_widget.saving_finished(content.file_name, False)

    def show_warning(self, text: str) -> None:
        """
        Show a warning. It does not block, so network messages are still handled while it is shown.

        Args:
            text: The text of the warning.
        """
        # on top of a modal dialog, for example the lobby, if one is open
        parent = QtWidgets.QApplication.activeModalWidget() or self.main_window
        box = QtWidgets.QMessageBox(QtWidgets.QMessageBox.Icon.Warning, 'Warning', text,
                                    QtWidgets.QMessageBox.StandardButton.Ok, parent)
        box.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose)
        box.open()

    def quit(self) -> None:
        """
        Closes the main window, which shuts the client down (see shut_down) and causes app.exec() to finish. The editor
        may stop the close if there are unsaved changes.
        """
        logger.debug('quit')
        self.main_window.close()

    def shut_down(self) -> None:
        """
        Cleans up when the main window closes: stores the window state, stops the music, closes the server monitor and
        stops the local server.

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        logger.debug('shut_down')

        # store state in options
        options.set_option(options.Option.MAINWINDOW_BOUNDS, self.main_window.normalGeometry())
        options.set_option(options.Option.MAINWINDOW_MAXIMIZED, self.main_window.isMaximized())

        # audio
        if audio.soundtrack_player is None:
            raise RuntimeError('Soundtrack player was not initialized.')
        audio.soundtrack_player.stop()

        # before the server stops, so that the monitor sends no more requests
        if self.server_monitor_open:
            self.server_monitor_dialog.close()

        # stop the local server
        self.connection.stop()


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
