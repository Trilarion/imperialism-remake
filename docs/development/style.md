# Code and Documentation Style

This guide collects the code, documentation and development conventions used in this repository.

## Documentation

- Put every document into the folder for its purpose and list it in [the index](../README.md):
  - `docs/specification` describes what the game should be. It contains only decided behavior and no
    names of files or classes. Missing details are marked as TODO. Below its title, every page about
    features has a status line: implemented, partly implemented or not yet implemented, and what is
    missing. It is the only place that mentions the current state. Update it in the same change that
    implements or removes specified behavior.
  - `docs/development` describes how the game is built today and the rules for contributors. It links
    to the specification for the rules of the game.
  - `docs/proposals` collects ideas and open questions. An entry moves out once it is decided.
  - `docs/manual` is the user manual, see below.
- Use descriptive headings to organize documents and keep paragraphs concise.
- Wrap prose at 100 characters where practical. Keep code, URLs and other unbreakable tokens intact.
- Do not use Markdown tables or fixed-width diagrams. Present information in prose or lists instead.
- Mermaid diagrams are allowed when nearby prose explains the relationships or flow they show.
- Use fenced code blocks with a language identifier for commands and code.
- Use relative links for files and directories within the repository.
- The user manual in `docs/manual` is written in Markdown and processed by Sphinx with
  MyST, using default Sphinx settings. It is user-facing: it explains how to use the application
  and leaves internal workings (modules, data model, implementation decisions) to the
  development documents. Address the reader directly, name controls exactly as the UI labels them, and link
  between pages with relative Markdown links to `.md` files.

## Visual design

- Record the source and license of every piece of artwork in [Artwork and Licenses](artwork.md).

## Python

### License header

- The project is licensed under the GNU General Public License, version 3 or later. Every Python
  file tracked in the repository starts with the license header below, before the module
  docstring.
- Use the header text exactly as written, replacing `<YEAR>` with the current year. Do not add
  author names or change the license wording.
- The header is the only copyright notice in a Python file; do not repeat it in docstrings.
- `tests/test/test_license_headers.py` fails when a tracked Python file lacks the header.

```python
# Imperialism remake
# Copyright (c) <YEAR> The Imperialism Remake team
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
```

### General conventions

- Support Python 3.11+ and use type hints where applicable.
- Use `PascalCase` for classes, `snake_case` for functions and variables, and `UPPER_SNAKE_CASE`
  for constants. Prefix private or internal names with `_`.
- Use UTF-8 source files. Do not use shebangs or encoding declarations.
- Use `pathlib` for file paths.
- In `source`, use module logging (`logging.getLogger(__name__)`) rather than `print()` or direct
  writes to `sys.stdout`.
- Keep shared logic importable without side effects, and avoid import cycles between modules.
- Keep game logic and UI concerns separated into their respective packages.

### Imports and dependencies

- Organize imports in standard-library, third-party and local groups.
- Short import aliases are reserved for frequently used tool libraries.
- Use `import pathlib`, `import typing` and `import pydantic`, and qualify their members
  (`pathlib.Path`, `typing.Optional`, `pydantic.BaseModel`).
- For PySide6, import only the modules `QtCore`, `QtGui`, `QtWidgets`, `QtNetwork` and
  `QtWebEngineWidgets` from the package, and qualify their members (for example,
  `QtWidgets.QWidget` and `QtCore.Signal`).
- For project modules, import the module and qualify its members, as with
  `from remake.config import version` and `version.APPLICATION_NAME`. Do not import
  individual names such as `from remake.config.version import APPLICATION_NAME`.
- Prefer absolute imports for clarity. Use `from __future__ import annotations` where needed, and
  use module-qualified imports for typing and libraries as described above.
- Add or change dependencies only as described in the Dependency Policy in
  [AGENTS.md](../../AGENTS.md); dependencies are declared in `pyproject.toml`.

### User data location

- Settings, logs and other user data live in Qt's `QStandardPaths.AppConfigLocation` for the
  application name `version.APPLICATION_NAME`. `user_directory.get_user_directory()`
  (`config/user_directory.py`) is the only place that resolves it; do not build the path elsewhere.
- We deliberately do **not** set an organization name (`QCoreApplication.setOrganizationName`).
  The folder is therefore `%LOCALAPPDATA%/Imperialism Remake` on Windows and
  `~/.config/Imperialism Remake` on Linux, without an extra organization folder. Setting an
  organization name later would move the folder and requires a new migration.
- At start, `user_directory.migrate_legacy_user_directory()` copies the folder of earlier versions
  (`%USERPROFILE%/Imperialism Remake User Data` on Windows, `~/.config/imperialism_remake` on Linux)
  to the new location if the new folder does not exist yet. The old folder is left untouched.

### Strings, docstrings and comments

- Use single quotes for strings and f-strings. Use triple double quotes (`"""`) for docstrings.
- Put the opening and closing docstring delimiters on their own lines.
- Start every Python module with a docstring describing its purpose, placed after the license
  header. Do not include author, maintainer or copyright information. Write the description
  directly between the delimiters, without blank lines before or after it.
- Give every function and method a comprehensive docstring describing its purpose, parameters,
  return value, and notable assumptions or side effects. Document potential exceptions where
  relevant. Use Google-style `Args:`, `Returns:` and `Raises:` sections as applicable.
- Describe classes and modules with docstrings that explain their purpose and key assumptions.
- Explain non-obvious logic and decisions in comments with enough detail to clarify them; avoid
  comments that merely restate code or narrate routine steps.
- Start inline comments with a lowercase letter unless the first word is a proper noun or acronym.
  Use American English spelling and wording in comments, docstrings and identifiers.
- Do not use repeated-symbol separator lines or enumerated step comments. Add `# TODO` comments for
  known limitations or future improvements.

### Entry points

- In tools and scripts (`tools/`, `examples/`, `prototypes/`), do not use `argparse` or another
  CLI argument-parsing library. Configure runs with plain variables declared directly above the
  `run` method or equivalent entry point, with a short comment above each explaining its purpose.
- The application entry point (`source/remake/start.py`) is exempt and may parse
  command-line options such as `--debug`.

## Project organization and quality

- Organize each feature or domain in its own package or subpackage.
- Keep examples and snippets in `examples/`, mirroring the `source/` layout; they sit outside the
  first-party package contract.
- Store JSON-based application settings in their configuration files.
- Name test files `test_*.py`, test classes `Test*` and test functions `test_*`.
- Keep tests under `tests/test/`, organized by package and domain.
- pytest is configured in `[tool.pytest.ini_options]` in `pyproject.toml` (with `source` on the
  import path); shared fixtures live in `tests/conftest.py`.
- Run tests through the active workspace Python executable, for example:

  ```powershell
  <active-workspace-python> -m pytest tests/test/
  ```

- Pyright is configured in `[tool.pyright]` in `pyproject.toml`; type checking is currently
  configured in basic mode for `source`, `tests`, and `tools`. The configuration excludes
  `docs/`, `build/`, and `dist/`. Enable a stricter mode when working on a typed slice.

## Example file structure

```python
# Imperialism remake
# Copyright (c) <YEAR> The Imperialism Remake team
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
Brief description of module purpose and key functionality.
"""

from __future__ import annotations

import pathlib

from remake.config import paths


class MyClass:
    """
    Describe the class purpose and key assumptions.
    """

    def __init__(self, param: str) -> None:
        """
        Initialize the instance.

        Args:
            param: Value stored for later use.
        """
        self.param = param

    def public_method(self) -> None:
        """
        Describe what this method does.
        """
        pass

    def _private_method(self) -> None:
        """
        Describe the internal method.
        """
        pass
```
