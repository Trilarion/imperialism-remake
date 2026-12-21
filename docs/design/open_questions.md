# Open Questions

Things we want in the future but have not planned yet, with what is known about them so far. Move
an entry into the design or the code once it is decided and implemented.

## Road graphics

Roads on the main map should be drawn with proper graphics instead of plain lines.

Current state:

- `MainMap.draw_road` in `client/common/main_map.py` draws every road section as a straight,
  15 pixel wide magenta line from the center of one tile to the center of the neighboring tile.
- The editor and the game use the same drawing. Road sections connect neighboring tiles, so on the
  staggered map a road leaves a tile in one of six directions.
- There is no road artwork. Earlier unused river overlays, a copy of them as road overlays and their
  layout template (a grid of 80-pixel tiles with the connection points on the tile edges) have been
  removed; git history still has them.

Open questions:

- Where the artwork comes from, and under which license (see [Artwork and Licenses](artwork.md)).
- How roads are composed: one piece per direction from the tile center to the edge, combined for
  all connections of a tile, or whole-tile graphics for each combination of connections.
- How roads look where they cross rivers, and whether railroads, which come later, use the same
  approach.

## Wiggly borders

Province and nation borders should look less like the tile grid: still following the tile edges,
but a bit wiggly along them, closer to borders on a hand-drawn map.

Current state:

- `MainMap._draw_province_and_nation_borders` in `client/common/main_map.py` draws borders as
  straight lines exactly along the edges between tiles of different provinces or nations.
- Nation borders are joined into continuous outlines by `scene_utils.outline_path`, moved 2 pixels
  into their nation and drawn with miter joins, so that neighboring nations show both colors side by
  side without gaps or overlaps. Province borders are separate, centered edges.

Open questions:

- How to make an edge wiggly so that it looks the same from both sides, for example by deriving
  its shape from the positions of its two tiles instead of from random numbers, so that the
  neighboring nation's moved line still runs parallel and the result is the same on every redraw.
- How the wiggles meet at corners where three regions meet, without the gaps or overlaps that the
  straight outlines avoid today.
- Whether province borders, which are thinner and centered, get the same wiggles as nation borders.
