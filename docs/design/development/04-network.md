# Network

# Introduction

We use a thin client, that has little to no knowledge about the game mechanics. Communication with the server is via TCP and messages. Messages are simple data structures that are being sent between client and server. They can also be seen as updates or events. The underlying library Qt signals new messages which are then serialized/deserialized (zipped/unzipped). Internally messages are handled by setting listeners to channels.

The server listens on a port, each client is connected to the server by a connection. However clients could be disconnect(ed) during the process, so we must allow re-connection.

# Messages

Everything received over the network is untrusted. Messages are data only (JSON) and are validated before any
game code sees them; Python objects are never deserialized from the network.

- Transport (`lib/net/tcp.py`): each message is a JSON value, encoded as UTF-8 and compressed with zlib, sent as
  one frame of a 4-byte big-endian length and the compressed bytes. A frame is processed only once it has arrived
  completely. Frames larger than 16 MiB, messages that decompress to more than 64 MiB and data that is not valid
  JSON close the connection.
- Envelope (`lib/net/messaging.py`, with the channels, actions and version of the game in
  `protocol/identifiers.py`): every message is a JSON object with `protocol_version`, `channel` and `action` (the
  names of the `identifiers.C` and `identifiers.M` members) and `content`. Increase `PROTOCOL_VERSION` for
  incompatible message changes; a message with another version closes the connection.
- Content (`protocol/messages.py`): every action has one Pydantic content model per direction, registered in
  `TO_SERVER` and `TO_CLIENT`. A network client (`protocol/network_client.py`) is created with the registry of the messages it receives and
  validates incoming content against it; unknown actions, invalid content and unknown fields close the connection.
  Channel receivers get the validated content model. A channel can have any number of receivers; disconnecting
  removes only that receiver, and the channel is removed with its last receiver. Messages on a channel without
  receivers are dropped.
- Scenarios are transferred as the records of the scenario archive (see [Scenario](03-scenario.md)) plus the
  rules. A client receives the scenario as its nation sees it: assets and prospector results of other nations are
  removed.
- The lobby refers to core scenarios by id, the file name in the core scenario folder. The server accepts only ids
  of scenarios it offers, so clients cannot make it open other files. Saved games are previewed and loaded by file
  name, which the server accepts only from the client on the hosting computer. Preview and load requests name
  either a scenario id or a file name.
- If there is no preview (unknown scenario id, unreadable file, a nation without a capital, or a saved game requested
  from another computer), the server answers with `LOBBY_SCENARIO_PREVIEW_REFUSED`, which only names the
  requested scenario or file. The reason is logged on the server but not sent, so clients cannot find out which
  files exist there.
- In the client the game lobby widget requests the scenario list and previews; the pages showing them only display
  the received content. It ignores replies the current page does not wait for, including previews of another
  scenario or saved game than the one requested last. The server lobby page handles its own messages.
- A game is loaded completely before it replaces the running one. If that fails (unknown scenario id, unreadable
  file, a nation the scenario does not have, or any nation without a capital), the server answers with
  `GAME_LOAD_REFUSED`, which like the refused preview gives no reason, and the running game and its players stay. The
  client shows a warning and keeps its current screen.
- The server answers a request to save the running game with `GAME_SAVE_RESPONSE` or, if that fails, with
  `GAME_SAVE_REFUSED`; both name the file and the reason of a failure is logged on the server. The client reports the
  result to the player only when the answer arrives. A player who saves when leaving the game also stays until then.
- The system channel (shutdown, saving and loading games by file name, server monitor) is only available to
  clients connected from the same computer, that is the hosting player.
- A client tells its name first. Until the server has accepted a name that is not blank, it drops the messages of
  the client on the chat, lobby and game channels as well as requests to save and load games. Shutdown and the server
  monitor work without a name, so the hosting player can always stop the server. The client sends the default name
  if the alias in the preferences is blank.
- The server keeps the last 100 chat messages and cuts each, including time and name, to 1000 characters. A client
  that subscribes to the chat requests them with `CHAT_LOG`. The answer also contains the messages sent since the
  subscription, so the client replaces the shown messages with it.

# Turns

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

# Server

* Upon start the server binds to a port, then listens for incoming connections.
* Every new connection is assigned a temporary status.A validation message is sent (regularly) which invalidates the state. If correct return comes, status is kept valid.
* Client should send ID (for re-connecting) or request to get new ID.

The messages are handled by these classes in `source/imperialism_remake/server`:

- `ServerManager` (`server_manager.py`): connections, the list of connected clients, client names, shutdown and the
  server monitor. It connects the other receivers to a client once the client has a name.
- `GameReceiver` (`server_game.py`): orders on the game channel and, for clients on the hosting computer only, saving
  and loading on the system channel. The running game itself is a `GameSession` (`game_session.py`): it knows the
  players, collects their orders and sends them the results that `TurnEngine` (`turn_processing/turn_engine.py`)
  calculates.
- `LobbyReceiver` (`server_lobby.py`): scenario list, previews and the names of the connected clients.
- `ChatReceiver` (`server_chat.py`): chat subscriptions, distribution of messages and the chat log.

To shut down, the server stops listening, ends the game without processing the current turn, disconnects all clients
and then quits.

# Client

- The network preferences show the local IP addresses from `QNetworkInterface`. The public IP address is looked up
  only when the user asks for it, with one asynchronous request to `PUBLIC_ADDRESS_URL` (`client/preferences.py`,
  currently api.ipify.org), so opening the preferences contacts no outside service.
