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
Provide start battle prototype functionality.
"""

import PySide6.QtWidgets as QtWidgets

from prototypes.battle.source.battle.battleView import MainBattleWindow
from prototypes.battle.source.battle.land.landArmy import LandArmy
from prototypes.battle.source.battle.land.landBattleView import LandBattleView
from prototypes.battle.source.battle.land.landUnitInBattle import LandUnitInBattle
from prototypes.battle.source.config.config import Config

CONFIG_FILE = 'config.ini'

if __name__ == "__main__":
    app = QtWidgets.QApplication([])

    # load config files
    window_config = Config(CONFIG_FILE)

    # set up a land battle
    nation_uk = window_config.get_nation("uk")
    nation_uk.computer = True
    nation_fr = window_config.get_nation("france")

    unit_militia_default = window_config.get_unit_type('Militia I')
    current_unit = LandUnitInBattle(False, 'Charge', False, 50, 25, 1, unit_militia_default, nation_fr)
    targeted_unit = LandUnitInBattle(False, 'Shoot', False, 75, 50, 1, unit_militia_default, nation_uk)

    defender = LandArmy(False, None, nation_uk)
    attacker = LandArmy(False, None, nation_fr)

    initial_battle_state = dict(auto_combat=False, turn=0,
                                current_unit=current_unit, targetted_unit=targeted_unit,
                                defender=defender, attacker=attacker)

    # start the battle view
    main_window = MainBattleWindow(window_config)
    main_window.ui = LandBattleView(main_window, initial_battle_state, None)
    main_window.ui.setup_ui()
    main_window.show()

    app.exec()
