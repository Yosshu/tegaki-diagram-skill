#!/usr/bin/env python3
"""JSON から、鉛筆で描いたような図（PNG）を作る。

    python scripts/draw.py 図.json -o 図.png

通信はしない。同じ JSON からは、いつでも同じ図が出る。
"""
import argparse
import json
import sys
from pathlib import Path


def need():
    """足りないものがあれば、入れ方を表示して終わる。"""
    miss = []
    if sys.version_info < (3, 8):
        sys.exit(f"Python 3.8 以上が必要です（今は {sys.version.split()[0]}）。https://www.python.org/downloads/ から入れてください。")
    for mod, pkg in (("numpy", "numpy"), ("PIL", "pillow")):
        try:
            __import__(mod)
        except ImportError:
            miss.append(pkg)
    if miss:
        py = "py" if sys.platform == "win32" else "python3"
        act = r".venv\Scripts\python" if sys.platform == "win32" else ".venv/bin/python"
        sys.exit("必要な部品が足りません: " + " ".join(miss) + "\n\n次のコマンドで入れてください。\n"
                 f"    {py} -m pip install numpy pillow\n\n"
                 "「externally-managed-environment」と出て入らないときは、専用の場所を作って入れます。\n"
                 f"    {py} -m venv .venv\n    {act} -m pip install numpy pillow\n    {act} scripts/draw.py 図.json -o 図.png")


def main(argv=None):
    for s in (sys.stdout, sys.stderr):       # Windows でも日本語を表示する
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    need()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from tegaki.art import SpecError
    from tegaki.figure import Figure, load_style, save_png

    ap = argparse.ArgumentParser(description="JSON から、鉛筆で描いたような図（PNG）を作る")
    ap.add_argument("json", help="図の内容を書いた JSON（- なら標準入力から読む）")
    ap.add_argument("-o", "--out", help="出力する PNG（省くと JSON と同じ名前）")
    ap.add_argument("--svg", action="store_true", help="SVG も出す（頼まれたときだけ）")
    ap.add_argument("--transparent", action="store_true", help="背景を透明にする（頼まれたときだけ）")
    ap.add_argument("--phone", metavar="PNG", help="スマホの幅に縮めた確認用の画像も出す")
    ap.add_argument("--scale", type=float, help="解像度の倍率（ふつうは 2）")
    ap.add_argument("--style", help="質感の設定ファイル（ふつうは style.json）")
    a = ap.parse_args(argv)

    try:
        if a.json == "-":
            text, base = sys.stdin.buffer.read().decode("utf-8-sig"), Path(".")
        else:
            p = Path(a.json)
            if not p.exists():
                sys.exit(f"JSON がありません: {p}")
            text, base = p.read_text(encoding="utf-8-sig"), p.parent
        try:
            spec = json.loads(text)
        except json.JSONDecodeError as e:
            line = text.splitlines()[e.lineno - 1] if text.splitlines() else ""
            sys.exit(f"JSON の書き方が間違っています（{e.lineno} 行目 {e.colno} 文字目: {e.msg}）\n    {line.strip()[:120]}")
        if not isinstance(spec, dict) or not spec.get("layout"):
            raise SpecError("一番外側は {\"layout\": {…}} の形にしてください（references/json.md）")
        out = Path(a.out) if a.out else Path(a.json).with_suffix(".png") if a.json != "-" else Path("tegaki.png")
        out.parent.mkdir(parents=True, exist_ok=True)
        fig = Figure(spec, load_style(a.style), base)
        pen = fig.render(a.scale)
        clear = a.transparent or spec.get("background") in ("transparent", "透明")
        im = save_png(pen, out, clear)
        if a.svg:
            from tegaki import svg
            svg.write(pen, out.with_suffix(".svg"), clear)
        if a.phone:
            from PIL import Image
            w = 390 * 2
            (im if im.mode == "L" else im.convert("RGB")).resize((w, max(1, round(im.height * w / im.width))), Image.LANCZOS).save(a.phone)
    except SpecError as e:
        sys.exit(f"JSON の内容に間違いがあります: {e}")
    except RecursionError:
        sys.exit("JSON の内容に間違いがあります: define の絵が、自分自身を部品として呼んでいます。別の名前にしてください")
    except (KeyError, TypeError, ValueError, AttributeError, IndexError) as e:
        import traceback
        at = traceback.extract_tb(e.__traceback__)[-1]
        sys.exit(f"JSON の値の形が合わない所があります: {type(e).__name__} {e}\n    （{Path(at.filename).name}:{at.lineno} {at.name}）"
                 "\n    数字、文字、[x, y] の並びの書き方を references/json.md と見比べてください")
    print(f"描けました: {out}（{im.width} x {im.height}px）")
    if fig.ctx.warnings:
        print("気をつける所:")
        for w in fig.ctx.warnings:
            print(" - " + w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
