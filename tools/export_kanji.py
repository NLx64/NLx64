#!/usr/bin/env python3
"""Writes the outlines of the plates' kanji to src/design/kanji.py.

    python3 tools/export_kanji.py NotoSansCJK-VF.ttc

Run it by hand if a plate needs another character, then commit the result. It
needs fontTools; the scheduled build only reads the module it writes. A reader
without a Japanese font would see empty boxes, so the plates carry the shapes.
"""

from pathlib import Path
import sys

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTCollection
from fontTools.varLib.instancer import instantiateVariableFont

CHARACTERS = "紅姫浦原商店"
HEAD = '''"""Outlines of the kanji on the plates, 1000 units to the em, baseline at 0.

Written by tools/export_kanji.py from Noto Sans CJK JP Bold, copyright Adobe,
SIL Open Font License 1.1, which allows drawings made with the font.
"""

from __future__ import annotations

KANJI: dict[str, str] = {
'''


def main() -> None:
    fonts = TTCollection(sys.argv[1]).fonts
    font = next(f for f in fonts if f["name"].getDebugName(1) == "Noto Sans CJK JP")
    font = instantiateVariableFont(font, {"wght": 700})
    glyphs, names = font.getGlyphSet(), font.getBestCmap()
    rows = []
    for char in CHARACTERS:
        pen = SVGPathPen(glyphs, ntos=lambda v: str(round(v)))
        glyphs[names[ord(char)]].draw(TransformPen(pen, (1, 0, 0, -1, 0, 0)))
        rows.append(f'    "{char}": "{pen.getCommands()}",\n')
    target = Path(__file__).resolve().parent.parent / "src" / "design" / "kanji.py"
    target.write_text(HEAD + "".join(rows) + "}\n", encoding="utf-8")
    print(target)


if __name__ == "__main__":
    main()
