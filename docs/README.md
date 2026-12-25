# Documentation

The documents are sorted by the question they answer:

- [specification](specification/): what the game should be. A status line on each page about features
  says what is implemented.
- [development](development/): how the game is built today, and the rules for contributors.
- [proposals](proposals/): ideas and open questions, nothing in there is decided.
- [manual](manual/): how to use the application, for players.

Some documents still mix these purposes and will be split.

## Specification

- [Introduction](specification/introduction.md): the idea of the game and the philosophy of the remake
- [Setting](specification/setting.md): turns, nations, map, terrain and victory conditions
- [Economy](specification/economy.md): demand, prices, trade and the balance sheet
- [Infrastructure](specification/infrastructure.md): resources and their transport
- [Industry](specification/industry.md): construction, production, workers and factories
- [Workers](specification/workers.md): the specialists that develop the land
- [Diplomacy](specification/diplomacy.md): relations, treaties and the role of minor nations
- [Research](specification/research.md): technologies, their costs and requirements
- [Military](specification/military.md): land units, navy and sea zones
- [Combat](specification/combat.md): battles on land
- [Scenarios](specification/scenarios.md): the contents and rules of scenarios, and the included ones
- [Statistics](specification/statistics.md): what players learn about their own and other nations
- [Artificial Intelligence](specification/ai.md): requirements for computer players
- [Multiplayer](specification/multiplayer.md): requirements for games with several players
- [User interface](specification/ui.md): screens, graphics conventions and sounds
- [Glossary](specification/glossary.md): abbreviations used in the specification

## Development

- [Code and Documentation Style](development/style.md): conventions for code, documents and tests
- [Coding](development/coding.md): how we work together
- [Architecture](development/architecture.md): the packages and what they may import
- [Scenario Files](development/scenario_files.md): scenarios, saved games and rulesets
- [Network](development/network.md): messages and the server
- [Turns](development/turns.md): collecting the orders and calculating a turn
- [Artwork and Licenses](development/artwork.md): rules for new artwork and the license files
- [PySide6 bugs](development/pyside6_bugs.md): crashes in PySide6 and the workarounds used here

## Proposals

- [Ideas](proposals/ideas.md): ideas for the rules of the game
- [Graphics](proposals/graphics.md): roads, rivers, terrain, borders and the tile grid on the map
- [Technical Topics](proposals/technical.md): algorithms and technical features that are not designed yet
