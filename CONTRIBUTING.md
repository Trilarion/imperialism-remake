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

- `source` holds the game and its assets.
- `documentation` holds the design documents (start with the
  [overview](documentation/design/overview.md)) and the user manual.
- `tests` holds the test suite, `examples` small demonstrations, `prototypes` experiments and
  `tools` helper scripts for creating content files.

## Development

- Follow the [code and documentation style](documentation/design/style.md).
- Use Python 3.11 or newer. Dependencies are declared in `pyproject.toml`.
- Start the game with `source/imperialism_remake/start.py`. Add `--debug` for more console output.
  Logs and settings are stored in an "Imperialism Remake" folder in your user configuration
  location (`%LOCALAPPDATA%` on Windows, `~/.config` on Linux). Data from the former
  "Imperialism Remake User Data" folder is copied there at the first start.
- Run the tests with `python -m pytest` before submitting changes. They never touch your real
  settings or saved data.
- Update the user manual (`documentation/manual`) together with any user-visible change.

## License

The project is licensed under the GNU General Public License, version 3 or later. See
[LICENSE](LICENSE) and the `licenses.info` files next to the artwork.

Every Python file starts with the license header described in the
[Python style guide](documentation/design/style.md#license-header).
