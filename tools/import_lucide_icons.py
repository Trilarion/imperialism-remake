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
Imports the user interface icons from a Lucide release (https://lucide.dev) into the user interface graphics folder.

Usage: import_lucide_icons.py <lucide icons folder> <lucide LICENSE file>

The icons folder is the "icons" folder of the release archive lucide-icons-<version>.zip
(https://github.com/lucide-icons/lucide/releases), the license file is LICENSE of the same release.
Qt does not take the outline color "currentColor" from the widget, so it is replaced by a fixed color.
"""

import pathlib
import sys

# color of the outlines of all icons
ICON_COLOR = '#1a1a1a'

# name of the icon in the game (icon.<name>.svg) -> name of the icon in Lucide
ICONS = {
    'add': 'plus',
    'back_to_startscreen': 'log-out',
    'backward': 'arrow-left',
    'close': 'x',
    'confirm': 'check',
    'delete': 'trash',
    'diplomacy.button': 'handshake',
    'editor.change_terrain': 'mountain-snow',
    'editor.change_terrain_resource': 'gem',
    'editor.general': 'sliders-horizontal',
    'editor.nation_info': 'flag',
    'editor.nations': 'flag',
    'editor.province_info': 'map-pin',
    'editor.provinces': 'map',
    'end_turn': 'hourglass',
    'forward': 'arrow-right',
    'help': 'circle-question-mark',
    'home': 'house',
    'industry.button': 'factory',
    'lobby.multiplayer-game': 'users',
    'lobby.network': 'globe',
    'lobby.single.load': 'folder-open',
    'lobby.single.new': 'play',
    'market.button': 'store',
    'mini.geographical': 'mountain',
    'mini.political': 'flag',
    'order_screen.diplomacy': 'handshake',
    'order_screen.industry': 'factory',
    'order_screen.market': 'store',
    'order_screen.transport': 'train-front',
    'preferences.general': 'settings',
    'preferences.graphics': 'monitor',
    'preferences.music': 'eighth-notes',
    'preferences.network': 'network',
    'preferences.reset': 'rotate-ccw',
    'scenario.load': 'folder-open',
    'scenario.new': 'file-plus',
    'scenario.save': 'save',
    'transport.button': 'train-front',
    'unit.disband': 'user-x',
    'unit.done': 'check',
    'unit.next': 'skip-forward',
    'unit.sleep': 'moon',
}

if __name__ == '__main__':

    if len(sys.argv) != 3:
        sys.exit('Usage: import_lucide_icons.py <lucide icons folder> <lucide LICENSE file>')
    lucide_folder = pathlib.Path(sys.argv[1])
    license_file = pathlib.Path(sys.argv[2])

    # add source directory to path if needed
    source_directory = (pathlib.Path(__file__).resolve().parent.parent / 'source').as_posix()
    if source_directory not in sys.path:
        sys.path.insert(0, source_directory)

    from imperialism_remake.base import constants

    ui_folder = pathlib.Path(constants.GRAPHICS_UI_FOLDER)

    # check all before writing anything
    missing = sorted({name for name in ICONS.values() if not (lucide_folder / f'{name}.svg').is_file()})
    if missing:
        sys.exit('Not in this Lucide release: {}'.format(', '.join(missing)))
    if not license_file.is_file():
        sys.exit(f'License file not found: {license_file}')

    for game_name, lucide_name in ICONS.items():
        text = (lucide_folder / f'{lucide_name}.svg').read_text(encoding='utf-8')
        if 'currentColor' not in text:
            sys.exit(f'{lucide_name}.svg does not use currentColor')
        target = ui_folder / f'icon.{game_name}.svg'
        target.write_text(text.replace('currentColor', ICON_COLOR), encoding='utf-8', newline='\n')
        print(f'{lucide_name}.svg -> {target.name}')

    (ui_folder / 'Lucide-LICENSE.txt').write_text(license_file.read_text(encoding='utf-8'), encoding='utf-8',
                                                  newline='\n')
