# Design Documentation Overview

This directory contains the internal design of Imperialism Remake. It describes the project's
conventions, the intended game systems, open design questions, and selected implementation
architecture. The documents are aimed at contributors and maintainers; the user-facing controls and
workflows belong in [the user manual](../manual/).

## Project-wide guidance

- [Code and Documentation Style](style.md) defines repository documentation and Python conventions,
  including headings, wrapping, imports, docstrings, project organization, tests, and type checking.
- [Architecture](architecture.md) is the contract for the packages: what each contains and which
  other packages it may import.
- [Artwork and Licenses](artwork.md) states which licenses new artwork must have, how to record
  its source and license, and lists the license files of the game and the prototypes.
- [Open Questions](open_questions.md) collects things we want in the future but have not planned
  yet, such as proper road graphics, with their current state and open questions.
- [PySide6 bugs](pyside6_bugs.md) are bug reports for the PySide6 team about crashes: signals
  connected to lambdas that hold a parent object, and exceptions raised by C code in Python
  overrides of virtual methods, with examples and the workarounds used here.

## Development documentation

The [development](development/) section records coding practice and implementation directions.

- [Coding](development/01-coding.md) lists contribution conventions, review and testing
  expectations,
  module headers (by reference to the style guide), task-driven development, and library preferences. It also contains one
  platform-specific Qt warning.
- [Algorithms](development/02-algorithms.md) is a short list of implementation areas that need
  further algorithm design, including procedural map graphics, transport connections, trade,
  battles,
  and AI.
- [Scenario](development/03-scenario.md) describes server-side and client-side scenario concepts,
  scenario editing, editable scenario parameters, and stored scenario/save-file behavior. Scenario
  data is stored as zipped JSON files validated with Pydantic models, with integrity handling for
  referenced sub-files envisioned.
- [Network](development/04-network.md) proposes a thin-client TCP architecture. The server owns game
  mechanics, while clients exchange JSON messages validated with Pydantic models over connections
  that must support disconnection and reconnection.
- [State](development/state.md) summarizes the prototype functionality at version 0.2.2, including
  the start screen, preferences, editor, lobby, client-server communication, and partial scenario
  support.
  It is historical implementation state rather than a specification of future behavior.

## Game definition

The [definition](definition/) section describes the intended game and is ordered to follow the main
parts of the design. Several pages contain explicit TODOs or unresolved options;
[Ideas](definition/15-ideas.md) is a broader, unincorporated proposal list rather than an approved
feature specification.

### Project scope

- [Introduction](definition/01-introduction.md) explains the game's industrialization and expansion
  loop, diplomatic and military conflicts, strategic trade-offs, remake philosophy, and programming
  philosophy, and availability goals.
- [Setting](definition/02-setting.md) establishes turns, the 1814 to 1914 time frame, great and
  minor
  nations, the staggered map, basic terrain types, and military and diplomatic victory conditions.
- [Glossary and TODO list](definition/16-glossary.md) defines common domain abbreviations and
  reserves
  a place for the project's open TODO list.

### Economy and production

- [Economy](definition/03-economy.md) covers provincial demand, consumer goods, dynamic prices,
  simultaneous trade rounds, trade capacity and subventions, account limits, and the national
  balance
  sheet.
- [Infrastructure](definition/04-infrastructure.md) defines resource deposits, development levels,
  transport catchment areas, depots, lighthouses, river and capital ports, rail connections, and
  maintenance costs.
- [Industry](definition/05-industry.md) covers resource and transport construction, destruction,
  construction queues, production conversion chains, worker skill levels, soldier reserves, and
  factory capacities and labor requirements.
- [Research](definition/07-research.md) describes technology projects, prerequisites, costs,
  research
  capacity, categories, mineral exploration, and candidate military, economic, diplomatic, naval,
  resource, and land-unit technologies.
- [Statistics](definition/11-statistics.md) proposes empire-wide and opponent-facing statistics that
  expose useful historical and strategic information without revealing every absolute value.

### Diplomacy and artificial intelligence

- [Diplomacy](definition/06-diplomacy.md) specifies relations and states such as war, peace, trade
  missions, embassies, non-aggression pacts, and alliances. It also discusses diplomatic actions,
  feedback, goals, influence, propaganda, and peaceful integration or assimilation of minor nations.
- [Artificial Intelligence](definition/12-ai.md) sets difficulty, response, personality, goal,
  military,
  and minor-nation requirements. It also proposes goal-driven parameterization and rapid feedback
  through AI-versus-AI testing.
- [Multiplayer](definition/13-multiplayer.md) contains initial requirements for soft turn clocks and
  slow, possibly asynchronous play, including the remaining issue of tactical battle pacing.

### Military and combat

- [Military](definition/08-military.md) defines the role of armies and navies, land-unit types and
  properties, production and refilling, railroad-related movement, sea zones, naval missions,
  merchant and warship classes, and unresolved balance details.
- [Combat](definition/09-combat.md) specifies the province battlefield, battle turn limits, victory
  conditions, damage calculations, manual and automated battle options, and tactical movement,
  responsive fire, entrenchment, terrain, and encirclement bonuses.

### Scenario and presentation

- [Scenarios](definition/10-scenarios.md) provides an initial Europe 1814 setup, including its great
  powers and minor nations.
- [User interface](definition/14-ui.md) describes the full-screen conventions, start and game-map
  screens, expected resolution and graphics, dialogs, transport controls, sound effects, clock,
  mouse
  cursors, save previews, and screenshots.
- [Ideas](definition/15-ideas.md) collects unincorporated proposals for game mechanics and
  presentation,
  including historical flavor, unit specialization, diplomacy, social and cultural systems,
  multiplayer, modability, naval actions, and many unresolved military and economic options.
