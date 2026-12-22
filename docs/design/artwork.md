# Artwork and Licenses

Artwork means every image, icon, cursor, texture, sound, piece of music and font in the repository,
in the game as well as in prototypes, examples and documentation.

## Rules for new artwork

Artwork may only be added together with its license information, in the same commit. Artwork
without license information, or with a license that does not allow the usage below, is not added.
Use a placeholder instead (see `tools/create_placeholder_*.py`) until suitable artwork is found.

The license must allow all of the following:

- **Redistribution**, in the public repository and in packaged releases (Python package,
  installers), by anyone, without asking for permission.
- **Modification**, for example scaling, cropping, recoloring, combining with other artwork or
  blending tile edges.
- **Distribution together with the game**, which is licensed under the GNU General Public License,
  version 3 or later. The artwork is distributed alongside the code as separate files and keeps its
  own license.
- **Use by anyone for any purpose**, including commercial redistribution, which the GPL allows.

Licenses that meet these conditions include public domain (CC0 and similar), CC BY, CC BY-SA, MIT,
ISC, BSD, the GPL and the LGPL. Licenses that do not include non-commercial (NC) or no-derivatives
(ND) Creative Commons variants, "free for personal use", "for use in this project only" permissions
and artwork taken from other games or stock collections without a license. Artwork of unknown origin
or license is never suitable.

Artwork created for this project is licensed under CC BY-SA 3.0 and credited to its creator, or to
the Imperialism Remake team for generated placeholders, unless its entry says otherwise.

## License files

Licenses are recorded in `licenses.info` files alongside or above the affected assets:

- `source/imperialism_remake/data/artwork/graphics/ui/licenses.info`
- `source/imperialism_remake/data/artwork/graphics/map/licenses.info`
- `source/imperialism_remake/data/artwork/music/soundtrack/licenses.info`
- `prototypes/battle/data/graphics/ui/licenses.info`
- `prototypes/battle/data/graphics/unit/licenses.info`

A new folder of artwork gets its own `licenses.info` and is added to this list.

Each entry identifies the files, their source (a URL, the tool that generated them or "own work"),
the creator, the license and any required attribution. A license that requires its text to be
shipped, for example MIT or ISC, gets that text as a file next to the artwork (see
`Lucide-LICENSE.txt`). Modifications made by the project, for example scaling or blending, are
noted in the entry. Update the entry when artwork is replaced, modified or removed.
