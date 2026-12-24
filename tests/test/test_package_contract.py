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
Tests that the packages import each other and Qt only as described in docs/design/architecture.md.
"""

import ast
import pathlib
import subprocess
import sys

SOURCE_FOLDER = pathlib.Path(__file__).resolve().parents[2] / 'source'
ROOT_PACKAGE = 'imperialism_remake'
PACKAGE_FOLDER = SOURCE_FOLDER / ROOT_PACKAGE

#: every package with the packages it may import, including their subpackages; a module belongs to the longest
#: matching entry, imports inside an entry are always allowed
ALLOWED_IMPORTS: dict[str, set[str]] = {
    'lib': set(),
    'lib.common': set(),
    'lib.net': {'lib.common'},
    'lib.gui': {'lib.common'},
    'config': {'lib.common'},
    'base': {'lib'},
    'server': {'base', 'config', 'lib'},
    'client': {'base', 'client.shell', 'config', 'lib'},
    'client.shell': {'config', 'lib'},
    'start': {'client', 'config', 'lib', 'server'},
}

#: every package that may use only some of the PySide6 modules, the others may use all of them
ALLOWED_QT_MODULES: dict[str, set[str]] = {
    'lib.common': set(),
    'lib.net': {'QtCore', 'QtNetwork'},
    'config': {'QtCore'},
    'server': {'QtCore', 'QtNetwork'},
}

#: imports that still break the contract; remove entries when they are fixed, never add new ones
KNOWN_VIOLATIONS: set[tuple[str, str]] = {
    ('client.client.client', 'server.messages'),
    ('client.client.client', 'server.server_network_client'),
    ('client.client.client_network_connection', 'server.messages'),
    ('client.client.client_network_connection', 'server.models.turn_planned'),
    ('client.common.info_panel', 'server.models.prospector_resource_state'),
    ('client.common.info_panel', 'server.models.terrain_resource_type'),
    ('client.common.info_panel', 'server.models.terrain_type'),
    ('client.common.main_map', 'server.models.prospector_resource_state'),
    ('client.editor.add_workforce_widget', 'server.models.workforce_action'),
    ('client.editor.add_workforce_widget', 'server.models.workforce_type'),
    ('client.editor.change_terrain_resource_widget', 'server.models.terrain_resource_type'),
    ('client.editor.change_terrain_resource_widget', 'server.models.terrain_type'),
    ('client.editor.editor_mainmap', 'server.models.terrain_resource_type'),
    ('client.editor.editor_mainmap', 'server.models.terrain_type'),
    ('client.editor.editor_scenario', 'server.models.scenario_archive'),
    ('client.editor.editor_scenario', 'server.models.server_scenario_base'),
    ('client.editor.editor_scenario', 'server.server_scenario'),
    ('client.editor.editor_screen', 'server.models.workforce'),
    ('client.editor.editor_screen', 'server.models.workforce_action'),
    ('client.editor.editor_screen', 'server.models.workforce_type'),
    ('client.editor.editor_screen', 'server.server_scenario'),
    ('client.editor.editor_screen', 'server.workforce.workforce_factory'),
    ('client.game.game_main_screen', 'server.models.turn_result'),
    ('client.game.game_main_screen', 'server.workforce.workforce_factory'),
    ('client.game.game_scenario', 'server.server_scenario'),
    ('client.game.game_selected_object', 'server.models.workforce_action'),
    ('client.game.turn_manager', 'server.models.turn_planned'),
    ('client.game.turn_manager', 'server.models.turn_result'),
    ('client.game.turn_manager', 'server.server_network_client'),
    ('client.graphics.mappers.workforce_to_action_cursor_mapper', 'server.models.workforce_action'),
    ('client.graphics.mappers.workforce_to_pixmap_mapper', 'server.models.workforce_action'),
    ('client.lobby.game_lobby_widget', 'server.messages'),
    ('client.lobby.single_player_scenario_preview', 'server.messages'),
    ('client.lobby.single_player_scenario_title_selection', 'server.messages'),
    ('client.workforce.workforce_animated_widget', 'server.models.workforce_action'),
    ('client.workforce.workforce_animated_widget', 'server.workforce.workforce_common'),
}


def _modules() -> dict[str, pathlib.Path]:
    """
    Find all modules of the application.

    Returns:
        The files by module name relative to the root package; a package has the name of its folder.
    """
    modules = {}
    for path in sorted(PACKAGE_FOLDER.rglob('*.py')):
        parts = path.relative_to(PACKAGE_FOLDER).with_suffix('').parts
        if parts[-1] == '__init__':
            parts = parts[:-1]
        modules['.'.join(parts)] = path
    return modules


def _imported_names(path: pathlib.Path) -> set[str]:
    """
    Collect everything a file imports, also inside functions.

    Args:
        path: Python file to read.

    Returns:
        Full dotted names, for `from a import b` this is `a.b`.
    """
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, '{} has a relative import'.format(path)
            names.update('{}.{}'.format(node.module, alias.name) for alias in node.names)
    return names


def _imported_modules(path: pathlib.Path, modules: dict[str, pathlib.Path]) -> set[str]:
    """
    Collect the modules of the application that a file imports.

    Args:
        path: Python file to read.
        modules: All modules of the application.

    Returns:
        Module names relative to the root package.
    """
    imported = set()
    for name in _imported_names(path):
        if name.split('.')[0] != ROOT_PACKAGE:
            continue
        name = name.removeprefix(ROOT_PACKAGE).removeprefix('.')
        # the last part may be a member of the module
        imported.add(name if name in modules else name.rpartition('.')[0])
    return imported


def _entry(module: str, entries) -> str | None:
    """
    Find the longest entry that is the module itself or one of the packages containing it.

    Args:
        module: Module name relative to the root package.
        entries: Names of packages or modules.

    Returns:
        The entry or None if there is none.
    """
    parts = module.split('.')
    for length in range(len(parts), 0, -1):
        name = '.'.join(parts[:length])
        if name in entries:
            return name
    return None


def test_every_module_belongs_to_the_contract() -> None:
    """
    Ensure new packages get a rule and rules do not outlive their package.
    """
    modules = _modules()
    assert 'start' in modules
    assert {_entry(module, ALLOWED_IMPORTS) for module in modules if module} == set(ALLOWED_IMPORTS)


def test_packages_import_only_what_they_may() -> None:
    """
    Ensure there are no imports against the contract, except the known ones, and that the known ones still exist.
    """
    modules = _modules()
    violations = set()
    for module, path in modules.items():
        package = _entry(module, ALLOWED_IMPORTS)
        for imported in _imported_modules(path, modules):
            if (_entry(imported, ALLOWED_IMPORTS) != package
                    and _entry(imported, ALLOWED_IMPORTS[package]) is None):
                violations.add((module, imported))

    new = sorted(violations - KNOWN_VIOLATIONS)
    assert not new, 'imports against the contract in docs/design/architecture.md: {}'.format(new)
    fixed = sorted(KNOWN_VIOLATIONS - violations)
    assert not fixed, 'remove from the known violations: {}'.format(fixed)


def test_packages_use_only_their_qt_modules() -> None:
    """
    Ensure packages without a user interface do not import modules for it.
    """
    violations = []
    for module, path in _modules().items():
        package = _entry(module, ALLOWED_QT_MODULES)
        if package is None:
            continue
        for name in _imported_names(path):
            parts = name.split('.')
            if parts[0] == 'PySide6' and parts[1] not in ALLOWED_QT_MODULES[package]:
                violations.append((module, name))
    assert not violations


def test_every_package_has_an_init_file() -> None:
    """
    Ensure every folder with Python files is a regular package.
    """
    folders = {path.parent for path in PACKAGE_FOLDER.rglob('*.py')}
    missing = sorted(str(folder.relative_to(PACKAGE_FOLDER)) for folder in folders
                     if not (folder / '__init__.py').is_file())
    assert not missing


def _loaded_qt_modules(module: str) -> set[str]:
    """
    Import a module in a new process and look which PySide6 modules this loads, also indirectly.

    Args:
        module: Module name relative to the root package.

    Returns:
        Names of the loaded Qt modules, for example `QtCore`.
    """
    code = 'import sys; sys.path.insert(0, sys.argv[1]); import {}.{}; print(*sys.modules)'.format(ROOT_PACKAGE, module)
    result = subprocess.run([sys.executable, '-c', code, str(SOURCE_FOLDER)], capture_output=True, text=True, check=True)
    return {name.split('.')[1] for name in result.stdout.split() if name.startswith('PySide6.Qt')}


def test_server_process_loads_no_user_interface() -> None:
    """
    Ensure the server runs without the Qt modules for user interfaces.
    """
    assert _loaded_qt_modules('server.server_process') == {'QtCore', 'QtNetwork'}
