#!/usr/bin/env python3
"""README の絵を、まとめて全部描き直す。

    python scripts/build_docs.py            全部
    python scripts/build_docs.py hero types 名前を選んで描く

docs/src/*.json と examples/*.json から、docs/images/*.png を作る。
style.json（質感）や部品を変えたあとに実行する。
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
DARK = "#e9e9e9"          # 暗い画面で使う、白い鉛筆の色


def draw(job):
    from tegaki.figure import Figure, load_style, save_png
    src, out, dark = job
    spec = json.loads(Path(src).read_text(encoding="utf-8"))
    fig = Figure(spec, load_style(over={"pencil": {"color": DARK}} if dark else None), Path(src).parent)
    im = save_png(fig.render(), Path(out), spec.get("background") == "transparent")
    return Path(out).name, im.size, fig.ctx.warnings


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    from draw import need
    need()
    img = ROOT / "docs" / "images"
    img.mkdir(parents=True, exist_ok=True)
    names, jobs = set(sys.argv[1:]), []
    for p in sorted((ROOT / "docs" / "src").glob("*.json")) + sorted((ROOT / "examples").glob("*.json")):
        if names and p.stem not in names:
            continue
        jobs.append((str(p), str(img / f"{p.stem}.png"), False))
        if json.loads(p.read_text(encoding="utf-8")).get("_dark"):
            jobs.append((str(p), str(img / f"{p.stem}-dark.png"), True))
    if not jobs:
        sys.exit("描く絵がありません。名前は docs/src か examples の JSON のファイル名です。")
    with ProcessPoolExecutor(max_workers=min(len(jobs), os.cpu_count() or 1)) as ex:
        for name, size, warns in ex.map(draw, jobs):
            print(f"{name}  {size[0]} x {size[1]}px")
            for w in warns:
                print(f"    - {w}")
    print(f"{len(jobs)} 枚を描きました: {img}")


if __name__ == "__main__":
    main()
