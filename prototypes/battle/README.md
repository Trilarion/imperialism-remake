# Battle prototype

A prototype of the tactical land battle on a hexagonal map, from 2014 to 2016. It is not part of the game.

## Status

The prototype does not run yet. In 2016 a part of its modules was removed, which the remaining code still
imports: `base/constants.py`, `config/` (`config.py`, `hexagon.py`), `nation/nation.py` and, in
`battle/land/`, `landArmy.py`, `landBattleField.py` and `landBattleView.py`. They have to be written again to make
the prototype run. Some parts, for example the hints for fields of the battle map, were never hooked up.

The last complete version, before the modules were removed, is in the history of this repository at
`0608456~1:prototypes/battle/` (PyQt5, with tests); `hexagon.py` was still `source/lib/hexagon.py` there. It can serve
as a reference when writing the missing modules.

## Content

- `source`: the battle view, the battle map, units in battle, the result view and the unit model;
  `start_battle_prototype.py` is the intended entry point
- `data`: configuration (`config.ini`, `nation.ini`, `unit.ini`) and artwork
- `doc/uml.dia`: UML diagram of the prototype (Dia)

## Artwork

Each folder of artwork has a `licenses.info` describing the origin of its images. The unit images come from the
Java version of Imperialism Remake. In `data/graphics/ui`, the arrow and home icons are Silk icons; the other images
are placeholders drawn by `tools/create_placeholder_battle_graphics.py`.
