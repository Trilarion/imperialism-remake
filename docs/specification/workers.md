# Workers

> **Status:** partly implemented. Workers move, build, improve tiles and prospect as described here.
> Missing: hiring workers, and the driller, who will develop oil.

Workers develop the land of a nation. They stand on the map and get orders every turn. They are not
part of the worker pool, which works in the factories (see [Industry](industry.md)).

> **TODO:** The game has warehouses and roads where [Infrastructure](infrastructure.md) and
> [Industry](industry.md) speak of depots and railroads. Decide which of them is intended.

## Types

- The **engineer** builds roads and warehouses.
  - A road leads from the tile of the engineer to a neighboring tile. Both tiles must belong to the
    nation, and it needs the technology for roads through the terrain of both.
  - A warehouse is built on the tile of the engineer. A road must lead there, and the tile must have
    neither a warehouse nor a capital, because capitals collect resources without one.
- The **prospector** searches for ore and coal in hills, mountains, swamp, desert and tundra, with a
  technology for each terrain. What it finds is only known to its own nation.
- The **farmer** builds farms on grain and orchards.
- The **forester** builds logging camps in forests, but not in scrub forests.
- The **rancher** builds ranches for sheep and buffalo.
- The **miner** builds mines on ore and coal that a prospector of the nation has found.

## Improvements

Farms, logging camps, ranches and mines have up to three levels. The first work of a worker on a tile
builds the structure, each further work raises it by one level. Every level needs a technology that
depends on the resource, and delivers one more unit of the resource per turn. A structure develops
only once per turn.

## Movement and orders

- Workers can only enter and work on land of their own nation.
- There is at most one worker on each tile.
- A worker can move to a tile, work, rest for one turn, sleep until it gets another order, or be
  disbanded. A disbanded worker leaves at the end of the turn and the nation gets its cost back.
- Every type of worker costs $500 and 2 units of paper.

## Start of the game

Every nation starts with one worker of each type described above. They stand on the land of the nation
closest to the town of its capital, one per tile, and the tile of the town stays free. Nations that
already have workers in the scenario keep only those. Starting workers are given only once per game,
not again when a saved game is loaded.
