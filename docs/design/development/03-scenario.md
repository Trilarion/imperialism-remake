# Scenario

# Introduction

# Server Scenario

# Scenario Editor

Scenarios can be edited completely with the scenario editor. Game rules are soft coded. Game logic must of course be somewhat hard coded but we try to allow as much freedom as possible.

During development, need to update between versions!

Scenario parameters
* Name of scenario
* Description of scenario
* Date (year, season), Turns, ...
* Map (see Map parameters)
* Major country description
* State of industry, work force, army, specialists for each country
* State of research, diplomatic relations, gold for each country

Map parameters
* Name
* Size
* Distribution of terrain, resources, infrastructure
* Borders, Provinces, Name of provinces
* Countries (Major, Minor)

# Client Scenario

# Scenario File Format

Game data is stored in zipped scenario files. Saved games are also valid scenarios. There is automatic saving. Upon
starting (loading) a scenario, some parameters can be changed, but not all.

A scenario archive is a zip file with four UTF-8 JSON members: `scenario-properties`, `maps`, `provinces` and
`nations`. Their records are defined and validated with Pydantic models in
`source/imperialism_remake/domain/scenario_archive.py`, which also converts them to and from the runtime
data of `ScenarioData`: a `ScenarioProperties` object, which contains the `River` objects, a
`ScenarioMaps` object with terrain, resources, roads and structures, and `Province` and `Nation` objects by id.
The rules are not part of the archive.
`source/imperialism_remake/domain/scenario_files.py` loads and saves scenarios and loads their rules.
`Scenario` itself, which reads and changes the data, does not know the file format.

- Properties are named fields such as `title` and `map_columns`, without numbers standing for them. Enum values (resources, structure and workforce types, workforce actions) are stored as
  numbers, as in the rules file. `ScenarioMaps` contains `TerrainType` and `TerrainResourceType` members, and `None` for
  no resource, which is 0 in the file. A file with an unknown number is rejected when it is loaded.
- Provinces and nations are lists of records with their id. Structures, workforces, resource amounts and prospector
  results are lists of records with their position or type inside, not nested dictionaries.
- Workforce locations of a nation are not stored; they are rebuilt from the workforces on load.
- Records reject unknown fields. `scenario-properties` carries `format_version`; increase it for incompatible format
  changes.
- Loading also checks that the records fit together (`ScenarioArchive.check_consistency`): map lengths match the map
  size, ids are unique, province tiles and towns are inside the map, no tile is used twice, provinces and nations
  refer to each other, and a capital belongs to its nation. Ids may have gaps. Provinces without a nation and nations
  without a capital are allowed, so the editor can open and complete such files.
- `Scenario.properties`, `Scenario.nation` and `Scenario.province` return the objects. Titles, names, colors,
  descriptions, game years and capitals can be changed directly; use the methods of `Scenario` to change what concerns other provinces or nations too, for example
  `transfer_province_to_nation`.
- Absent properties of a nation get defaults when a file is read: a gray color, the name `Nation <id>`, an empty
  description and no capital (`None`). A province without a name is called `Province <id>`. An absent scenario
  description is empty, an absent range of game years is 1814 to 1914. These defaults are never stored. A title has
  no default: the lobby does not offer scenarios without one and refuses their preview.
- The editor detects unsaved changes by comparing the content that would be saved (`scenario_files.to_archive`) with
  the content after the last loading, creating or saving, so editing functions do not have to report changes.
- Every nation needs a capital with a town, also those without a player (`Scenario.check_capitals`). Other
  scenarios cannot be saved, and the server refuses their previews and games. Scenarios without nations can be saved
  but not played.
- The town of a province is on one of its land tiles (`Scenario.set_town`). If that tile moves to another
  province or becomes sea, the province has no town anymore.
- The rules for changing the map by hand are in `domain/editing.py`: the terrain a resource needs, fish only at sea, no
  provinces at sea, how rivers grow and shrink, and where roads connect. The editor calls them and draws the result.
- The lobby reads only the `scenario-properties` member to list scenarios.
- An archive is written to `<file name>.tmp` in the same folder, which replaces the scenario file only when it is
  complete. If writing fails, an existing file stays as it was.

Older scenario files and saved games stored pickled Python objects. Pickles are not read by the game because loading
them can execute code from the file. `tools/convert_pickled_scenarios.py` converts trusted pickled files, including
saved games, to the JSON format.

The standard ruleset is stored separately as JSON records in `data/scenarios/rules/standard.rules` and validated
with Pydantic models. The validated object (`ScenarioRules`) is used unchanged while the game runs and is sent to the
clients. The folder with the rulesets is an argument of `scenario_files.load_scenario` and `Scenario.load_rules`,
because the package `domain` does not know where files are installed. `Scenario.rules` gives access to it, its methods
look up records by enum member, for example `rules.terrain(TerrainType.SEA).name`. The rules do not contain names of
picture files; the client has them in `client/map/pixmaps/textures.py`.

`starting_technologies` in the ruleset lists the technologies (`TechnologyType`, stored as numbers) that all nations
have from the start. They limit what workers can do (`Scenario.is_technology_available`). The table in
`domain/workers/improvements.py` says which structure farmers, foresters, ranchers and miners build on which resource and
the technology for each level; both the check of an order and the calculation of a turn use it. Scenario files and
saved games only name their ruleset, so changing it also affects existing saved games. `standard.rules` is generated
by `tools/create_default_scenario_ruleset.py`; change both together.

`starting_workforces` in the ruleset lists the workers (`WorkforceType`) that all nations have from the start. The server
places them when it loads a game (`server/starting_workers.py`), one per tile on the land of the nation
closest to the town of its capital, leaving the tile of the town free. Nations that already have workers, for example from
the editor, keep only those. The scenario property `starting_workforces_placed` is stored in saved games, so the workers
are placed only once per game; scenarios and older saved games without it get them when they are loaded.

Adjustable parameters of stored save games upon load:
* Player nation
* Difficulty level of AI opponents

If a scenario file refers to sub-files, store a hash value to make sure the referred file is the valid one.

During development, need to update between versions!
