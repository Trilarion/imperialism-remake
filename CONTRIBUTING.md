# Contributing

Thank you for considering contributing to the [Imperialism Remake](http://remake.twelvepm.de/)
project! Volunteers are welcome for coding, graphics, discussing the game rules or just giving
feedback.

## Getting in touch

- Discuss ideas in the [community forum](http://remake.twelvepm.de/forum/).
- Report problems and request enhancements in the
  [issue tracker](https://github.com/Trilarion/imperialism-remake/issues).
- Programmers: fork the [repository](https://github.com/Trilarion/imperialism-remake), rebase on
  the current `master` and open a pull request.

## Repository overview

- `source` holds the game and its assets (`remake`) and general code used by it (`lib`).
- `docs` holds the specification of the game, the development documents, proposals (start with the
  [index](docs/README.md)) and the user manual.
- `tests` holds the test suite, `examples` small demonstrations, `prototypes` experiments and
  `tools` helper scripts for creating content files.

## Development

- The top priority is to get the game running; minor tasks come later. Prefer short tasks.
- Every significant change is reviewed by another team member, who might modify it further.
- Keep solutions simple and clear. Do not sacrifice clarity for a fast hack: code that cannot be
  explained well, or that needs cumbersome modifications elsewhere, should be redesigned.
- Prefer mature, well-supported libraries of reasonable size to own code. New dependencies need
  approval, see the Dependency Policy in [AGENTS.md](AGENTS.md).
- Write tests for all major parts.
- Follow the [code and documentation style](docs/development/style.md).
- Use Python 3.11 or newer. Dependencies are declared in `pyproject.toml`.
- Start the game with `source/remake/start.py`. Without options only errors are printed
  on the console; add `--debug` to log debug messages too and to print the whole log on the console.
  Logs and settings are stored in an "Imperialism Remake" folder in your user configuration
  location (`%LOCALAPPDATA%` on Windows, `~/.config` on Linux). Data from the former
  "Imperialism Remake User Data" folder is copied there at the first start.
- Run the tests with `python -m pytest` before submitting changes. They never touch your real
  settings or saved data.
- Update the user manual (`docs/manual`) together with any user-visible change.

## License

The project is licensed under the GNU General Public License, version 3 or later. See
[LICENSE](LICENSE) and the `licenses.info` files next to the artwork.

Every Python file starts with the license header described in the
[Python style guide](docs/development/style.md#license-header).

New artwork (images, icons, sounds, music, fonts) is only accepted together with its source,
creator and license in the matching `licenses.info`. The license must allow anyone to redistribute
and modify the artwork and to distribute it with the game for any purpose, including commercially,
so non-commercial, no-derivatives and personal-use-only licenses do not work. See
[Artwork and Licenses](docs/development/artwork.md) for details.
