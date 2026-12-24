#!/usr/bin/env python3
"""KanjiVG に無い文字だけを Klee One から抜き出して、小さなフォントを作る。

使い方（ふだんは不要。必要: pip install fonttools）:
    python tools/build_font.py <KleeOne-Regular.ttf>

出力: data/fonts/KleeOne-subset.ttf（SIL Open Font License 1.1）
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from fontTools import subset
from fontTools.ttLib import TTFont

from tegaki import glyphs


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    have = set(TTFont(sys.argv[1]).getBestCmap())
    need = [c for c in sorted(have) if c > 32 and glyphs.raw(glyphs.normalize(chr(c)) or " ") is None]
    out = Path(__file__).resolve().parent.parent / "data" / "fonts" / "KleeOne-subset.ttf"
    opt = subset.Options()
    opt.layout_features = []
    opt.name_IDs = ["*"]
    opt.hinting = False
    opt.notdef_outline = True
    font = subset.load_font(sys.argv[1], opt)
    s = subset.Subsetter(opt)
    s.populate(unicodes=need + [32])
    s.subset(font)
    for rec in font["name"].names:
        if rec.nameID in (1, 4, 16):
            rec.string = rec.toUnicode() + " Tegaki Subset"
        elif rec.nameID == 6:
            rec.string = rec.toUnicode() + "-TegakiSubset"
    subset.save_font(font, str(out), opt)
    print(f"{len(need)} 文字 -> {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
