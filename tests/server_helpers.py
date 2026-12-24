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
Clients without a connection and scenario files for the tests of the server.
"""

import os
import uuid
import zipfile

from PySide6 import QtNetwork

from imperialism_remake.config import paths
from imperialism_remake.domain import scenario_archive
from imperialism_remake.protocol import identifiers
from imperialism_remake.server.server_network_client import ServerNetworkClient

SAVED_GAME = os.path.join(paths.SCENARIO_FOLDER, 'test01.scenario')
#: a scenario without workers
CORE_SCENARIO = os.path.join(paths.CORE_SCENARIO_FOLDER, 'Europe1814.scenario')


class RecordingClient(ServerNetworkClient):
    """
    A server client without a connection that records what is sent to it.
    """

    def __init__(self, is_local: bool = False, name: str = '') -> None:
        super().__init__()
        self.client_id = uuid.uuid4()
        self.is_local = is_local
        self.name = name
        self.sent = []

    def send(self, channel, action, content=None) -> None:
        self.sent.append((action, content))


class FakeSocket(QtNetwork.QTcpSocket):
    """
    An unconnected socket that reports a given peer address.
    """

    def __init__(self, address: str) -> None:
        super().__init__()
        self._address = QtNetwork.QHostAddress(address)

    def peerAddress(self) -> QtNetwork.QHostAddress:
        return self._address


def deliver(client: ServerNetworkClient, channel: identifiers.C, action: identifiers.M, content) -> None:
    """
    Deliver a message of a client to the receivers of the channel.
    """
    client.channels[channel].received.emit(client, channel, action, content)


def corrupt_data(file_name: str) -> None:
    """
    Write a zip archive whose scenario properties cannot be decompressed.
    """
    with zipfile.ZipFile(file_name, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(scenario_archive.SCENARIO_FILE_PROPERTIES, 'x' * 100)
    with open(file_name, 'r+b') as file:
        # the data follows the local file header of 30 bytes and the member name, 0xff is no valid deflate block
        file.seek(30 + len(scenario_archive.SCENARIO_FILE_PROPERTIES))
        file.write(b'\xff')


def tiles_outside_map(file_name: str) -> None:
    """
    Write a scenario with a province tile outside the map.
    """
    archive = scenario_archive.ScenarioArchive.read(SAVED_GAME)
    province = next(province for province in archive.provinces if province.id == archive.nations[0].provinces[0])
    province.tiles.append((0, archive.properties.map_rows))
    archive.write(file_name)


def no_nations(file_name: str) -> None:
    """
    Write a scenario without nations.
    """
    archive = scenario_archive.ScenarioArchive.read(SAVED_GAME)
    archive.nations.clear()
    for province in archive.provinces:
        province.nation = None
    archive.write(file_name)


def no_title(file_name: str) -> None:
    """
    Write a scenario without a title.
    """
    archive = scenario_archive.ScenarioArchive.read(SAVED_GAME)
    archive.properties.title = None
    archive.write(file_name)


def no_descriptions(file_name: str) -> None:
    """
    Write a scenario without a description, whose first nation has no name, color and description.
    """
    archive = scenario_archive.ScenarioArchive.read(SAVED_GAME)
    archive.properties.description = None
    nation = archive.nations[0]
    nation.name = nation.color = nation.description = None
    archive.write(file_name)


def no_capital(file_name: str) -> None:
    """
    Write a scenario whose first nation has no capital.
    """
    archive = scenario_archive.ScenarioArchive.read(SAVED_GAME)
    archive.nations[0].capital_province = None
    archive.write(file_name)


def no_capital_town(file_name: str) -> None:
    """
    Write a scenario whose first nation has a capital without a town.
    """
    archive = scenario_archive.ScenarioArchive.read(SAVED_GAME)
    capital = next(province for province in archive.provinces if province.id == archive.nations[0].capital_province)
    capital.town_location = None
    archive.write(file_name)


def no_rules(file_name: str) -> None:
    """
    Write a scenario that does not name its rules.
    """
    archive = scenario_archive.ScenarioArchive.read(SAVED_GAME)
    archive.properties.rules = None
    archive.write(file_name)
