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
Examples for base.network and server.network using chat
"""

import os
import sys

from PySide6 import QtCore

import imperialism_remake.server.server_manager


def clients_connect() -> None:
    """
    Clients try to connect.
    """
    client_a.connect_to_host(constants.NETWORK_PORT)
    client_b.connect_to_host(constants.NETWORK_PORT)


def clients_send_names() -> None:
    """
    Clients send their names.
    """
    client_a.send(constants.C.GENERAL, constants.M.GENERAL_NAME, messages.ClientName(name='Alice'))
    client_b.send(constants.C.GENERAL, constants.M.GENERAL_NAME, messages.ClientName(name='Bob'))


def client_a_subscribes() -> None:
    """
    Client A subscribes to chat messages.
    """
    client_a.connect_to_channel(constants.C.CHAT, receives_chat)
    client_a.send(constants.C.CHAT, constants.M.CHAT_SUBSCRIBE)


def client_b_subscribes() -> None:
    """
    Client B subscribes to chat messages.
    """
    client_b.connect_to_channel(constants.C.CHAT, receives_chat)
    client_b.send(constants.C.CHAT, constants.M.CHAT_SUBSCRIBE)


def receives_chat(client, channel, action, message) -> None:
    """
    Chat received

    Args:
        client: Value used for client.
        channel: Value used for channel.
        action: Value used for action.
        message: Value used for message.
    """
    if action == constants.M.CHAT_MESSAGE:
        print('client {} received chat {}'.format(client, message.text))


def client_a_chats() -> None:
    """
    Client A chats.
    """
    client_a.send(constants.C.CHAT, constants.M.CHAT_MESSAGE, messages.ChatText(text="I'm fine Bob, and you?"))


def client_b_chats() -> None:
    """
    Client B chats.
    """
    client_b.send(constants.C.CHAT, constants.M.CHAT_MESSAGE, messages.ChatText(text='Hi Alice, how are you?'))


if __name__ == '__main__':

    # add source directory to path if needed
    source_directory = os.path.realpath(
        os.path.join(os.path.abspath(os.path.dirname(__file__)), os.path.pardir, os.path.pardir, 'source'))
    if source_directory not in sys.path:
        sys.path.insert(0, source_directory)

    from imperialism_remake.base import constants, network as base_network
    from imperialism_remake.server import messages

    app = QtCore.QCoreApplication([])

    server_manager = imperialism_remake.server.server_manager.ServerManager()
    client_a = base_network.NetworkClient(messages.TO_CLIENT)
    client_b = base_network.NetworkClient(messages.TO_CLIENT)

    # actions
    QtCore.QTimer.singleShot(0, server_manager.start)
    QtCore.QTimer.singleShot(100, clients_connect)
    QtCore.QTimer.singleShot(500, clients_send_names)
    QtCore.QTimer.singleShot(800, client_a_subscribes)
    QtCore.QTimer.singleShot(1000, client_b_chats)
    QtCore.QTimer.singleShot(1200, client_b_subscribes)
    QtCore.QTimer.singleShot(1400, client_a_chats)
    QtCore.QTimer.singleShot(3000, app.quit)

    app.exec()
