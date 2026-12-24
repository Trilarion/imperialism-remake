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
Basic general network functionality (client and server) wrapping around QtNetwork.QTcpSocket and QtNetwork.QTcpServer.

Messages are JSON values, encoded as UTF-8 and compressed with zlib. Each message is sent as one frame: a 4-byte
big-endian length followed by the compressed bytes (the same layout as a QByteArray written with QDataStream).

Received data is untrusted: frames larger than MAX_MESSAGE_SIZE, messages that decompress to more than
MAX_UNCOMPRESSED_SIZE and anything that is not valid JSON close the connection.
"""

import json
import logging
import time
import typing
import zlib

from PySide6 import QtCore, QtNetwork

#: shortcut for QtNetwork.QHostAddress.SpecialAddress.LocalHost/Any
SCOPE = {
    'local': QtNetwork.QHostAddress.SpecialAddress.LocalHost,
    'any': QtNetwork.QHostAddress.SpecialAddress.Any,
}

logger: logging.Logger = logging.getLogger(__name__)

#: maximal size of a received compressed message in bytes
MAX_MESSAGE_SIZE = 16 * 1024 * 1024
#: maximal size of a received message after decompression in bytes
MAX_UNCOMPRESSED_SIZE = 64 * 1024 * 1024
#: size of the length header of a frame in bytes
_HEADER_SIZE = 4


class ExtendedTcpSocket(QtCore.QObject):
    """
    Wrapper around QtNetwork.QTcpSocket. The socket can either be given in the initialization or be created there.
    Sends and reads messages via serialization (JSON), compression (zlib) and framing (length header) as well as
    un-framing, de-compressing and de-serialization on the other side.
    """

    #: signal for socket connected
    connected = QtCore.Signal()
    #: signal for socket disconnected
    disconnected = QtCore.Signal()
    #: signal for a SocketError
    error = QtCore.Signal(QtNetwork.QAbstractSocket.SocketError)
    #: signal for a received message (only whole messages are emitted)
    received = QtCore.Signal(object)

    def __init__(self, socket: QtNetwork.QTcpSocket | None = None) -> None:
        """
        Initializes the extended TCP socket. Either wraps around an existing socket or creates its own and resets
        the number of bytes written.

        Args:
            socket: An already existing socket or None if none is given.
        """
        super().__init__()

        # new QTcpSocket() if none is given
        if socket is not None:
            self.socket = socket
        else:
            self.socket = QtNetwork.QTcpSocket()
        # as a child the socket is deleted after its connections to this wrapper are cut; otherwise deleting both while
        # connected emits disconnected into the already partly deleted wrapper and crashes
        self.socket.setParent(self)

        # some wiring, new data is handled by _receive()
        self.socket.readyRead.connect(self._receive)
        self.socket.errorOccurred.connect(self.error)
        self.socket.connected.connect(self.connected)
        self.socket.disconnected.connect(self.disconnected)
        self.socket.bytesWritten.connect(self.count_bytes_written)

        self.bytes_written = 0

    def peer_address(self):
        """
        Returns the peer address. The socket must be connected first.

        Returns:
            A tuple of the peer address and the peer port
        """
        return self.socket.peerAddress(), self.socket.peerPort()

    def disconnect_from_host(self) -> None:
        """
        Attempts to close the underlying socket.
        """
        self.socket.disconnectFromHost()

    def flush(self, timeout_ms: int = 1000) -> bool:
        """
        Writes pending data to the socket and waits until it has been written.

        Needed before the process exits, because buffered data is otherwise never sent.

        Args:
            timeout_ms: Maximum time to wait for the data to be written in milliseconds.

        Returns:
            True if all pending data was written, False otherwise.
        """
        self.socket.flush()
        if self.socket.bytesToWrite() == 0:
            return True
        if not self.socket.waitForBytesWritten(timeout_ms):
            logger.warning('pending data could not be written within %d ms', timeout_ms)
            return False
        return True

    def connect_to_host(self, port, host: str='local') -> None:
        """
        Tries to connect to a host specified by port and host address.

        Args:
            port: The port number to connect to.
            host: The host address (or 'local' for the local host) to connect to.

        Raises:
            RuntimeError: Raised when the socket is already connected or the host cannot be reached.
        """
        # Qt would keep the existing connection and the wait below would report success, even for a different host
        if self.is_connected():
            raise RuntimeError('Already connected, disconnect first.')
        if host == 'local':
            host = SCOPE['local']
        logger.info('client connecting to host=%s port=%d', host, port)
        # try to connect multiple times - maybe the server did not manage to start, yet
        failure_count = 0
        while True:
            self.socket.connectToHost(host, port)
            if self.socket.waitForConnected(2000):
                break
            else:
                time.sleep(0.2)
                logger.warning("connection delayed - will try again")
                failure_count += 1
                if failure_count == 10:
                    raise RuntimeError('Failed to connect to server: host={} port={}'.format(host, port))
        logger.info('client successfully connected to host=%s port=%d', host, port)

    def is_connected(self) -> bool:
        """
        Returns:
            True if it is connected
        """
        return self.socket.state() == QtNetwork.QAbstractSocket.SocketState.ConnectedState

    def reject(self, reason: str) -> None:
        """
        Closes the connection immediately because the peer sent something unacceptable.

        Args:
            reason: Why the connection is closed, for the log.
        """
        logger.warning('closing connection to %s:%s, %s', self.socket.peerAddress().toString(),
                       self.socket.peerPort(), reason)
        self.socket.abort()

    def _receive(self) -> None:
        """
        Called by the sockets readyRead signal. Not intended for outside use.
        Processes every complete frame that is available; an incomplete frame stays in the socket buffer until the
        rest arrives.
        """
        while self.socket.state() == QtNetwork.QAbstractSocket.SocketState.ConnectedState:
            if self.socket.bytesAvailable() < _HEADER_SIZE:
                return
            size = int.from_bytes(self.socket.peek(_HEADER_SIZE).data(), 'big')
            if size > MAX_MESSAGE_SIZE:
                self.reject('message of {} bytes is too large'.format(size))
                return
            if self.socket.bytesAvailable() < _HEADER_SIZE + size:
                return
            self.socket.read(_HEADER_SIZE)
            payload = self.socket.read(size).data()

            try:
                value = _decode(payload)
            except ValueError as error:
                self.reject(str(error))
                return

            logger.debug('socket received: %s', value)
            self.received.emit(value)

    def send(self, value) -> None:
        """
        Sends a message by serializing, compressing and framing it, then writing it to the TCP socket.

        Args:
            value: The message to send, a JSON-serializable value.

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        if not self.is_connected():
            raise RuntimeError('Try to send on unconnected socket.')

        logger.debug('socket send: %s', value)

        compressed = zlib.compress(json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
        self.socket.write(QtCore.QByteArray(len(compressed).to_bytes(_HEADER_SIZE, 'big') + compressed))

    def count_bytes_written(self, bytes) -> None:
        """
        Called by the sockets bytesWritten signal. Not intended for outside use.

        Args:
            bytes: Number of written bytes.
        """
        self.bytes_written += bytes


class ExtendedTcpServer(QtCore.QObject):
    """
    Wrapper around QtNetwork.QTcpServer providing some simple functionality to determine the scope (local/any) and
    to delegate the acceptError and newConnection signals of the underlying QTcpServer.
    """

    #: signal for a new connected client socket
    new_client = QtCore.Signal(QtNetwork.QTcpSocket)

    def __init__(self) -> None:
        """
        Initialize the instance.
        """
        super().__init__()
        self.tcp_server = QtNetwork.QTcpServer(self)
        self.tcp_server.acceptError.connect(self.accept_error)
        self.tcp_server.newConnection.connect(self._new_connection)

    def accept_error(self, socket_error) -> None:
        """
        An error occurred.

        Args:
            socket_error: QAbstractSocket::SocketError
        """
        logger.info('accept error %s', socket_error)

    def start(self, port, scope: typing.Literal['local', 'any'] = 'local') -> None:
        """
        Given a port number and a scope (local/any), starts listening.

        Args:
            port: The port number.
            scope: The scope (local/any).

        Raises:
            RuntimeError: Raised when the operation cannot complete.
        """
        host = SCOPE[scope]
        logger.info('server listens on host=%s port=%d', host, port)
        if not self.tcp_server.listen(host, port):
            raise RuntimeError('Network error: cannot listen on port {}: {}'
                               .format(port, self.tcp_server.errorString()))
        logger.info('is listening %s', self.tcp_server.isListening())

    def is_listening(self):
        """
        Is the server listening (active)?

        Returns:
            Result produced by this operation.
        """
        return self.tcp_server.isListening()

    def stop(self) -> None:
        """
        Stops listening/closes the server.
        """
        if self.tcp_server.isListening():
            self.tcp_server.close()

    def _new_connection(self) -> None:
        """
        Called by the newConnection signal of the QTCPServer. Not intended for outside use.
        Zero or more new clients might be available, emit new_client signal for each of them.
        """
        logger.info('new connection on server')
        while self.tcp_server.hasPendingConnections():
            # returns a new QTcpSocket
            socket = self.tcp_server.nextPendingConnection()
            # emit signal
            self.new_client.emit(socket)


def _decode(payload: bytes) -> typing.Any:
    """
    Decompresses and decodes a received message.

    Args:
        payload: The compressed message.

    Returns:
        The JSON value.

    Raises:
        ValueError: If the payload is not a complete zlib stream, decompresses to more than MAX_UNCOMPRESSED_SIZE
            or is not valid UTF-8 JSON.
    """
    decompressor = zlib.decompressobj()
    try:
        data = decompressor.decompress(payload, MAX_UNCOMPRESSED_SIZE)
    except zlib.error as error:
        raise ValueError('message cannot be decompressed: {}'.format(error)) from error
    if decompressor.unconsumed_tail:
        raise ValueError('message decompresses to more than {} bytes'.format(MAX_UNCOMPRESSED_SIZE))
    if not decompressor.eof or decompressor.unused_data:
        raise ValueError('message is not a single complete zlib stream')
    try:
        return json.loads(data.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError('message is not valid JSON: {}'.format(error)) from error
