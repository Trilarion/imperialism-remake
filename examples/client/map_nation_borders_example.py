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
Calculates the contour of nation maps.
"""

import os
import sys

from PySide6 import QtWidgets

if __name__ == '__main__':

    # add source directory to path if needed
    source_directory = os.path.realpath(
        os.path.join(os.path.abspath(os.path.dirname(__file__)), os.path.pardir, os.path.pardir, 'source'))
    if source_directory not in sys.path:
        sys.path.insert(0, source_directory)

    from imperialism_remake.config import paths
    from imperialism_remake.domain import enums
    from imperialism_remake.domain.scenario import ServerScenario
    from imperialism_remake.lib.common import staggered_grid

    # load scenario
    scenario = ServerScenario.from_file(paths.extend(paths.CORE_SCENARIO_FOLDER, 'Europe1814.scenario'), paths.SCENARIO_RULESET_FOLDER)

    # nation map
    columns = scenario[enums.ScenarioProperty.MAP_COLUMNS]
    rows = scenario[enums.ScenarioProperty.MAP_ROWS]
    map = [0] * (columns * rows)
    for nation in scenario.nations():
        provinces = scenario.provinces_of_nation(nation)
        for province in provinces:
            tiles = scenario.province_property(province, 'tiles')
            for column, row in tiles:
                map[row * columns + column] = nation

    # get outlines
    for nation in scenario.nations():
        visited = [False] * (columns * rows)
        for i in range(0, columns * rows):
            column = i % columns
            row = i // columns
            visited[i] = True
            if map[i] == nation:
                for direction in staggered_grid.TileDirections:
                    position = scenario.neighbor_position(column, row, direction)
                    if position is None or map[
                        position[0] + columns * position[1]] != nation:  # outside is automatically seen as border
                        # now that is interesting we are at a border, follow
                        print(position)

    app = QtWidgets.QApplication([])

    scene = QtWidgets.QGraphicsScene()

    view = QtWidgets.QGraphicsView(scene)
    view.resize(300, 240)

    view.show()

    app.exec()
