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
Preferences Widget
"""

import logging

from PySide6 import QtCore, QtGui, QtNetwork, QtWidgets

from imperialism_remake.client.shell import audio, icons, options
from imperialism_remake.client.shell.connection import ClientNetworkConnection
from imperialism_remake.lib.gui import layouts, widgets
from imperialism_remake.lib.net import addresses
from imperialism_remake.protocol import identifiers

logger: logging.Logger = logging.getLogger(__name__)

#: service that answers with the public IPv4 address of the asking computer as plain text
PUBLIC_ADDRESS_URL = 'https://api.ipify.org'

#: milliseconds to wait for the public IP address
PUBLIC_ADDRESS_TIMEOUT = 10000


class PreferencesWidget(QtWidgets.QWidget):
    """
    Content widget for the options/preferences dialog window, based on QTabWidget.
    """

    def __init__(self, connection: ClientNetworkConnection, *args, **kwargs) -> None:
        """
        Create and add all tab

        Args:
            connection: The connection to the server.
            *args: Value used for args.
            **kwargs: Value used for kwargs.
        """
        super().__init__(*args, **kwargs)

        self._connection = connection

        toolbar = QtWidgets.QToolBar()
        toolbar.setIconSize(QtCore.QSize(32, 32))
        action_group = QtGui.QActionGroup(toolbar)

        # general preferences
        action_general = widgets.create_action(icons.load_ui_icon('icon.preferences.general.svg'),
                                               'Show general preferences', action_group,
                                               toggle_connection=self._toggled_action_preferences_general, checkable=True)
        toolbar.addAction(action_general)

        # network preferences
        a = widgets.create_action(icons.load_ui_icon('icon.preferences.network.svg'),
                                  'Show network preferences', action_group,
                                  toggle_connection=self._toggled_action_preferences_network, checkable=True)
        toolbar.addAction(a)

        # graphics preferences
        a = widgets.create_action(icons.load_ui_icon('icon.preferences.graphics.svg'),
                                  'Show graphics preferences', action_group,
                                  toggle_connection=self._toggled_action_preferences_graphics, checkable=True)
        toolbar.addAction(a)

        # music preferences
        a = widgets.create_action(icons.load_ui_icon('icon.preferences.music.svg'),
                                  'Show music preferences', action_group,
                                  toggle_connection=self._toggled_action_preferences_music, checkable=True)
        toolbar.addAction(a)

        # spacer
        spacer = QtWidgets.QWidget()
        spacer.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Expanding)
        toolbar.addWidget(spacer)

        # reset preferences
        a = QtGui.QAction(icons.load_ui_icon('icon.preferences.reset.svg'), 'Reset preferences', self)
        a.triggered.connect(self.reset_preferences)
        toolbar.addAction(a)

        self.stacked_layout = QtWidgets.QStackedLayout()

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(toolbar)
        layout.addLayout(self.stacked_layout)

        # empty lists
        self._check_boxes = []
        self._line_edits = []
        self._sliders = []

        # looks up the public IP address
        self._network_access = QtNetwork.QNetworkAccessManager(self)

        # add tabs
        self._layout_widget_preferences_general()
        self._layout_widget_preferences_graphics()
        self._layout_widget_preferences_music()
        self._layout_widget_preferences_network()

        # initially show general preferences
        action_general.setChecked(True)

    def reset_preferences(self) -> None:
        """
        Shows small confirmation dialog, then resets preferences to factory standard.
        """
        answer = QtWidgets.QMessageBox.question(self, 'Preferences', 'Restore standard preferences?',
                                                QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No,
                                                QtWidgets.QMessageBox.StandardButton.No)
        if answer == QtWidgets.QMessageBox.StandardButton.Yes:
            pass

    def _toggled_action_preferences_general(self, checked) -> None:
        """
        Toolbar button for general preferences toggled.

        Args:
            checked: If True, the button is now checked.
        """
        if checked:
            self.stacked_layout.setCurrentWidget(self.tab_general)

    def _layout_widget_preferences_general(self) -> None:
        """
        Create general options widget.
        """
        tab = QtWidgets.QWidget()
        tab_layout = QtWidgets.QVBoxLayout(tab)

        # language
        label = QtWidgets.QLabel('Choose')
        combobox = QtWidgets.QComboBox()
        tab_layout.addWidget(layouts.wrap_in_groupbox(layouts.wrap_in_boxlayout((label, combobox)), 'User Interface Language'))

        # vertical stretch
        tab_layout.addStretch()

        # add tab
        self.tab_general = tab
        self.stacked_layout.addWidget(tab)

    def _toggled_action_preferences_graphics(self, checked) -> None:
        """
        Toolbar button for graphical preferences toggled.

        Args:
            checked: Value used for checked.
        """
        if checked:
            self.stacked_layout.setCurrentWidget(self.tab_graphics)

    def _layout_widget_preferences_graphics(self) -> None:
        """
        Create graphical options widget.
        """

        tab = QtWidgets.QWidget()
        tab_layout = QtWidgets.QVBoxLayout(tab)

        # full screen mode
        checkbox = QtWidgets.QCheckBox('Full screen mode')
        self._register_check_box(checkbox, options.Option.MAINWINDOW_FULLSCREEN)
        tab_layout.addWidget(checkbox)

        # vertical stretch
        tab_layout.addStretch()

        # add tab
        self.tab_graphics = tab
        self.stacked_layout.addWidget(tab)

    def _toggled_action_preferences_network(self, checked) -> None:
        """
        Toolbar button for network preferences toggled.

        Args:
            checked: Value used for checked.
        """
        if checked:
            self.stacked_layout.setCurrentWidget(self.tab_network)

    def _layout_widget_preferences_network(self) -> None:
        """
        Create network options widget.
        """
        tab = QtWidgets.QWidget()
        tab_layout = QtWidgets.QVBoxLayout(tab)

        # client
        layout = QtWidgets.QVBoxLayout()
        if self._connection.is_connected():
            peer_address, peer_port = self._connection.get_peer_address()
            status = 'Connected to {}:{}'.format(peer_address.toString(), peer_port)
        else:
            status = 'Disconnected'
        layout.addWidget(QtWidgets.QLabel(status))
        tab_layout.addWidget(layouts.wrap_in_groupbox(layout, 'Client'))
        # alias name edit box
        label = QtWidgets.QLabel('Alias')
        edit = QtWidgets.QLineEdit()
        edit.setFixedWidth(300)
        self._register_line_edit(edit, options.Option.LOCALCLIENT_NAME)
        layout.addLayout(layouts.wrap_in_boxlayout((label, edit)))

        # local server group box
        layout = QtWidgets.QVBoxLayout()
        local_addresses = addresses.local_addresses()
        layout.addWidget(QtWidgets.QLabel('Local IP addresses: {}'.format(', '.join(local_addresses) or 'unknown')))
        # public address, only looked up on request
        self._public_address_label = QtWidgets.QLabel('Public IP address: not looked up')
        self._public_address_label.setToolTip(
            'Players on the internet can only connect if port {} is forwarded to this computer.'
            .format(identifiers.NETWORK_PORT))
        self._public_address_button = QtWidgets.QPushButton('Look up')
        self._public_address_button.setToolTip('Asks {} for the public IP address.'.format(PUBLIC_ADDRESS_URL))
        self._public_address_button.clicked.connect(self._look_up_public_address)
        layout.addLayout(layouts.wrap_in_boxlayout((self._public_address_label, self._public_address_button)))
        # accepts incoming connections checkbox
        checkbox = QtWidgets.QCheckBox('Accepts incoming connections')
        self._register_check_box(checkbox, options.Option.LOCALSERVER_OPEN)
        layout.addWidget(checkbox)
        # alias name edit box
        label = QtWidgets.QLabel('Alias')
        edit = QtWidgets.QLineEdit()
        edit.setFixedWidth(300)
        self._register_line_edit(edit, options.Option.LOCALSERVER_NAME)
        layout.addLayout(layouts.wrap_in_boxlayout((label, edit)))
        # actions toolbar
        toolbar = QtWidgets.QToolBar()
        toolbar.setIconSize(QtCore.QSize(24, 24))
        # show local server monitor
        toolbar.addAction(
            widgets.create_action(icons.load_ui_icon('icon.preferences.network.svg'), 'Show local server monitor', toolbar))
        layout.addLayout(layouts.wrap_in_boxlayout(toolbar))
        tab_layout.addWidget(layouts.wrap_in_groupbox(layout, 'Local Server'))

        # remote server group box
        layout = QtWidgets.QVBoxLayout()
        # remote server address
        label = QtWidgets.QLabel('Remote IP address')
        edit = QtWidgets.QLineEdit()
        edit.setFixedWidth(300)
        layout.addLayout(layouts.wrap_in_boxlayout((label, edit)))
        # actions toolbar
        toolbar = QtWidgets.QToolBar()
        toolbar.setIconSize(QtCore.QSize(24, 24))
        # connect to remote server
        a = widgets.create_action(icons.load_ui_icon('icon.preferences.network.svg'), 'Connect/Disconnect to remote server',
                                  toolbar, checkable=True)
        toolbar.addAction(a)
        layout.addLayout(layouts.wrap_in_boxlayout(toolbar))
        tab_layout.addWidget(layouts.wrap_in_groupbox(layout, 'Remote Server'))

        # vertical stretch
        tab_layout.addStretch()

        # add tab
        self.tab_network = tab
        self.stacked_layout.addWidget(tab)

    def _look_up_public_address(self) -> None:
        """
        Asks a service on the internet for the public IP address, without waiting for the answer.
        """
        self._public_address_button.setEnabled(False)
        self._public_address_label.setText('Public IP address: looking up …')
        reply = addresses.request_public_address(self._network_access, PUBLIC_ADDRESS_URL, PUBLIC_ADDRESS_TIMEOUT)
        reply.finished.connect(lambda: self._show_public_address(reply))

    def _show_public_address(self, reply: QtNetwork.QNetworkReply) -> None:
        """
        Shows the public IP address received from the service, or unknown if there is none.

        Args:
            reply: The finished reply of the service.
        """
        address = addresses.public_address(reply) or 'unknown'
        reply.deleteLater()
        self._public_address_label.setText('Public IP address: {}'.format(address))
        self._public_address_button.setEnabled(True)

    def _toggled_action_preferences_music(self, checked) -> None:
        """
        Toolbar button for music preferences toggled.

        Args:
            checked: Value used for checked.
        """
        if checked:
            self.stacked_layout.setCurrentWidget(self.tab_music)

    def _layout_widget_preferences_music(self) -> None:
        """
        Create music options widget.
        """
        tab = QtWidgets.QWidget()
        tab_layout = QtWidgets.QVBoxLayout(tab)

        # soundtrack section
        layout = QtWidgets.QVBoxLayout()

        # mute checkbox
        checkbox = QtWidgets.QCheckBox('Mute soundtrack')
        self._register_check_box(checkbox, options.Option.SOUNDTRACK_MUTE)
        layout.addWidget(checkbox)

        # volume slide
        layout.addWidget(QtWidgets.QLabel('Volume'))
        slider = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        slider.setRange(0, 100)
        slider.setTickInterval(25)
        slider.setTickPosition(QtWidgets.QSlider.TickPosition.TicksBelow)
        slider.setMaximumWidth(100)
        self._register_slider(slider, options.Option.SOUNDTRACK_VOLUME)
        layout.addWidget(slider)

        # wrap in group box and add to tab
        tab_layout.addWidget(layouts.wrap_in_groupbox(layout, 'Soundtrack'))

        # vertical stretch
        tab_layout.addStretch()

        # add tab
        self.tab_music = tab
        self.stacked_layout.addWidget(tab)

    def _register_check_box(self, checkbox, option) -> None:
        """
        Takes an option identifier (str) where the option value must be True/False and sets a checkbox according
        to the current value. Stores the checkbox, option pair in a list.

        Args:
            checkbox: Value used for checkbox.
            option: Value used for option.
        """
        checkbox.setChecked(options.get_option(option))
        self._check_boxes.append((checkbox, option))

    def _register_slider(self, slider, option) -> None:
        """
        Args:
            slider: Value used for slider.
            option: Value used for option.
        """
        slider.setValue(options.get_option(option))
        self._sliders.append((slider, option))

    def _register_line_edit(self, edit, option) -> None:
        """
        Args:
            edit: Value used for edit.
            option: Value used for option.
        """
        edit.setText(options.get_option(option))
        self._line_edits.append((edit, option))

    def close_request(self, parent_widget) -> bool:
        """
        User wants to close the dialog, check if an option has been changed. If an option has been changed, ask for
        okay from user and update the options.

        Also react on some updated options (others might only take affect after a restart of the application).
        We immediately : start/stop music (mute option) and set its volume

        Args:
            parent_widget: Value used for parent widget.

        Returns:
            Result produced by this operation.

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        changed_options = self._changed_options()

        if changed_options:
            answer = QtWidgets.QMessageBox.question(parent_widget, 'Preferences', 'Save modified preferences',
                                                    QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No,
                                                    QtWidgets.QMessageBox.StandardButton.Yes)
            if answer == QtWidgets.QMessageBox.StandardButton.Yes:
                for option, value in changed_options.items():
                    options.set_option(option, value)
                # start/stop audio player (depending on mute)
                soundtrack_player = audio.soundtrack_player
                if soundtrack_player is None:
                    raise RuntimeError('Soundtrack player was not initialized.')
                soundtrack_player.set_volume(options.get_option(options.Option.SOUNDTRACK_VOLUME))
                if options.get_option(options.Option.SOUNDTRACK_MUTE):
                    soundtrack_player.stop()
                else:
                    soundtrack_player.play()
        return True

    def _changed_options(self) -> dict:
        """
        Compare the input widgets with the current options. Blank names count as the default name.

        Returns:
            The new values of the options that differ.
        """
        values = {option: box.isChecked() for box, option in self._check_boxes}
        values.update({option: edit.text().strip() or option.default for edit, option in self._line_edits})
        values.update({option: slider.value() for slider, option in self._sliders})
        return {option: value for option, value in values.items() if value != options.get_option(option)}
