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
Using Signals of Qt, we refine on the network Client class in lib/network.py. Channels are
introduced which have names and a signal to connect/disconnect to.

Every message is an envelope (a JSON object) with the protocol version, the channel and action names and the
content. The content of each action is a Pydantic model; a network client validates incoming content against the
models it is given for its direction (to the server or to a client) and closes the connection on anything else.
"""

import logging
import typing

import pydantic
from PySide6 import QtCore, QtNetwork

from imperialism_remake.base import constants
from imperialism_remake.lib import network as lib_network

logger: logging.Logger = logging.getLogger(__name__)

#: version of the message protocol, increase it when messages change incompatibly
PROTOCOL_VERSION = 1

#: content models of the actions a network client accepts
ContentModels = typing.Mapping[constants.M, type[pydantic.BaseModel]]


class NetworkClient(lib_network.ExtendedTcpSocket):
    """
    Extending the Client class (wrapper around QTcpSocket sending and receiving messages) with
    channels (see Channel) and processing logic, as well as further wrapping the messages
    (specifying the channel as address).

    The Channel implementation is completely hidden, one just calls the connect/disconnect methods
    in this class.

    This is kind of a service-subscription pattern and allows for reducing complexity and
    decoupling of the message transport and message processing.
    """

    def __init__(self, incoming_contents: ContentModels, socket: QtNetwork.QTcpSocket = None) -> None:
        """
        We start with an empty channels list.

        Args:
            incoming_contents: Content model for each action this client accepts.
            socket: A socket if there is one existing already.
        """
        super().__init__(socket)
        self._incoming_contents = incoming_contents
        self.received.connect(self._process)
        self.channels = {}

    def _create_new_channel(self, channel: constants.C) -> None:
        """
        Given a new channel name (cannot already exist, otherwise an error will be thrown) creates
        a channel of this name.

        Args:
            channel: Name of the channel.

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        if channel in self.channels:
            raise RuntimeError('Channel with this name already existing.')
        self.channels[channel] = Channel()

    def _remove_channel(self, channel: constants.C, ignore_not_existing: bool=False) -> None:
        """
        Given a channel name, removes this channel if it is existing. Raises an error if not
        existing and ignore_not_existing is not True.

            already existing.

        Args:
            channel: Name of the channel
            ignore_not_existing: If True does not raise an error if channel with this name is

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        if channel in self.channels:
            del self.channels[channel]
        elif not ignore_not_existing:
            raise RuntimeError('Channel with this name not existing.')

    def connect_to_channel(self, channel: constants.C, callback: callable) -> None:
        """
        Connect a callback to a channel with a specific name.

        As a convenience shortcut, if a channel of this name is not yet existing, creates a new one
        before.

        Args:
            channel: Name of the channel
            callback: A callable
        """
        if channel not in self.channels:
            self._create_new_channel(channel)
        self.channels[channel].received.connect(callback)
        self.channels[channel].callbacks.append(callback)

    def disconnect_from_channel(self, channel: constants.C, callback: callable) -> None:
        """
        Disconnects a callback from a channel. Other callbacks of the channel stay connected; the channel is removed
        when its last callback is disconnected. Disconnecting a callback that is not connected only logs a warning,
        so cleaning up twice is harmless.

        Args:
            channel: Name of the channel
            callback: A callable
        """
        if channel not in self.channels or callback not in self.channels[channel].callbacks:
            logger.warning('%s is not connected to channel %s', callback, channel)
            return
        self.channels[channel].received.disconnect(callback)
        self.channels[channel].callbacks.remove(callback)
        if not self.channels[channel].callbacks:
            self._remove_channel(channel)

    def _process(self, letter) -> None:
        """
        A letter (a message) was received from the underlying ExtendedTcpSocket framework.
        Not intended for outside use. Validates the envelope and its content, then emits the received signal of the
        channel. Invalid letters close the connection; letters for a channel without receivers are dropped.

        Args:
            letter: The letter that was received (a decoded JSON value).
        """
        logger.debug('network client received letter: {}'.format(letter))
        try:
            channel, action, content = self._unpack(letter)
        except ValueError as error:
            self.reject(str(error))
            return

        # do we have receivers in this category
        if channel not in self.channels:
            logger.warning('dropped message %s on channel %s which has no receivers', action, channel)
            return
        # send to channel and increase channel counter
        self.channels[channel].message_counter += 1
        self.channels[channel].received.emit(self, channel, action, content)
        # note: channel with name channel_name may now already not be existing anymore (may be
        # removed during processing)

    def _unpack(self, letter) -> tuple[constants.C, constants.M, pydantic.BaseModel]:
        """
        Validate a received letter.

        Args:
            letter: The decoded JSON value.

        Returns:
            Channel, action and validated content.

        Raises:
            ValueError: If the letter is not a valid envelope or its content does not fit the action.
        """
        if not isinstance(letter, dict) or set(letter) != {'protocol_version', 'channel', 'action', 'content'}:
            raise ValueError('message is not a valid envelope')
        if letter['protocol_version'] != PROTOCOL_VERSION:
            raise ValueError('protocol version {!r} is not the supported version {}'
                             .format(letter['protocol_version'], PROTOCOL_VERSION))
        try:
            channel = constants.C[letter['channel']]
            action = constants.M[letter['action']]
        except (KeyError, TypeError):
            raise ValueError('unknown channel {!r} or action {!r}'.format(letter['channel'], letter['action']))
        if action not in self._incoming_contents:
            raise ValueError('action {} is not accepted here'.format(action.name))
        try:
            content = self._incoming_contents[action].model_validate(letter['content'])
        except pydantic.ValidationError as error:
            raise ValueError('invalid content for action {}: {}'.format(action.name, error)) from error
        return channel, action, content

    def send(self, channel: constants.C, action: constants.M, content: pydantic.BaseModel | None = None) -> None:
        """
        Given a channel, an action and optionally a content model wraps them in an envelope (a letter) and sends it.

        Args:
            channel: Channel id
            action: action id
            content: Message content, None for actions without content.
        """
        letter = {'protocol_version': PROTOCOL_VERSION, 'channel': channel.name, 'action': action.name,
                  'content': content.model_dump(mode='json') if content is not None else {}}
        super().send(letter)


class Channel(QtCore.QObject):
    """
    Just contains a single signal you can connect/disconnect to/from and which sends a client and a
    value (the message) when emitted. This way many outside parts can subscribe to this channel and
    using Qt also we can cross thread boundaries easily.

    A callback of a deleted Qt object is dropped by Qt but stays in the callbacks list, which only keeps the
    channel alive.
    """

    #: signal
    received = QtCore.Signal(NetworkClient, constants.C, constants.M, object)

    def __init__(self) -> None:
        """
        Initialize the instance.
        """
        super().__init__()
        self.message_counter = 0
        #: the connected callbacks, a channel without callbacks is removed
        self.callbacks = []
