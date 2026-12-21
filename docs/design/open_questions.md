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

## Denser terrain inside areas

Tiles inside a larger area of the same terrain or resource, such as a mountain range or a forest,
should look denser and connect with their neighbors, so the area reads as one region instead of a
group of single tiles.

Current state:

- Every land tile uses an "outer" image whose features sit in the middle and fade into the plains
  texture at the edges, so it fits next to any land tile. Large areas therefore look like separate
  islands of features on plains.
- For desert, hills, mountains, swamp, tundra and the resources buffalo, cotton, forest, grain,
  orchard, scrub forest and sheep there are unused "inner" images by the same artist
  (`data/artwork/graphics/map/terrains/terrain.*.inner.png` and
  `data/artwork/graphics/map/resources/resource.*.inner.png`), with denser features up to the edges.
  No code or rule has ever referred to them.
- The inner images do not join seamlessly with themselves. Measured as the mean color difference
  between opposite edges, hills are nearly seamless (about 3), orchard, scrub forest, swamp and
  buffalo show slight seams (11 to 16), desert, tundra, forest and sheep clear ones (22 to 32), and
  mountains, grain and cotton strong ones (46 to 70). The outer images measure about 2.
- Switching itself would be contained: `MainMap` picks the texture per tile, and the rules would
  need a second file name per terrain and resource.
- The plains texture, which forms the edges of all outer images, matches itself when rows of
  tiles are aligned (mean difference between the top and bottom edges about 2) but not with the
  half tile shift of every second row (about 16, against about 7 between neighboring rows inside
  the tile). This shows as faint lines between rows of land tiles.

Open questions:

- When a tile counts as inside an area: all six neighbors of the same type, or fewer, and how
  resources count that lie on a terrain of another type.
- How to avoid the seams: reworking the inner images so they tile, blending at the edges when
  drawing, or transition images between inner and outer tiles.
- Whether the half tile shift of every second row needs images made for it, since a tile meets
  its neighbors above and below at two different offsets.
- Whether the plains texture, and with it the edges of all outer images, should be reworked to
  fit the half tile shift, for example by blending a narrow band at the top and bottom edges.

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
