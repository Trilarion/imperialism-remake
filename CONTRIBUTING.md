## Introduction

Thank you for considering contributing to the [Imperialism Remake](http://remake.twelvepm.de/) project!

Volunteers are always welcome. There are plenty of chances to take part in coding,
graphics design, discussing the game rules or just giving feedback.

Most of these tasks can be discussed in the [community forum](http://remake.twelvepm.de/forum/),
please consider registering there. Alternatively, use the [issue tracker](https://github.com/Trilarion/imperialism-remake/issues)
for inquiries.

## Feedback

For programmers direct interaction with the [source repository](https://github.com/Trilarion/imperialism-remake)
by forking and opening pull requests (please rebase first) is preferred. Please use the
[issue tracker](https://github.com/Trilarion/imperialism-remake/issues) to report problems.
Requests for enhancement should be posted at the issues tracker or in the community forum.

## Getting started (programming)

### Sources

The [source code](https://github.com/Trilarion/imperialism-remake) is on GitHub.

The folder structure is as follows:

- `documentation/design` Internal design documentation in Markdown: game definition, development notes and the
  [code and documentation style](documentation/design/style.md). Start with the
  [overview](documentation/design/overview.md).
- `documentation/manual` The user manual (Sphinx with MyST Markdown). `documentation/manual/build.py` builds it and
  copies the HTML to `source/imperialism_remake/data/manual` (generated, not version-controlled).
- `documentation/spelling` Custom spelling dictionary for the project.
- `examples` Code snippets demonstrating certain aspects of the code base, mirroring the `source` layout. No tests.
- `prototypes` Showcase implementations of larger parts of the game before they are integrated in the code base.
- `source` The code base of the game with game assets (artwork, sound, ..) located at `source/imperialism_remake/data`.
- `tests` The test suite (`tests/test`) and shared pytest configuration (`tests/conftest.py`).
- `tools` Helper scripts for creating content files (scenario rules, soundtrack playlist, start screen map, ..).

#### Using Git

Please use the usual fork and create pull request scheme for suggesting changes to the code. Also see this tutorial
[learngitbranching](https://learngitbranching.js.org/).

### Code style

Follow the [code and documentation style](documentation/design/style.md). New Python modules start with a module
docstring that ends with `Copyright (c) <YEAR> The Imperialism Remake team`.

### Python environment

Install [Python 3.11 or newer](https://www.python.org/downloads/). See also the [Python documentation](https://docs.python.org/3/).

All dependencies are declared in `pyproject.toml`:

- Running: PySide6, Pydantic v2, `ruamel.yaml` and `ipgetter2`.
- Tests: the `test` extra (pytest, pytest-qt).
- Documentation: the `docs` extra (MyST-Parser, which brings Sphinx).

For example, install everything needed for development into your environment with
`python -m pip install ".[test,docs]"`.

#### PySide6

[PySide6](https://pypi.org/project/PySide6/) is a Python binding of the Qt framework and is required for running.

The [Qt for Python documentation](https://doc.qt.io/qtforpython-6/) describes PySide6. The
[Qt 6 class reference](https://doc.qt.io/qt-6/classes.html) documents the underlying Qt framework.

### Start the game

- Run file `source/imperialism_remake/start.py`
- Start with command line parameter `--debug` for (more) output on the console.
- A folder with log files and settings is created under "user folder/Imperialism Remake User Data" where "user folder"
  is the typical user folder of your system (Windows: C:/Users/XXX/, Linux: ~/.config/).

### Tests

From the repository root, run pytest with the Python executable of your environment:

```powershell
python -m pytest
```

The pytest settings in `pyproject.toml` put `source` on the import path, and `tests/conftest.py` redirects the user
folder to a temporary directory so that tests never touch your real settings or saved data. There is currently no
continuous integration; please run the tests locally before submitting changes.

### Documentation

Build the user manual with `python documentation/manual/build.py`. Update the manual together with any user-visible
change.

### Packaging

The game will be packaged with [Nuitka](https://nuitka.net/) only. Packaging instructions will be added later.
