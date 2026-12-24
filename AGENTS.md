# Agent guidelines

## Project context

Use the project-specific conventions and architecture documented below and in `docs/development`.
`docs/specification` describes the intended game and `docs/proposals` collects what is not decided
yet; [the index](docs/README.md) lists all documents.

## Implementation scope

Keep changes narrowly scoped, follow local patterns, and preserve established
behavior and public API compatibility.

## General Style & Conventions

See [General Style](docs/development/style.md) for:
- Naming conventions (PascalCase, snake_case, UPPER_SNAKE_CASE)
- Docstring and comment standards
- Import organization
- Type hints and code quality tools
- Project layout and practices

## Architecture changes

Before changing a public API, package boundary, dependency direction, resource
location, or entry point, map affected imports and runtime behavior. Present
viable options, compatibility impact, and a recommendation, then obtain explicit
user approval for the selected approach. Update the relevant documentation in
the same operation as the architecture change.

## User Manual

`docs/manual` holds the user-facing manual (Sphinx with MyST Markdown, default Sphinx
settings). It covers every feature of the current application from the user's perspective;
internal workings are out of scope and belong in `docs/development`. Update the manual in the
same operation as any user-visible change. `docs/manual/build.py` rebuilds it into
`source/remake/data/manual` (generated, not version-controlled).

## Specification

The pages in `docs/specification` have a status line below their title that says what is
implemented. Update it in the same change that implements or removes specified behavior.

## Dependency Policy

Prefer suitable Python standard-library features. When a third-party library is needed, prefer a
limited set of popular, well-known libraries. Propose every new dependency for explicit user
approval before adding it, explaining why it is needed, the alternatives considered, and what it
replaces. Declare dependencies only in `pyproject.toml`.

## Artwork Licenses

Never add artwork (images, icons, sounds, music, fonts) without its license information in the
matching `licenses.info`, in the same change. The license must allow redistribution, modification
and distribution with the GPL-licensed game for any purpose, including commercial use; artwork of
unknown origin, or under non-commercial, no-derivatives or personal-use-only terms, must not be
added. Draw a placeholder instead. Details and the list of license files are in
[Artwork and Licenses](docs/development/artwork.md).

## Text Encoding

Generated text and documentation must preserve intended Unicode characters as UTF-8. Avoid mojibake
(for example, `â†’` instead of `→`); periodically check generated or edited text for suspicious
sequences and correct them at the source.

## Python environment

Use only the absolute path of the Python executable selected for the active VS
Code workspace for Python commands, tests, linting, diagnostics, compilation,
and application launch. Do not use bare `python` or `pytest`, fall back to a
system or global interpreter, install packages, or create or modify Python
environments. If the selected executable is unavailable or packages are
missing, stop and report that limitation.

## Testing

All tests are in the `tests/` directory and run with **pytest** through the active workspace Python
executable. Replace `<active-workspace-python>` below with that executable's path:

```bash
<active-workspace-python> -m pytest              # Run all tests
<active-workspace-python> -m pytest tests/test/  # Run specific test module
<active-workspace-python> -m pytest -v           # Verbose output
<active-workspace-python> -m pytest -k <pattern> # Run tests matching pattern
```

pytest settings live in `[tool.pytest.ini_options]` in `pyproject.toml`, which puts `source` on the
import path. Qt-dependent tests already exist (for example `tests/test/test_lib_qt_graphics.py`
and `tests/test/test_client_audio.py`); pytest-qt is part of the `test` extra, so new Qt tests
should use its `qapp` and `qtbot` fixtures. Prefer focused test modules when changing code.

Tests run offscreen: `tests/conftest.py` sets `QT_QPA_PLATFORM` to `offscreen` unless it is already set. To see the
windows, set it to the platform of the system before running pytest (`windows`, `xcb` or `cocoa`). Fonts, focus,
native dialogs and screen sizes can differ offscreen, so check changes that depend on them onscreen too.

Tests must never change the user's real configuration or application data. The autouse fixture in
`tests/conftest.py` redirects the user directory to a temporary folder for every test.
