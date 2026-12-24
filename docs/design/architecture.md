# Architecture

The code in `source/imperialism_remake` is divided into packages with one-way dependencies. This
page is the contract for them: what each package contains and what it may import. The test
`tests/test/test_package_contract.py` checks the contract, including imports inside functions.

## Packages

- `lib` is general code that knows nothing about the game. It could be used by another project.
  - `lib.common` needs neither Qt nor any other package: files, enums, sequences, logging,
    the geometry of a staggered grid and outlines of regions.
  - `lib.net` contains network connections, messages on channels and IP addresses.
  - `lib.gui` contains general elements for user interfaces: layouts, widgets, animations, graphics
    items and views.
- `config` contains what the client and the server know about the installation: the name and version
  of the application, the paths of its files and the user directory.
- `domain` contains the game itself: scenarios and their files, rules, orders and what the workers may
  do. It does not know the network, the user interface or where files are installed.
- `base` contains network identifiers and the message envelope shared by client and server.
- `server` contains the server process, the running game and the processing of turns.
- `client` contains everything the player sees, the scenario editor and the connection to the server.
  - `client.shell` contains what the whole client uses: options, icons, sizes and display modes.
- `start` is the entry point. It starts the server process and the client.

## Allowed imports

- `lib` imports no other package. `lib.common` does not use Qt.
  `lib.net` may import `lib.common` and uses only `QtCore` and `QtNetwork`.
  `lib.gui` may import `lib.common` and use all Qt modules.
- `config` may import `lib.common` and uses only `QtCore`.
- `domain` may import only `lib.common`. It does not use Qt, also not indirectly.
- `base` may import `lib`.
- `server` may import `domain`, `base`, `config` and `lib`. It uses only the Qt modules `QtCore` and `QtNetwork`, also
  indirectly.
- `client` may import `domain`, `base`, `config` and `lib`. `client.shell` may import only `config` and `lib`.
- `start` may import everything.

The client and the server must not import each other. The imports that still break this rule are
listed as known violations in the test. New ones must not be added, and fixed ones have to be
removed from the list.

## Changing the contract

Every folder with Python files is a regular package with an `__init__.py`. A new package on the top
level needs an entry in the test and a description here, in the same change. Changing the direction
of a dependency is an architecture change and needs approval (see [AGENTS.md](../../AGENTS.md)).

Tools, examples and tests are outside the contract and may import everything.
