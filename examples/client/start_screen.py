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
Extraction of the start screen only from the client.
"""

import os
import sys

from PySide6 import QtWidgets, QtCore

if __name__ == '__main__':

    # add source directory to path if needed
    source_directory = os.path.realpath(
        os.path.join(os.path.abspath(os.path.dirname(__file__)), os.path.pardir, os.path.pardir, 'source'))
    if source_directory not in sys.path:
        sys.path.insert(0, source_directory)

    # imperialism remake imports
    from imperialism_remake.client import start_screen
    from imperialism_remake.client.shell import display, icons, options
    from imperialism_remake.config import paths, user_directory
    from imperialism_remake.lib.gui import widgets


    # get user folder
    user_folder = user_directory.get_user_directory()

    # read options
    options_file = os.path.join(user_folder, 'options.json')
    if not os.path.exists(options_file):
        raise RuntimeError('Preferences file does not exist:')
    options.load_options(options_file)

    app = QtWidgets.QApplication([])

    # test for desktop availability
    rect = app.primaryScreen().geometry()
    print('desktop geometry', rect, 'minimal required screen size', display.MINIMAL_SCREEN_SIZE)

    # load global stylesheet to app
    with open(paths.GLOBAL_STYLESHEET_FILE, encoding='utf-8') as file:
        style_sheet = file.read()
    app.setStyleSheet(style_sheet)

    # set icon
    app.setWindowIcon(icons.load_ui_icon('window.icon.ico'))

    # main window
    main_window = QtWidgets.QWidget()
    # set geometry
    main_window.setGeometry(options.get_option(options.Option.MAINWINDOW_BOUNDS) or rect.adjusted(50, 50, -100, -100))
    # set title
    main_window.setWindowTitle('Imperialism Remake')
    # show in full screen, maximized or normal
    if options.get_option(options.Option.MAINWINDOW_FULLSCREEN):
        main_window.setWindowFlags(main_window.windowFlags() | QtCore.Qt.WindowType.FramelessWindowHint)
        main_window.showFullScreen()
    elif options.get_option(options.Option.MAINWINDOW_MAXIMIZED):
        main_window.showMaximized()
    else:
        main_window.show()

    # widget switcher
    widget_switcher = widgets.WidgetSwitcher(main_window)

    do_nothing = lambda *args: None
    actions = {'exit': main_window.close,
               'help': do_nothing,
               'lobby': do_nothing,
               'editor': do_nothing,
               'options': do_nothing}
    widget = start_screen.create_start_screen_widget(actions)
    widget_switcher.switch(widget)

    app.exec()
