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
Tests the chat on the server: subscriptions, distribution of messages and the chat log.
"""

import pytest
import server_helpers

from imperialism_remake.protocol import identifiers, messages
from imperialism_remake.server import server_chat


@pytest.fixture
def clients(qapp) -> list[server_helpers.RecordingClient]:
    """
    Two named clients, connected to the same chat receiver.
    """
    clients = [server_helpers.RecordingClient(name=name) for name in ('Alice', 'Bob')]
    receiver = server_chat.ChatReceiver(clients)
    for client in clients:
        receiver.connect(client)
    return clients


def _deliver(client: server_helpers.RecordingClient, action: identifiers.M, content=None) -> None:
    """
    Deliver a chat message of a client.
    """
    server_helpers.deliver(client, identifiers.C.CHAT, action, content or messages.Empty())


def _say(client: server_helpers.RecordingClient, text: str) -> None:
    """
    A client says something.
    """
    _deliver(client, identifiers.M.CHAT_MESSAGE, messages.ChatText(text=text))


def _log(client: server_helpers.RecordingClient) -> list[str]:
    """
    Request the chat log and return its messages.
    """
    client.sent.clear()
    _deliver(client, identifiers.M.CHAT_LOG)
    [(action, content)] = client.sent
    assert action == identifiers.M.CHAT_LOG
    return content.messages


def test_only_subscribed_clients_get_messages(clients) -> None:
    """
    A message is sent with the name of its author to all clients that are subscribed at that time.
    """
    alice, bob = clients
    _deliver(bob, identifiers.M.CHAT_SUBSCRIBE)
    _say(alice, 'Hello')
    _deliver(bob, identifiers.M.CHAT_UNSUBSCRIBE)
    _say(alice, 'Anybody here?')

    assert alice.sent == []
    [(action, content)] = bob.sent
    assert action == identifiers.M.CHAT_MESSAGE
    assert content.text.endswith(': Alice - Hello')


def test_chat_log_contains_earlier_messages(clients) -> None:
    """
    The chat log is empty at first and then has the messages of all clients in their order.
    """
    alice, bob = clients
    assert _log(bob) == []
    _say(alice, 'Hello')
    _say(bob, 'Hi')

    assert [message.split(': ', 1)[1] for message in _log(bob)] == ['Alice - Hello', 'Bob - Hi']


def test_chat_log_keeps_the_last_messages(clients) -> None:
    """
    The oldest messages are dropped from a full chat log.
    """
    for number in range(server_chat.MAX_LOG_MESSAGES + 1):
        _say(clients[0], str(number))

    log = _log(clients[0])
    assert len(log) == server_chat.MAX_LOG_MESSAGES
    assert log[0].endswith(' - 1')
    assert log[-1].endswith(' - {}'.format(server_chat.MAX_LOG_MESSAGES))


def test_long_messages_are_cut(clients) -> None:
    """
    A long message is cut for the subscribers and in the chat log.
    """
    alice, bob = clients
    _deliver(bob, identifiers.M.CHAT_SUBSCRIBE)
    _say(alice, 'x' * 2 * server_chat.MAX_MESSAGE_LENGTH)

    [(_, content)] = bob.sent
    assert len(content.text) == server_chat.MAX_MESSAGE_LENGTH
    assert _log(bob) == [content.text]
