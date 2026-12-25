# Technical Topics

## Algorithms

These still need to be designed:

* Map graphics (semi procedural)
* Railroad/Resource connection test
* Trade logic
* Battle logic
* AI (Diplomacy, Economy, Military)

## Scenario files and saved games

* Save the game automatically.
* Let the player choose the difficulty level of the AI opponents when loading a saved game.
* If a scenario file refers to other files, store a hash value of each, to make sure that they are the right ones.
* Convert scenario files between format versions. Today a file with another version cannot be converted.

## Network

* Let a player reconnect after losing the connection: the client gets an ID from the server and sends it when it
  connects again. Today a disconnected client is forgotten.
* Detect dead connections: the server regularly sends a message that the client has to answer.
