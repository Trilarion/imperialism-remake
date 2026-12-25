# Architecture

The folder `source` contains two packages: `lib` with general code and `remake` with the game. `remake`
uses `lib`, but `lib` must never import anything from `remake`. Code is imported with the full name, for
example `from lib.gui import widgets` and `from remake.config import paths`.

Both are divided into packages with one-way dependencies. This page is the contract for them: what each
package contains and what it may import. The test `tests/test/test_package_contract.py` checks the
contract, including imports inside functions. Here and in the test, the packages in `remake` are named
without it: `client.map` is `remake.client.map`.

## Packages

- `lib` (in `source/lib`, all others are in `source/remake`) is general code that knows nothing about
  the game. It could be used by another project.
  - `lib.common` needs neither Qt nor any other package: files, enums, sequences, logging,
    the geometry of a staggered grid and outlines of regions.
  - `lib.net` contains network connections, messages on channels and IP addresses.
  - `lib.gui` contains general elements for user interfaces: layouts, widgets, animations, graphics
    items and views.
- `config` contains what the client and the server know about the installation: the name and version
  of the application, the paths of its files and the user directory.
- `domain` contains the game itself: scenarios and their files, the rules for editing them, the rules
  of the game, orders and what the workers may do. It does not know the network, the user interface
  or where files are installed.
- `protocol` contains what client and server say to each other: the identifiers of channels and
  actions, the contents of the messages and the network client that checks them.
- `server` contains the server process, the running game with its players and the lobby.
  - `server.turn_processing` checks the orders of the nations, calculates the turns and what a nation
    may know about the result. It knows neither players nor the network.
- `client` contains everything the player sees, the scenario editor and the connection to the server.
  The screens receive the running application and the connection as arguments, there is no global
  connection. `client.shell.application` describes what a screen may use of the application, so that
  the screens do not depend on the class that provides it and tests can pass a stand-in.
  - `client.app` is the running client: its start, its window and the switching between the screens.
  - `client.start_screen`, `client.lobby`, `client.game`, `client.editor`, `client.preferences` and
    `client.server_monitor` are the screens and dialogs.
  - `client.map` contains the map and what is on it, shared by the game and the editor.
  - `client.shell` contains what the whole client uses: options, icons, sizes and
    display modes, the connection to the server, dialogs and the soundtrack.
- `start` is the entry point. It starts the server process and the client.

## Allowed imports

- `lib` imports no other package. `lib.common` does not use Qt.
  `lib.net` may import `lib.common` and uses only `QtCore` and `QtNetwork`.
  `lib.gui` may import `lib.common` and use all Qt modules.
- `config` may import `lib.common` and uses only `QtCore`.
- `domain` may import only `lib.common`. It does not use Qt, also not indirectly.
- `protocol` may import `domain`, `lib.common` and `lib.net`.
- `server` may import `protocol`, `domain`, `config`, `lib.common` and `lib.net`. It uses
  only the Qt modules `QtCore` and `QtNetwork`, also indirectly.
- `client` may import `protocol`, `domain`, `config` and `lib`. Inside `client`, the dependencies go
  only down: `client.app`, then the screens, then `client.map`, then `client.shell`. The screens do
  not import each other. Only `client.game` and `client.editor` use the map.
- `start` may import everything.

The client and the server must not import each other. They share only `protocol`, `domain`, `config`
and `lib`.

No packages may depend on each other in a circle, also not a package and its subpackage: `client.game`
opens the screens in `client.game.order_screens`, so these must not import anything from
`client.game`.

## User data location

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

## Changing the contract

Every folder with Python files is a regular package with an `__init__.py`. A new package on the top
level of `remake` or `lib` needs an entry in the test and a description here, in the same change. Changing the direction
of a dependency is an architecture change and needs approval (see [AGENTS.md](../../AGENTS.md)).

Tools, examples and tests are outside the contract and may import everything.
