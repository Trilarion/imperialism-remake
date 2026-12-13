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
`source/imperialism_remake/server/models/scenario_archive.py`, which also converts them to and from the runtime
dictionaries of `ServerScenarioBase` (keyed by `ScenarioProperty`, `ProvinceProperty` and `NationProperty`).

- Properties are named fields such as `title` and `map_columns`, so the files do not depend on the numbering of the
  property enums. Other enum values (resources, structure and workforce types, workforce actions) are stored as
  numbers, as in the rules file.
- Provinces and nations are lists of records with their id. Structures, workforces, resource amounts and prospector
  results are lists of records with their position or type inside, not nested dictionaries.
- Workforce locations of a nation are not stored; they are rebuilt from the workforces on load.
- Records reject unknown fields. `scenario-properties` carries `format_version`; increase it for incompatible format
  changes.
- The lobby reads only the `scenario-properties` member to list scenarios.
- An archive is written to `<file name>.tmp` in the same folder, which replaces the scenario file only when it is
  complete. If writing fails, an existing file stays as it was.

Older scenario files and saved games stored pickled Python objects. Pickles are not read by the game because loading
them can execute code from the file. `tools/convert_pickled_scenarios.py` converts trusted pickled files, including
saved games, to the JSON format.

The standard ruleset is stored separately as JSON records in `data/scenarios/rules/standard.rules` and validated
with Pydantic models.

Adjustable parameters of stored save games upon load:
* Player nation
* Difficulty level of AI opponents

If a scenario file refers to sub-files, store a hash value to make sure the referred file is the valid one.

During development, need to update between versions!
