# Tutorial

## Getting Started

The tutorial section will be filled with content, once the game is in a more stable state.

In general:
- F1: opens the help browser
- F2: opens the game server monitor window, or brings it to the front if it is already open. The game stays usable
  while the monitor is open.

The help buttons in the toolbars of the game and the editor, and in the dialogs of the editor, open the section of this
manual that describes them.

## The Start Screen

Moving the mouse over an item shows its name below the picture, or over its lower edge if the screen has no room
below it.

- The Window: Opens help browser
- The Throne: Opens game lobby (start, join, continue single/multi player games)
- The Fireplace: Opens the options window where preferences can be set/reset
- The Map: Opens the Editor
- The Door: Exits the application

Closing the application window, with its close button or Alt+F4, exits the application in the same way: the size and
position of the window are remembered for the next start, and the local server is stopped.

## Starting a new Scenario

- In the start screen choose the throne (game lobby).
- In the game lobby choose single player scenario selection.
- There choose a scenario title from all available scenarios to get a preview.
  "Loading…" is shown until the scenario list or the preview is available.
  If a scenario or saved game cannot be opened, a message is shown with a button to choose another one.
- In the preview, choose a nation on the map or in the list.
- Choose start scenario.
  If the scenario or saved game cannot be started, a warning is shown and you stay where you are. The same happens
  if you load a saved game while playing: the current game goes on.

The map is centered on the capital of your nation at the start, also when you load a saved game. Click on the mini map to
show another part.

Every nation starts with six workers next to its capital: an engineer, a prospector, a farmer, a forester, a miner and a
rancher. If the scenario already contains workers for a nation, it starts with those instead.

## Playing a game

The map of the game fills most of the screen. On the left are the mini map, which shows where you are on the map, the
info panel with the tile under the cursor, the selected worker and the stock of your nation, and at the bottom the
button with the hourglass that ends the turn. The toolbar at the top loads and saves games, shows this section of the
manual and leaves the game for the start screen.

### Moving workers

Select a worker and right-click a tile. The worker works there if it can, otherwise it only moves there. Workers can
only enter, and work on, land of your own nation. The cursor shows what is possible on a tile: the tool of the worker
where it can work, boot prints where it can only move to, and a red cross where it can do neither.

### Worker orders

When a worker is selected, four buttons appear in the info panel:

- **Disband** dismisses the worker. It is shown faded until the end of the turn; then it leaves and you get its cost
  back.
- **Next** selects the next worker that has no order yet.
- **Done** leaves the worker where it is for this turn.
- **Sleep** leaves the worker where it is, also in the following turns. Sleeping workers are shown in gray.

After Disband, Done and Sleep the next worker without an order is selected. Selecting a disbanded, finished or sleeping
worker again cancels its order.

### Building warehouses

Warehouses collect the resources of their own tile and the tiles around it. To deliver them, a warehouse must be
connected to your capital by roads. Only land of your own nation counts: warehouses and capitals do not collect from
tiles of other nations, and roads across foreign land do not connect. Fish is the exception: it is found at sea, which
belongs to nobody, and is collected by every warehouse or capital next to it.

An engineer builds a warehouse on the tile it stands on: select the engineer and right-click its tile. This is only
possible if

- a road leads to the tile; a road ordered in the same turn does not count yet,
- the tile has no warehouse yet,
- the tile is not a capital. Capitals collect the resources around them without a warehouse.

### Improving tiles

Farmers, foresters, miners and ranchers improve the tile they work on: the first time they build a farm, logging camp,
mine or ranch there, and each further time they upgrade it by one level, up to level 3. Each level needs a technology
that depends on the resource of the tile and delivers one more unit of the resource. A badge in the lower right corner
of the tile shows the level: bronze for level 1, silver for level 2 and gold for level 3.

### Saving and loading a game

- While playing, choose "Save scenario" in the toolbar and select a file. "Saved to" and the file name are shown once
  the game is saved. If it cannot be saved, a warning is shown and an existing file with this name is not changed.
- Choose "Load scenario" in the toolbar to load a saved game; "Loaded" and the file name are shown once it is loaded. You
  can also continue a saved game from the game lobby.
- "Exit to main menu" asks whether to save the game first. If you choose "Save", you leave once the game is saved; if it
  cannot be saved or you choose no file, you stay in the game. "Discard" leaves without saving, "Cancel" returns to the
  game. Only completed turns are saved, not the orders of the current turn.

Saving and loading a scenario in the editor works the same way. If a file cannot be loaded in the editor, for example
because it is damaged or its provinces and nations do not fit together, a warning is shown and you keep editing the
current scenario.

## Chatting in the server lobby

- In the game lobby choose the server lobby. It shows the connected players and the chat log with the last
  100 messages, including those sent before you opened it.
- Type a message in "Chat input" and press Enter to send it to all players in the server lobby. Very long messages
  are cut.
- Other players see the alias from the network preferences. A changed alias is used after the next start of the
  application.

## Network setup

## Options

Preferences and log files are stored in an "Imperialism Remake" folder in your user configuration
location: `%LOCALAPPDATA%\Imperialism Remake` on Windows and `~/.config/Imperialism Remake` on Linux.
The log files record what the game does; only errors are also printed on the console. Started with the
command-line option `--debug`, the game also logs debug messages and prints the whole log on the console.
Settings from the former "Imperialism Remake User Data" folder are copied there at the first start;
the old folder is kept and can be deleted manually.

## Using the Editor

### New scenario

"Create new scenario" in the toolbar asks for a title and the size of the map. Width and height are 1 to 1000 tiles,
100 × 60 unless you change them. Without a title the scenario is called "Unnamed". The new map is all sea.

### General properties

"Edit general properties" in the toolbar opens the title and description of the scenario, which the game lobby shows,
and the first and last year of the game. The years have no effect in the game yet. Changes apply when you close the
dialog. If the title is empty, the scenario keeps its previous one.

### Unsaved changes

If there are unsaved changes when you exit to the main menu, load or create another scenario or close the application
window, the editor asks what to do:

- Save: choose a file. If the scenario cannot be saved or you choose no file, you stay in the editor.
- Discard: the changes are lost.
- Cancel: you stay in the editor.

### Nations

"Edit nations" in the toolbar opens the list of nations. Choose a nation to see and change its properties; changes
apply immediately and are kept in the file when you save the scenario.

- Description: shown in the preview when a player chooses the nation.
- Color: click the colored button to choose another color.
- Capital: choose one of the provinces of the nation. "None" is shown if the nation has no capital, "(no town)" marks
  provinces that still need a town.

The buttons at the top add a nation or remove the selected one. Without nations, only adding is possible. A new nation
needs a name that no other nation has; upper and lower case make no difference. It is selected right away, so that you
can continue with its properties.

### Provinces

"Edit provinces" in the toolbar opens the list of provinces, where you can add and remove provinces and choose the
nation a province belongs to. If the capital of a nation moves to another nation, the first nation needs a new capital.
A new province needs a name that no other province has, also not one of another nation. It is selected right away.

Right-click a land tile on the map to change its province:

- "Set nation" assigns the tile to a province. Choose a nation and then one of its provinces; the tile changes
  immediately.
- "Set town" places the town of the province on this tile. A province has one town, an existing one moves. If the tile
  with the town is assigned to another province or becomes sea, the province loses its town.

### Fish

Right-click a sea tile and choose "Add fish" or "Remove fish". Only fish next to land can be collected in the game. If
the tile becomes land, the fish disappears.

### Roads

Roads connect neighboring land tiles. Right-click a land tile to change the roads to its neighbors; the menu names each
neighbor by its direction (west, north-west, north-east, east, south-east, south-west):

- "Connect road to ..." adds a road to a neighbor that has a town or is on a road. A road starts next to a town and
  grows from there. Connecting two roads joins them, also into a loop.
- "Remove road to ..." removes the road to that neighbor only.

### Adding a nation

Every nation needs a capital with a town. Until then the scenario cannot be saved; a message names the nations and what
they lack. It is best to complete one nation before adding the next:

1. Add the nation with "Edit nations".
2. Add a province with "Edit provinces" and choose the new nation for it.
3. Right-click land tiles and assign them to the province with "Set nation". In a new scenario, turn sea into land with
   "Set terrain" first.
4. Right-click one of these tiles and choose "Set town".
5. Choose the province as capital with "Edit nations".

Scenarios without any nation can be saved, for example while you draw the terrain, but not played.
