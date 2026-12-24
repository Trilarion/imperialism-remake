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
Tests that the packages import each other and Qt only as described in docs/development/architecture.md.
"""

import ast
import graphlib
import pathlib
import subprocess
import sys

SOURCE_FOLDER = pathlib.Path(__file__).resolve().parents[2] / 'source'
#: the package with the game; its modules are named relative to it, for example `client.map`
GAME_PACKAGE = 'remake'
#: the package with the general code; its modules have their full names, for example `lib.common`
LIBRARY_PACKAGE = 'lib'

#: every package with the packages it may import, including their subpackages; a module belongs to the longest
#: matching entry, imports inside an entry are always allowed
ALLOWED_IMPORTS: dict[str, set[str]] = {
    'lib': set(),
    'lib.common': set(),
    'lib.net': {'lib.common'},
    'lib.gui': {'lib.common'},
    'config': {'lib.common'},
    'domain': {'lib.common'},
    'protocol': {'domain', 'lib.common', 'lib.net'},
    'server': {'config', 'domain', 'lib.common', 'lib.net', 'protocol', 'server.turn_processing'},
    'server.turn_processing': {'domain', 'lib.common'},
    'client': set(),
    'client.app': {'client.editor', 'client.game', 'client.lobby', 'client.preferences', 'client.server_monitor',
                   'client.shell', 'client.start_screen', 'config', 'lib', 'protocol'},
    'client.editor': {'client.map', 'client.shell', 'config', 'domain', 'lib', 'protocol'},
    'client.game': {'client.map', 'client.shell', 'config', 'domain', 'lib', 'protocol'},
    'client.lobby': {'client.shell', 'config', 'domain', 'lib', 'protocol'},
    'client.preferences': {'client.shell', 'config', 'lib', 'protocol'},
    'client.server_monitor': {'client.shell', 'config', 'lib', 'protocol'},
    'client.start_screen': {'config', 'lib'},
    'client.map': {'client.shell', 'config', 'domain', 'lib'},
    'client.shell': {'config', 'domain', 'lib', 'protocol'},
    'start': {'client.app', 'client.shell', 'config', 'lib', 'server'},
}

#: every package that may use only some of the PySide6 modules, the others may use all of them
ALLOWED_QT_MODULES: dict[str, set[str]] = {
    'lib.common': set(),
    'lib.net': {'QtCore', 'QtNetwork'},
    'config': {'QtCore'},
    'domain': set(),
    'protocol': {'QtCore', 'QtNetwork'},
    'server': {'QtCore', 'QtNetwork'},
}


def _contract_name(name: str) -> str | None:
    """
    Convert a full dotted name to the name used in the contract.

    Args:
        name: Full name of a module or of a member of a module.

    Returns:
        The name without the game package or the full name in the library package, None for all other packages.
    """
    root = name.split('.')[0]
    if root == GAME_PACKAGE:
        return name.removeprefix(GAME_PACKAGE).removeprefix('.')
    return name if root == LIBRARY_PACKAGE else None


def _modules() -> dict[str, pathlib.Path]:
    """
    Find all modules of the application.

    Returns:
        The files by module name as used in the contract; a package has the name of its folder.
    """
    modules = {}
    for package in (GAME_PACKAGE, LIBRARY_PACKAGE):
        for path in sorted((SOURCE_FOLDER / package).rglob('*.py')):
            parts = path.relative_to(SOURCE_FOLDER).with_suffix('').parts
            if parts[-1] == '__init__':
                parts = parts[:-1]
            name = _contract_name('.'.join(parts))
            assert name not in modules, '{} exists in both packages'.format(name)
            modules[name] = path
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
        Module names as used in the contract.
    """
    imported = set()
    for full_name in _imported_names(path):
        name = _contract_name(full_name)
        if name is None:
            continue
        # the last part may be a member of the module
        imported.add(name if name in modules else name.rpartition('.')[0])
    return imported


def _entry(module: str, entries) -> str | None:
    """
    Find the longest entry that is the module itself or one of the packages containing it.

    Args:
        module: Module name as used in the contract.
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


def test_source_contains_only_the_two_packages() -> None:
    """
    Ensure no Python files are outside the packages that the other tests check.
    """
    roots = {path.relative_to(SOURCE_FOLDER).parts[0] for path in SOURCE_FOLDER.rglob('*.py')}
    assert roots == {GAME_PACKAGE, LIBRARY_PACKAGE}


def test_every_module_belongs_to_the_contract() -> None:
    """
    Ensure new packages get a rule and rules do not outlive their package.
    """
    modules = _modules()
    assert 'start' in modules
    assert {_entry(module, ALLOWED_IMPORTS) for module in modules if module} == set(ALLOWED_IMPORTS)


def test_packages_import_only_what_they_may() -> None:
    """
    Ensure there are no imports against the contract.
    """
    modules = _modules()
    violations = set()
    for module, path in modules.items():
        package = _entry(module, ALLOWED_IMPORTS)
        for imported in _imported_modules(path, modules):
            if (_entry(imported, ALLOWED_IMPORTS) != package
                    and _entry(imported, ALLOWED_IMPORTS[package]) is None):
                violations.add((module, imported))

    assert not violations, (
        'imports against the contract in docs/development/architecture.md: {}'.format(sorted(violations)))


def test_packages_have_no_cycles() -> None:
    """
    Ensure no packages depend on each other in a circle, also not a package and its subpackage.
    """
    modules = _modules()

    def package_of(module: str) -> str:
        return module if modules[module].name == '__init__.py' else module.rpartition('.')[0]

    dependencies = {}
    for module, path in modules.items():
        package = package_of(module)
        imported = {package_of(name) for name in _imported_modules(path, modules)}
        dependencies.setdefault(package, set()).update(imported - {package})

    # raises a CycleError that names the packages of a cycle
    graphlib.TopologicalSorter(dependencies).prepare()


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
    folders = {path.parent for path in _modules().values()}
    missing = sorted(str(folder.relative_to(SOURCE_FOLDER)) for folder in folders
                     if not (folder / '__init__.py').is_file())
    assert not missing


def _loaded_qt_modules(module: str) -> set[str]:
    """
    Import a module in a new process and look which PySide6 modules this loads, also indirectly.

    Args:
        module: Module name relative to the game package.

    Returns:
        Names of the loaded Qt modules, for example `QtCore`.
    """
    code = 'import sys; sys.path.insert(0, sys.argv[1]); import {}.{}; print(*sys.modules)'.format(GAME_PACKAGE, module)
    result = subprocess.run([sys.executable, '-c', code, str(SOURCE_FOLDER)], capture_output=True, text=True, check=True)
    return {name.split('.')[1] for name in result.stdout.split() if name.startswith('PySide6.Qt')}


def test_server_process_loads_no_user_interface() -> None:
    """
    Ensure the server runs without the Qt modules for user interfaces.
    """
    assert _loaded_qt_modules('server.server_process') == {'QtCore', 'QtNetwork'}


def test_domain_loads_no_qt() -> None:
    """
    Ensure scenarios, rules and workers can be used without Qt.
    """
    assert not _loaded_qt_modules('domain.scenario')
    assert not _loaded_qt_modules('domain.workers.workforce_factory')


def test_start_file_runs_without_search_path() -> None:
    """
    Ensure the file with the entry point can be run directly, it adds the source folder to the search path itself.
    """
    code = 'import runpy, sys; runpy.run_path(sys.argv[1])'
    start_file = SOURCE_FOLDER / GAME_PACKAGE / 'start.py'
    # isolated mode ignores PYTHONPATH and the current folder
    result = subprocess.run([sys.executable, '-I', '-c', code, str(start_file)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
