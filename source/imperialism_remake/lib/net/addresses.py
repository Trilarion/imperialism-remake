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
Local and public IP addresses of this computer.
"""

import ipaddress
import logging

from PySide6 import QtCore, QtNetwork

logger: logging.Logger = logging.getLogger(__name__)


def local_addresses() -> list[str]:
    """
    The IPv4 addresses of this computer in the local networks.

    Returns:
        The addresses of all network interfaces that are up and running, without loopback and link-local addresses,
        sorted.
    """
    flags = QtNetwork.QNetworkInterface.InterfaceFlag
    addresses = set()
    for interface in QtNetwork.QNetworkInterface.allInterfaces():
        interface_flags = interface.flags()
        if not (interface_flags & flags.IsUp and interface_flags & flags.IsRunning) or interface_flags & flags.IsLoopBack:
            continue
        for entry in interface.addressEntries():
            address = entry.ip()
            if (address.protocol() == QtNetwork.QAbstractSocket.NetworkLayerProtocol.IPv4Protocol
                    and not address.isLoopback() and not address.isLinkLocal()):
                addresses.add(address.toString())
    return sorted(addresses)


def request_public_address(network_access: QtNetwork.QNetworkAccessManager, service_url: str,
                           timeout: int) -> QtNetwork.QNetworkReply:
    """
    Asks a service on the internet for the public IP address, without waiting for the answer.

    Args:
        network_access: Sends the request.
        service_url: Service that answers with the public IP address of the asking computer as plain text.
        timeout: Milliseconds to wait for the answer.

    Returns:
        The reply, read the address with public_address() when it is finished.
    """
    request = QtNetwork.QNetworkRequest(QtCore.QUrl(service_url))
    request.setTransferTimeout(timeout)
    return network_access.get(request)


def public_address(reply: QtNetwork.QNetworkReply) -> str | None:
    """
    Reads the public IP address from the answer of the service.

    Args:
        reply: The finished reply of the service.

    Returns:
        The address or None if the request failed or the answer is not an address.
    """
    if reply.error() != QtNetwork.QNetworkReply.NetworkError.NoError:
        logger.warning('public IP address not found: %s', reply.errorString())
        return None
    text = bytes(reply.readAll().data()).decode('ascii', errors='replace').strip()
    try:
        return str(ipaddress.ip_address(text))
    except ValueError:
        logger.warning('public IP address service answered with no address: %.100r', text)
        return None
