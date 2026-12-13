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
Tests the message envelope of the network client: validation of incoming messages.
"""

import pytest

from imperialism_remake.base import constants
from imperialism_remake.base import network as base_network
from imperialism_remake.server import messages


@pytest.fixture
def client(qapp, monkeypatch):
    """
    An unconnected network client accepting chat messages, recording what it delivers and rejects.
    """
    client = base_network.NetworkClient({constants.M.CHAT_MESSAGE: messages.ChatText})
    client.delivered = []
    client.rejected = []
    client.connect_to_channel(constants.C.CHAT, lambda *letter: client.delivered.append(letter[2:]))
    monkeypatch.setattr(client, 'reject', client.rejected.append)
    return client


def _letter(**changes) -> dict:
    """
    A valid chat message envelope, with some entries changed.
    """
    letter = {'protocol_version': base_network.PROTOCOL_VERSION, 'channel': 'CHAT', 'action': 'CHAT_MESSAGE',
              'content': {'text': 'Hello'}}
    letter.update(changes)
    return letter


def test_valid_message_is_delivered_as_model(client) -> None:
    """
    A valid message reaches the channel with its validated content model.
    """
    client._process(_letter())

    assert client.delivered == [(constants.M.CHAT_MESSAGE, messages.ChatText(text='Hello'))]
    assert client.rejected == []


@pytest.mark.parametrize('letter', [
    ['not', 'an', 'envelope'],
    {'channel': 'CHAT', 'action': 'CHAT_MESSAGE', 'content': {'text': 'Hello'}},
    _letter(protocol_version=base_network.PROTOCOL_VERSION + 1),
    _letter(channel='NO_SUCH_CHANNEL'),
    _letter(action='NO_SUCH_ACTION'),
    _letter(action='SYSTEM_SHUTDOWN'),
    _letter(content={'text': 42}),
    _letter(content={'text': 'Hello', 'extra': 1}),
], ids=['not a dict', 'no version', 'other version', 'unknown channel', 'unknown action', 'action not accepted',
        'invalid content', 'unknown field'])
def test_invalid_message_is_rejected(client, letter) -> None:
    """
    Invalid envelopes and contents are not delivered and close the connection.
    """
    client._process(letter)

    assert client.delivered == []
    assert len(client.rejected) == 1


def test_message_for_channel_without_receivers_is_dropped(qapp, monkeypatch) -> None:
    """
    A valid message for a channel nobody listens to is dropped without closing the connection.
    """
    client = base_network.NetworkClient({constants.M.CHAT_MESSAGE: messages.ChatText})
    rejected = []
    monkeypatch.setattr(client, 'reject', rejected.append)

    client._process(_letter())

    assert rejected == []


@pytest.fixture
def shared(qapp):
    """
    An unconnected network client with two receivers on the system channel, recording what each receives.
    """
    client = base_network.NetworkClient({constants.M.GAME_SAVE_RESPONSE: messages.Empty})
    client.first, client.second = [], []
    client.first_callback = lambda *letter: client.first.append(letter[2])
    client.second_callback = lambda *letter: client.second.append(letter[2])
    client.connect_to_channel(constants.C.SYSTEM, client.first_callback)
    client.connect_to_channel(constants.C.SYSTEM, client.second_callback)
    return client


def _system_letter() -> dict:
    """
    A valid message on the system channel.
    """
    return {'protocol_version': base_network.PROTOCOL_VERSION, 'channel': 'SYSTEM', 'action': 'GAME_SAVE_RESPONSE',
            'content': {}}


def test_disconnect_keeps_other_receivers(shared) -> None:
    """
    Disconnecting one receiver leaves the other receivers of the channel connected.
    """
    shared.disconnect_from_channel(constants.C.SYSTEM, shared.first_callback)
    shared._process(_system_letter())

    assert shared.first == []
    assert shared.second == [constants.M.GAME_SAVE_RESPONSE]


def test_channel_is_removed_with_its_last_receiver(shared) -> None:
    """
    A channel exists as long as it has receivers.
    """
    shared.disconnect_from_channel(constants.C.SYSTEM, shared.first_callback)
    assert constants.C.SYSTEM in shared.channels
    shared.disconnect_from_channel(constants.C.SYSTEM, shared.second_callback)
    assert constants.C.SYSTEM not in shared.channels


@pytest.mark.parametrize('channel', [constants.C.SYSTEM, constants.C.CHAT])
def test_disconnecting_unknown_callback_changes_nothing(shared, channel) -> None:
    """
    Disconnecting a callback that is not connected (or from an unknown channel) neither raises nor removes the
    receivers that are connected.
    """
    shared.disconnect_from_channel(channel, lambda *letter: None)
    shared.disconnect_from_channel(constants.C.SYSTEM, shared.first_callback)
    shared.disconnect_from_channel(constants.C.SYSTEM, shared.first_callback)
    shared._process(_system_letter())

    assert shared.second == [constants.M.GAME_SAVE_RESPONSE]
