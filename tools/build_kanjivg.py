#!/usr/bin/env python3
"""KanjiVG の SVG から、文字の線データだけを取り出して 1 つのファイルにまとめる。

使い方（ふだんは不要。データを新しくするときだけ使う）:
    git clone --depth 1 https://github.com/KanjiVG/kanjivg.git
    python tools/build_kanjivg.py <kanjivg のフォルダ>

出力: data/kanjivg/strokes.txt.gz
  1 行 1 文字。「文字 <TAB> 画1|画2|...」
  画は 3 次ベジェ曲線の点の並び（x y x y ...）で、単位は 0.1。元の座標は 109 x 109。

元データは KanjiVG, Copyright (C) 2009/2010/2011 Ulrich Apel, CC BY-SA 3.0。
ここで作るデータも同じ CC BY-SA 3.0 で配る。
"""
import gzip
import re
import sys
from pathlib import Path

TOKEN = re.compile(r"[MmLlHhVvCcSsZz]|[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?")


def to_cubics(d):
    """SVG の path を、始点 + 3 次ベジェの制御点の並びに直す。"""
    tok = TOKEN.findall(d)
    i, cmd = 0, None
    x = y = 0.0
    last_c = None
    out = []

    def num():
        nonlocal i
        v = float(tok[i])
        i += 1
        return v

    while i < len(tok):
        if tok[i].isalpha():
            cmd = tok[i]
            i += 1
        rel = cmd.islower()
        c = cmd.upper()
        if c == "M":
            nx, ny = num(), num()
            if rel and out:
                nx, ny = nx + x, ny + y
            x, y = nx, ny
            if not out:
                out = [x, y]
            cmd = "l" if rel else "L"
            last_c = None
        elif c in "CS":
            if c == "C":
                x1, y1 = num(), num()
                if rel:
                    x1, y1 = x1 + x, y1 + y
            else:
                x1, y1 = (2 * x - last_c[0], 2 * y - last_c[1]) if last_c else (x, y)
            x2, y2, nx, ny = num(), num(), num(), num()
            if rel:
                x2, y2, nx, ny = x2 + x, y2 + y, nx + x, ny + y
            out += [x1, y1, x2, y2, nx, ny]
            last_c = (x2, y2)
            x, y = nx, ny
        elif c in "LHV":
            nx, ny = x, y
            if c == "L":
                nx, ny = num(), num()
                if rel:
                    nx, ny = nx + x, ny + y
            elif c == "H":
                nx = num() + (x if rel else 0)
            else:
                ny = num() + (y if rel else 0)
            out += [x + (nx - x) / 3, y + (ny - y) / 3, x + (nx - x) * 2 / 3, y + (ny - y) * 2 / 3, nx, ny]
            last_c = None
            x, y = nx, ny
        elif c == "Z":
            last_c = None
    return out


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = Path(sys.argv[1]) / "kanji"
    rows = []
    for f in sorted(src.glob("*.svg")):
        if "-" in f.stem:  # 異体字は使わない
            continue
        ch = chr(int(f.stem, 16))
        svg = f.read_text(encoding="utf-8")
        strokes = []
        for d in re.findall(r'<path [^>]*?\bd="([^"]+)"', svg):
            c = to_cubics(d)
            if len(c) >= 8:
                strokes.append(" ".join(str(round(v * 10)) for v in c))
        if strokes:
            rows.append(ch + "\t" + "|".join(strokes))
    out = Path(__file__).resolve().parent.parent / "data" / "kanjivg" / "strokes.txt.gz"
    out.parent.mkdir(parents=True, exist_ok=True)
    data = ("\n" + "\n".join(rows) + "\n").encode("utf-8")
    with open(out, "wb") as fh, gzip.GzipFile(filename="", fileobj=fh, mode="wb", mtime=0, compresslevel=9) as gz:
        gz.write(data)
    print(f"{len(rows)} 文字 / {len(data) // 1024} KB -> {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
