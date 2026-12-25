# Turns

This page describes how the server collects the orders of the players and calculates a turn. The messages are described
in [Network](network.md), the rules for the workers in [Workers](../specification/workers.md).

## Players and orders

- A client becomes the player of a nation when it loads a game; a nation has one player, a client plays one
  nation. Loading another game forgets all players. Showing a scenario preview in the lobby does not touch the
  running game.
- Turn requests apply to the nation the server assigned to the client; the nation named in the request is ignored.
  Requests of clients without a nation are ignored.
- A turn is processed once every player has sent its orders; later orders of a player in the same turn replace
  its earlier ones. After processing, the orders are cleared and the next turn waits for every player again.
- A disconnected client is forgotten. If it was the last player the others were waiting for, the turn is processed.
- The server checks the orders when it receives them (`turn_processing/order_validator.py`). It takes the type and the
  position of the workers from its own state and allows only the actions the client allows too: both use
  `WorkforceCommon.is_action_allowed` on what the nation can see, so refusing an order does not reveal hidden
  resources. Workers with refused orders stay where they are; the reason is only logged on the server.
- Only the server creates workers. Orders for workers that the nation does not have are dropped.

## Calculation of a turn

`TurnEngine` (`turn_processing/turn_engine.py`) changes the scenario of the running game in this order:

1. The roads and structures ordered by all nations are built or upgraded. A structure develops only once per turn.
2. For each nation that has sent orders:
   - It collects resources (`turn_processing/resource_calculator.py`), using the roads and structures from before the
     turn. What was built in this turn delivers from the next turn on.
   - Its workers are updated: they move to their new tile, prospectors reveal what they found, and disbanded workers
     are removed and their cost is returned.

Nations without a player do nothing, they do not even collect resources.

Afterwards every player gets the scenario as its nation sees it (`turn_processing/nation_view.py`).
