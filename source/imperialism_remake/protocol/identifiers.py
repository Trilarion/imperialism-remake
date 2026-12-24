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
Identifiers shared by client and server: the network port, the protocol version, channels and message types.
"""

from enum import unique

from imperialism_remake.lib.common import auto_enum

#: port the server listens on
NETWORK_PORT = 42932

#: version of the message protocol, increase it when messages change incompatibly
PROTOCOL_VERSION = 3


@unique
class C(auto_enum.AutoNumberedEnum):
    """
    Predefined channels for network communication.
    """

    GENERAL = ()
    CHAT = ()
    SYSTEM = ()
    LOBBY = ()
    GAME = ()


@unique
class M(auto_enum.AutoNumberedEnum):
    """
    Predefined network message types.
    """

    SYSTEM_SHUTDOWN = ()
    SYSTEM_MONITOR_UPDATE = ()

    CHAT_SUBSCRIBE = ()
    CHAT_UNSUBSCRIBE = ()
    CHAT_LOG = ()
    CHAT_MESSAGE = ()

    GENERAL_NAME = ()

    LOBBY_SCENARIO_CORE_LIST = ()
    LOBBY_SCENARIO_PREVIEW = ()
    LOBBY_SCENARIO_PREVIEW_REFUSED = ()
    LOBBY_CONNECTED_CLIENTS = ()

    GAME_TURN_PROCESS_REQUEST = ()
    GAME_TURN_PROCESS_RESPONSE = ()
    GAME_SAVE_REQUEST = ()
    GAME_SAVE_RESPONSE = ()
    GAME_SAVE_REFUSED = ()
    GAME_LOAD_REQUEST = ()
    GAME_LOAD_RESPONSE = ()
    GAME_LOAD_REFUSED = ()
