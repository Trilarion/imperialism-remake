# Open Questions

Things we want in the future but have not planned yet, with what is known about them so far. Move
an entry into the design or the code once it is decided and implemented.

## Road graphics

Roads on the main map should be drawn with proper graphics instead of plain lines.

Current state:

- `MainMap.draw_road` in `client/common/main_map.py` draws every road section as a straight,
  15 pixel wide magenta line from the center of one tile to the center of the neighboring tile. A
  TODO there asks for proper icons or pixmaps.
- The editor and the game use the same drawing. Road sections connect neighboring tiles, so on the
  staggered map a road leaves a tile in one of six directions.
- There is no road artwork. `data/artwork/graphics/map/road.overlays.png` is not used by the code,
  and its pieces look like river segments rather than roads.

Open questions:

- Where the artwork comes from, and under which license (see [Artwork and Licenses](artwork.md)).
- How roads are composed: one piece per direction from the tile center to the edge, combined for
  all connections of a tile, or whole-tile graphics for each combination of connections.
- How roads look where they cross rivers, and whether railroads, which come later, use the same
  approach.
