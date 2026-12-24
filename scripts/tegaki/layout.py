"""部品を並べる。それぞれの部品は (0,0) を中心に自分の大きさを知っていて、入れ物が位置を決める。

body = 本体の範囲（矢印のつなぎ先、整列の基準）
ext  = 添えた言葉や吹き出しも含めた範囲
"""
import math

import numpy as np

from . import art, parts
from . import geometry as g
from .art import Mat, SpecError

CONTAINERS = {"row": "row", "横": "row", "col": "col", "column": "col", "縦": "col", "grid": "grid", "格子": "grid", "cycle": "cycle",
              "循環": "cycle", "tree": "tree", "階層": "tree", "free": "free", "自由": "free", "panels": "panels", "コマ": "panels",
              "timeline": "timeline", "時系列": "timeline"}
SHAPES = {"box": "box", "四角": "box", "ellipse": "ellipse", "丸": "ellipse", "circle": "circle", "真丸": "circle", "text": "text",
          "文字": "text", "note": "note", "付箋": "note", "ふせん": "note", "bubble": "bubble", "吹き出し": "bubble",
          "thought": "thought", "考え中": "thought", "line": "line", "区切り線": "line", "space": "space", "余白": "space",
          "group": "group", "囲み": "group", "browser-window": "window", "window": "window", "phone-screen": "screen", "screen": "screen",
          "button": "button", "ボタン": "button", "input": "input", "入力欄": "input", "image": "image", "画像": "image",
          "lines": "lines", "文章": "lines", "art": "art", "diamond": "diamond", "ひし形": "diamond"}
COMMON = {"type", "id", "strong", "caption", "caption_side", "caption_size", "says", "thinks", "at", "anchor", "scale", "flip", "rotate",
          "color", "z", "gap", "note"}
# 種類ごとに書ける項目。知らない項目は、書き間違いとして知らせる
FRAME = {"text", "size", "w", "h", "wrap", "align", "round", "fill", "dash", "icon", "icon_opts", "icon_scale", "tail", "under"}
KEYS = {
    "row": {"items", "align", "row_gap", "wrap", "snake"}, "col": {"items", "align"}, "grid": {"items", "cols", "row_gap", "align", "equal"},
    "cycle": {"items", "center", "arrows", "start", "rx", "ry"}, "tree": {"items", "row_gap"}, "free": {"items"},
    "panels": {"items", "cols", "pad", "w", "h", "center_last"}, "timeline": {"items"},
    "text": {"text", "size", "wrap", "align", "underline"}, "line": {"length", "dir", "dash"}, "space": {"w", "h"},
    "group": {"items", "title", "title_size", "layout", "frame", "pad", "w", "h", "align", "cols", "wrap", "row_gap"},
    "image": {"w", "h", "size", "text"}, "lines": {"n", "w"},
}
KEYS["window"] = KEYS["screen"] = KEYS["group"] | {"url"}
PART_KEYS = {"mood", "pose", "wear", "hold", "hold_scale", "hold_opts", "mark", "cheeks", "draw", "name", "caption_wrap", "on", "tilt", "roof",
             "label", "hour", "minute", "fill"}


class Ctx:
    """描画に必要なもの一式（質感の設定、文字、部品の定義、警告）。"""

    def __init__(self, style, shaper, defs=None, seed="tegaki"):
        self.style, self.shaper, self.defs, self.seed = style, shaper, defs or {}, seed
        self.warnings = []
        self.links = []
        self.stack = []

    def warn(self, msg):
        if msg not in self.warnings:
            self.warnings.append(msg)

    def part_ops(self, name, opts):
        if name in self.defs:
            if name in self.stack:
                raise SpecError(f"define の \"{name}\" が自分自身を呼び出しています")
            d = self.defs[name]
            self.stack.append(name)
            try:
                ops = d["draw"] if isinstance(d, dict) else d
                if opts.get("mood") is not None:
                    ops = _with_mood(ops, opts["mood"])
                return [{"group": ops}]
            finally:
                self.stack.pop()
        return parts.build(name, opts, self)

    def known(self, name):
        return name in self.defs or parts.resolve(name) is not None

    def fit(self, name, at, size, opts):
        """部品を、長い辺が size になる大きさで at を中心に置く op。"""
        ops = self.part_ops(name, opts)
        b = art.prims_box(art.compile_ops(ops, self, Mat(), "fit"))
        k = size / max(b[2] - b[0], b[3] - b[1], 1e-6)
        return [{"group": ops, "scale": k, "at": [at[0] - k * (b[0] + b[2]) / 2, at[1] - k * (b[1] + b[3]) / 2]}]


def _with_mood(ops, mood):
    out = []
    for o in ops:
        o = dict(o)
        if "face" in o:
            o["mood"] = mood
        if "group" in o:
            o["group"] = _with_mood(o["group"], mood)
        out.append(o)
    return out


# --- 節 -------------------------------------------------------------------
class Node:
    kind = "node"

    def __init__(self, spec, ctx, key):
        self.spec, self.ctx = spec, ctx
        self.id = spec.get("id")
        self.key = f"{ctx.seed}/{self.id}" if self.id else key
        self.strong = bool(spec.get("strong"))
        self.color = color_of(spec.get("color"), ctx)
        self.body = (0.0, 0.0, 0.0, 0.0)
        self.kids = []            # (節, x, y)
        self.x = self.y = 0.0     # 絶対位置（最後に決まる）
        self.extra = []           # 添えた言葉や吹き出し（(節, x, y)）
        self.cap = None
        self.cap_drop = 0.0
        self.solid = True         # 重なりを調べる対象か

    # 範囲
    @property
    def ext(self):
        b = self.body
        for n, x, y in self.extra + ([(self.cap, *self.cap_at())] if self.cap else []):
            b = g.union(b, g.shift(n.ext, x, y))
        return b

    def attach(self):
        """caption / says / thinks を付ける。"""
        s, c = self.spec, self.ctx
        if s.get("caption") not in (None, ""):
            size = s.get("caption_size", c.style["text"]["caption"])
            self.cap = Text({"type": "text", "text": s["caption"], "size": size, "strong": self.strong, "wrap": s.get("caption_wrap", 330)},
                            c, self.key + "/cap")
            self.cap_side = s.get("caption_side", "bottom")
        for kind, cls in (("says", Bubble), ("thinks", Thought)):
            v = s.get(kind)
            if v in (None, ""):
                continue
            v = v if isinstance(v, dict) else {"text": v}
            side = v.get("side", "top")
            b = cls({"type": "bubble", "size": c.style["text"]["caption"], "strong": False, **v}, c, f"{self.key}/{kind}")
            self._place_bubble(b, side, float(v.get("shift", 0)))
        return self

    def head(self):
        """吹き出しのしっぽが向く場所（口もと）と、頭の範囲。"""
        x0, y0, x1, y1 = self.body
        return ((x0 + x1) / 2, y0 + (y1 - y0) * 0.2), self.body

    def _place_bubble(self, b, side, shift):
        (hx, hy), hb = self.head()
        w, h = b.body[2] - b.body[0], b.body[3] - b.body[1]
        gap = 30 if not isinstance(b, Thought) else 50
        if side.startswith("top"):
            dx = {"top": 0.16, "top-left": -0.5, "top-right": 0.5}.get(side, 0.16)
            x = hx + dx * w + shift
            y = hb[1] - gap - h / 2
            tip = (hx + (4 if x >= hx else -4), hb[1] - 9)
            if side == "top-left":
                tip = (hb[0] + (hx - hb[0]) * 0.55, hb[1] + 1)
            elif side == "top-right":
                tip = (hb[2] - (hb[2] - hx) * 0.55, hb[1] + 1)
        elif side in ("right", "left"):
            sg = 1 if side == "right" else -1
            edge = hb[2] if sg > 0 else hb[0]
            x = edge + sg * (gap + w / 2)
            y = hy - 6 + shift
            tip = (edge + sg * 7, hy + 6)
        else:
            raise SpecError(f"吹き出しの side は top / top-left / top-right / left / right のどれかです: {side}")
        b.tail = (tip[0] - x, tip[1] - y)
        b.build()
        self.extra.append((b, x, y))

    def floor(self):
        """下の言葉を置く基準の高さ（吹き出しは、しっぽの先）。"""
        return max(self.body[3], self.reach[3]) if isinstance(self, Bubble) else self.body[3]

    def cap_at(self):
        x0, y0, x1, y1 = self.body
        y1 = self.floor()
        c = self.cap.body
        if self.cap_side == "top":
            return (x0 + x1) / 2, y0 - 16 - c[3]
        if self.cap_side == "right":
            return x1 + 20 - c[0], (y0 + y1) / 2
        if self.cap_side == "left":
            return x0 - 20 - c[2], (y0 + y1) / 2
        return (x0 + x1) / 2, y1 + 16 - c[1] + self.cap_drop

    # 位置を決めて、全部の節を集める
    def place(self, x, y, out):
        self.x, self.y = x, y
        out.append(self)
        for n, dx, dy in self.kids + self.extra + ([(self.cap, *self.cap_at())] if self.cap else []):
            n.place(x + dx, y + dy, out)

    def draw(self, pen):
        pass

    def outline(self):
        """矢印を止める輪郭（絶対位置の多角形）。"""
        x0, y0, x1, y1 = g.shift(self.body, self.x, self.y)
        return np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]], float)

    def texts(self):
        return []


def color_of(c, ctx):
    if c is None:
        return None
    from .pencil import hex_rgb
    names = {"red": "#c8453c", "赤": "#c8453c", "blue": "#3f6fb0", "青": "#3f6fb0", "green": "#4d8f57", "緑": "#4d8f57", "yellow": "#dba62c",
             "黄": "#dba62c", "orange": "#dd7d3a", "オレンジ": "#dd7d3a", "pink": "#dd7f9c", "ピンク": "#dd7f9c", "purple": "#7c62a8",
             "紫": "#7c62a8", "brown": "#8a5f43", "茶": "#8a5f43", "gray": "#8a8a8a", "グレー": "#8a8a8a", "lightblue": "#5fa8c8", "水色": "#5fa8c8"}
    c = names.get(c, c)
    if not (isinstance(c, str) and c.startswith("#") and len(c) in (4, 7)):
        raise SpecError(f"color \"{c}\" は使えません。#RRGGBB か {' '.join(k for k in names if k.isascii())} を書いてください")
    return hex_rgb(c)


class Text(Node):
    kind = "text"

    def __init__(self, spec, ctx, key):
        super().__init__(spec, ctx, key)
        t = ctx.style["text"]
        size = spec.get("size", "normal")
        size = {"normal": t["size"], "small": t["small"], "caption": t["caption"], "large": t["size"] * 1.25, "title": t["title"]}.get(size, size)
        self.size = float(size)
        self.block = ctx.shaper.layout(spec.get("text", ""), self.size, spec.get("wrap"), spec.get("align", "center"), self.strong)
        self.body = self.block.box()
        self.under = spec.get("underline", False)
        if self.under:
            self.body = (self.body[0], self.body[1], self.body[2], self.body[3] + 14)

    def draw(self, pen):
        pen.at(self.x, self.y, self.key)
        pen.color = self.color
        self.block.draw(pen, 0, 0, self.key)
        if self.under:
            b = self.block.box()
            pen.line([[b[0] - 4, b[3] + 9], [b[2] + 4, b[3] + 8]], self.key + "/u", wobble=0.9, free=True)
        pen.color = None

    def texts(self):
        return [self]


class Framed(Node):
    """中に言葉（または部品）を入れる形。"""

    pad = (30, 20)
    min = (0, 0)

    def __init__(self, spec, ctx, key):
        super().__init__(spec, ctx, key)
        self.label = None
        self.icon = None
        txt = spec.get("text")
        if txt not in (None, ""):
            self.label = Text({"type": "text", "text": txt, "size": spec.get("size", "normal"), "strong": self.strong,
                               "align": spec.get("align", "center"), "wrap": spec.get("wrap", 380)}, ctx, self.key + "/t")
            if self.strong and self.label.block.crushed:
                ctx.warn(f"「{txt}」は太くするとつぶれる字（{''.join(self.label.block.crushed)}）があるので、文字はふつうの太さにしました（そのままで大丈夫）")
        if spec.get("icon"):
            self.icon = Art({"type": spec["icon"], "scale": spec.get("icon_scale", 0.6), **(spec.get("icon_opts") or {})}, ctx, self.key + "/i")
        w, h = self.inner_size()
        self.w = float(spec.get("w", max(self.min[0], w + self.pad[0] * 2)))
        self.h = float(spec.get("h", max(self.min[1], h + self.pad[1] * 2)))
        if self.label and (w > self.w - 14 or h > self.h - 8):
            ctx.warn(f"文字のはみ出し: 「{short(txt)}」が枠より大きいです。w / h を消すか、言葉を短くしてください")
        self.body = (-self.w / 2, -self.h / 2, self.w / 2, self.h / 2)
        self._put_inside()

    def inner_size(self):
        w = h = 0.0
        if self.label:
            w, h = self.label.block.w, self.label.block.h
        if self.icon:
            b = self.icon.ext
            w, h = max(w, b[2] - b[0]), h + (b[3] - b[1]) + (12 if self.label else 0)
        return w, h

    def _put_inside(self):
        _, h = self.inner_size()
        y = -h / 2
        self.kids = []
        if self.icon:
            b = self.icon.ext
            self.kids.append((self.icon, -(b[0] + b[2]) / 2, y - b[1]))
            y += b[3] - b[1] + 12
        if self.label:
            self.kids.append((self.label, 0, y + self.label.block.h / 2))

    def path(self):
        r = float(self.spec.get("round", self.ctx.style["shape"]["radius"]))
        return art.rect_path(-self.w / 2, -self.h / 2, self.w, self.h, r, self.ctx.style, self.key)

    def draw(self, pen):
        pen.at(self.x, self.y, self.key)
        pen.color = self.color
        p = pen.loop_path(self.path(), self.key)
        self.drawn = p
        pen.hide(p)
        if self.spec.get("fill") in ("hatch", True, "斜線"):
            if self.label:
                self.ctx.warn(f"斜線で塗った枠に文字「{short(self.spec.get('text'))}」があります。読みにくいので、塗りか文字のどちらかにしてください")
            pen.hatch(p, self.key, self.strong)
        dash = self.spec.get("dash", False)
        pen.loop(p, self.key, self.strong, dash=dash)
        pen.color = None


class Box(Framed):
    kind = "box"


class Ellipse(Framed):
    kind = "ellipse"
    pad = (0, 0)

    def __init__(self, spec, ctx, key):
        self.circle = spec.get("type") in ("circle", "真丸")
        super().__init__(spec, ctx, key)

    def inner_size(self):
        return super().inner_size()

    def path(self):
        return art.ellipse_path(0, 0, self.w / 2, self.h / 2, self.ctx.style, self.key)

    def outline(self):
        return g.ellipse(self.x, self.y, self.w / 2, self.h / 2)


def make_ellipse(spec, ctx, key):
    spec = dict(spec)
    probe = Framed({k: v for k, v in spec.items() if k not in ("w", "h")}, ctx, key)
    w, h = probe.inner_size()
    circle = spec.get("type") in ("circle", "真丸")
    if circle:
        d = max(90.0, math.hypot(w, h) + 34)
        spec.setdefault("w", spec.get("h", d))
        spec.setdefault("h", spec["w"])
    else:
        spec.setdefault("w", max(120.0, w * 1.3 + 44))
        spec.setdefault("h", max(76.0, h * 1.35 + 40))
    return Ellipse(spec, ctx, key)


class Diamond(Framed):
    """ひし形（分かれ道）。"""
    kind = "diamond"

    def __init__(self, spec, ctx, key):
        spec = dict(spec)
        probe = Framed({k: v for k, v in spec.items() if k not in ("w", "h")}, ctx, key)
        w, h = probe.inner_size()
        spec.setdefault("w", max(150.0, w * 1.5 + 76))
        spec.setdefault("h", max(110.0, h * 1.6 + 70))
        super().__init__(spec, ctx, key)

    def path(self):
        w, h = self.w / 2, self.h / 2
        c = np.array([[0, -h], [w, 0], [0, h], [-w, 0]], float)
        out = []
        for i in range(4):
            a, b, d = c[i], c[(i + 1) % 4], c[(i + 2) % 4]
            u = (b - a) / np.hypot(*(b - a))
            v = (d - b) / np.hypot(*(d - b))
            r = 12
            out.append(np.linspace(a + u * r, b - u * r, 30))
            out.append(g.bezier(b - u * r, b - u * r * 0.4, b + v * r * 0.4, b + v * r, 10)[1:-1])
        p = np.concatenate(out)
        return np.concatenate([p, p[:1]])

    def outline(self):
        w, h = self.w / 2, self.h / 2
        return np.array([[0, -h], [w, 0], [0, h], [-w, 0], [0, -h]], float) + [self.x, self.y]


class Note(Framed):
    """付箋。右下の角がめくれている。"""
    kind = "note"
    pad = (34, 24)
    min = (120, 78)

    def draw(self, pen):
        pen.at(self.x, self.y, self.key)
        w, h = self.w / 2, self.h / 2
        c = min(30.0, h * 0.5)
        rs = g.rng_for(self.key, "note")
        j = lambda: rs.uniform(-1.4, 1.4)
        q = [(-w, -h + j()), (w, -h + j()), (w + j(), h - c), (w - c, h), (-w + j(), h)]
        pts = []
        for i in range(5):
            a, b = np.array(q[i]), np.array(q[(i + 1) % 5])
            L = np.hypot(*(b - a))
            t = np.linspace(0, 1, max(6, int(L / 5)))[:, None]
            n = np.array([-(b - a)[1], (b - a)[0]]) / max(L, 1e-6)
            pts.append((a + (b - a) * t + n * rs.uniform(-1, 1) * min(2.2, L * 0.008) * np.sin(np.pi * t))[:-1])
        p = np.concatenate(pts)
        pen.color = self.color
        path = pen.loop_path(np.concatenate([p, p[:1]]), self.key)
        pen.hide(path)
        pen.loop(path, self.key, self.strong)
        pen.line([[w - 1, h - c], [w - c + 2.5, h - c + 2.5], [w - c, h - 1]], self.key + "/fold", self.strong, wobble=0.4, taper=(0.3, 0.3))
        pen.color = None


class Bubble(Framed):
    """吹き出し。tail は、しっぽの先の位置（自分の中心から見た位置）。"""
    kind = "bubble"
    pad = (24, 16)

    def __init__(self, spec, ctx, key):
        super().__init__(spec, ctx, key)
        self.tail = tuple(spec["tail"]) if spec.get("tail") else (-self.w * 0.22, self.h / 2 + (46 if self.kind == "thought" else 30))
        self.build()

    def build(self):
        self.body = (-self.w / 2, -self.h / 2, self.w / 2, self.h / 2)
        tx, ty = self.tail
        self.reach = g.union(self.body, (tx, ty, tx, ty))

    @property
    def ext(self):
        return self.reach

    def path(self):
        w, h = self.w / 2, self.h / 2
        r = min(float(self.spec.get("round", 22)), h * 0.75, w * 0.75)
        p = art.rect_path(-w, -h, self.w, self.h, r, self.ctx.style, self.key)[:-1]
        tx, ty = self.tail
        # しっぽの付け根を、先にいちばん近い辺に開ける
        side = "b" if ty > h else "t" if ty < -h else "r" if tx > w else "l"
        base = 13.0
        if side in "bt":
            lim = w - r - base - 2
            cx = max(-lim, min(lim, tx * 0.72)) if lim > 0 else 0
            y = h if side == "b" else -h
            a, b = (cx + base, y), (cx - base, y)
            if side == "t":
                a, b = b, a
            near = (p[:, 1] * (1 if side == "b" else -1) > h - 6) & (np.abs(p[:, 0] - cx) < base)
        else:
            lim = h - r * 0.6 - base
            cy = max(-lim, min(lim, ty * 0.8)) if lim > 0 else 0
            x = w if side == "r" else -w
            a, b = (x, cy - base), (x, cy + base)
            if side == "l":
                a, b = b, a
            near = (p[:, 0] * (1 if side == "r" else -1) > w - 6) & (np.abs(p[:, 1] - cy) < base)
        idx = np.nonzero(near)[0]
        if len(idx) == 0:
            return np.concatenate([p, p[:1]])
        # 近い点のかたまりを、しっぽに置きかえる（始まりをずらして 1 続きにする）
        s = idx[0]
        if near[0] and near[-1]:
            s = np.nonzero(~near)[0][-1] + 1
        q = np.roll(p, -s, axis=0)
        k = int(near.sum())
        a, b = q[0], q[k - 1] if k > 1 else q[0]
        t = np.array([tx, ty])
        bend = lambda u, v, c: g.bezier(u, u + (v - u) * 0.35 + c, u + (v - u) * 0.7 + c, v, 14)
        n = np.array([-(t - a)[1], (t - a)[0]]) * 0.04
        tail = np.concatenate([bend(a, t, n), bend(t, b, n)[1:]])
        out = np.concatenate([tail, q[k:]])
        return np.concatenate([out, out[:1]])

    def outline(self):
        return Node.outline(self)


class Thought(Bubble):
    """考え中の吹き出し。もくもくした形と、小さい丸 2 つ。"""
    kind = "thought"
    pad = (44, 31)

    def path(self):
        w, h = self.w / 2, self.h / 2
        rs = g.rng_for(self.key, "cloud")
        per = math.pi * (3 * (w + h) - math.sqrt((3 * w + h) * (w + 3 * h)))
        n = int(np.clip(round(per / 78), 7, 14))
        ph = rs.rand() * 0.5
        # だ円の上に等間隔で谷を置き、谷と谷の間をふくらませる
        e = g.resample(g.ellipse(0, 0, w * 0.93, h * 0.9, 0, 360, 200), 1.0)
        m = len(e) - 1
        val = [e[int(((i + ph + rs.uniform(-0.09, 0.09)) / n % 1) * m)] for i in range(n)]
        out = []
        for i in range(n):
            a, b = val[i], val[(i + 1) % n]
            d = b - a
            nor = np.array([d[1], -d[0]])
            L = np.hypot(*d)
            k = 0.42 + rs.uniform(-0.03, 0.05)
            out.append(g.bezier(a, a + nor * k + d * 0.02, b + nor * k - d * 0.02, b, max(10, int(L / 3)))[:-1])
        p = np.concatenate(out)
        return np.concatenate([p, p[:1]])

    def draw(self, pen):
        super().draw(pen)
        tx, ty = self.tail
        t = np.array([tx, ty])
        c = np.array([np.clip(tx, -self.w / 2, self.w / 2) * 0.62, np.clip(ty, -self.h / 2, self.h / 2)])
        # もくもくの外へ出た所から、口もとへ向かって 2 つ並べる
        u = (t - c) / max(np.hypot(*(t - c)), 1e-6)
        out = max(0.0, float(((self.drawn - c) @ u)[np.abs((self.drawn - c) @ np.array([-u[1], u[0]])) < 9].max(initial=0.0)))
        c = c + u * (out + 11)
        for i, (f, r) in enumerate(((0.0, 6.5), (0.92, 3.8))):
            q = c + (t - c) * f
            p = pen.loop_path(g.ellipse(q[0], q[1], r * 1.12, r), f"{self.key}/o{i}")
            pen.hide(p)
            pen.loop(p, f"{self.key}/o{i}", shut=True)


class Line(Node):
    kind = "line"

    def __init__(self, spec, ctx, key):
        super().__init__(spec, ctx, key)
        n = float(spec.get("length", 400))
        self.vert = spec.get("dir") in ("v", "縦", "vertical")
        self.auto = "length" not in spec
        self.set(n)
        self.solid = False

    def set(self, n):
        self.n = n
        self.body = (-3, -n / 2, 3, n / 2) if self.vert else (-n / 2, -3, n / 2, 3)

    def draw(self, pen):
        pen.at(self.x, self.y, self.key)
        n = self.n / 2
        q = [[0, -n], [0, n]] if self.vert else [[-n, 0], [n, 0]]
        if self.spec.get("dash"):
            pen.dashes(q, self.key, self.strong)
        else:
            pen.line(q, self.key, self.strong, width=None if self.strong else pen.width() * 0.8, free=True, wobble=1.1)


class Space(Node):
    def __init__(self, spec, ctx, key):
        super().__init__(spec, ctx, key)
        w, h = float(spec.get("w", 40)), float(spec.get("h", 40))
        self.body = (-w / 2, -h / 2, w / 2, h / 2)
        self.solid = False


class Art(Node):
    """イラスト部品。"""
    kind = "art"
    HEAD = {"person": 44, "cat": 43, "dog": 42, "bear": 44, "bird": 40, "rabbit": 40, "penguin": 42, "frog": 46, "kari": 46, "robot": 47,
            "ghost": 43}

    def __init__(self, spec, ctx, key):
        super().__init__(spec, ctx, key)
        name = spec["type"]
        if name == "art":
            name = spec.get("name", "")
        self.name = name
        opts = {k: v for k, v in spec.items() if k not in COMMON}
        ops = ctx.part_ops(name, opts) if "draw" not in spec else spec["draw"]
        base = 1.15 if parts.resolve(name) == "person" and name not in ctx.defs else 1.0
        k = float(spec.get("scale", 1.0)) * base
        self.k = k
        m = Mat.make(scale=k, rotate=float(spec.get("rotate", 0)), flip=bool(spec.get("flip")))
        prims = art.compile_ops(ops, ctx, m, self.key, self.strong, self.color)
        b = art.prims_box(prims)
        self.origin = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
        self.prims = prims
        if spec.get("mood") is not None and name not in ctx.defs and "draw" not in spec:
            same = {k: v for k, v in opts.items() if k != "mood"}
            if ctx.part_ops(name, {**same, "mood": "happy"}) == ctx.part_ops(name, {**same, "mood": "sad"}):
                ctx.warn(f"部品 \"{name}\" には顔が付きません（mood は無視しました）")
        self.body = g.shift(b, -self.origin[0], -self.origin[1])

    def head(self):
        key = parts.resolve(self.name) if self.name not in self.ctx.defs else None
        r = self.HEAD.get(key)
        if r is None:
            return super().head()
        r *= self.k
        cx, cy = -self.origin[0], -self.origin[1]
        top = min(self.body[1], cy - r)
        return (cx, cy + r * 0.3), (cx - r, top, cx + r, cy + r)

    def draw(self, pen):
        pen.at(self.x - self.origin[0], self.y - self.origin[1], self.key)
        art.draw_prims(self.prims, pen)


# --- 画面のラフ用 ------------------------------------------------------------
class Button(Framed):
    pad = (26, 12)

    def __init__(self, spec, ctx, key):
        super().__init__({"size": ctx.style["text"]["caption"], **spec}, ctx, key)

    def path(self):
        return art.rect_path(-self.w / 2, -self.h / 2, self.w, self.h, self.h * 0.45, self.ctx.style, self.key)


class Input(Framed):
    def __init__(self, spec, ctx, key):
        super().__init__({"w": 260, "h": 52, "size": ctx.style["text"]["small"], "align": "left", **spec}, ctx, key)
        if self.label:
            self.kids = [(self.label, -self.w / 2 + 18 + self.label.block.w / 2, 0)]

    def path(self):
        return art.rect_path(-self.w / 2, -self.h / 2, self.w, self.h, 9, self.ctx.style, self.key)


class ImageBox(Framed):
    """画像が入る場所。"""

    def __init__(self, spec, ctx, key):
        super().__init__({"w": 200, "h": 130, **spec}, ctx, key)

    def draw(self, pen):
        super().draw(pen)
        if self.label:
            return
        w, h = self.w / 2, self.h / 2
        b = pen.width() * 0.8
        pen.line([[-w + 12, h - 12], [-w * 0.35, -h * 0.05], [0, h * 0.42], [w * 0.36, h * 0.02], [w - 12, h - 12]], self.key + "/m", width=b, wobble=0.5)
        p = pen.loop_path(g.ellipse(w * 0.42, -h * 0.42, h * 0.17, h * 0.17), self.key + "/s")
        pen.loop(p, self.key + "/s", width=b, shut=True)


class Lines(Node):
    """文章が入る場所（横線）。"""

    def __init__(self, spec, ctx, key):
        super().__init__(spec, ctx, key)
        self.n = int(spec.get("n", 3))
        self.w = float(spec.get("w", 200))
        h = (self.n - 1) * 20 + 6
        self.body = (-self.w / 2, -h / 2, self.w / 2, h / 2)

    def draw(self, pen):
        pen.at(self.x, self.y, self.key)
        for i in range(self.n):
            y = self.body[1] + 3 + i * 20
            e = self.w / 2 if i < self.n - 1 or self.n == 1 else self.w * 0.12
            pen.line([[-self.w / 2, y], [e, y]], f"{self.key}/{i}", width=pen.width() * 0.8, wobble=0.6)


# --- 入れ物 -------------------------------------------------------------------
class Container(Node):
    kind = "container"

    def __init__(self, spec, ctx, key):
        super().__init__(spec, ctx, key)
        self.solid = False
        items = spec.get("items", [])
        if not isinstance(items, list):
            raise SpecError(f"items は [ ] の並びで書いてください: {spec.get('type')}")
        counts = {}
        self.items = []
        # 枠の無い入れ物を太くしたら、中の部品もまとめて太くする
        spread = self.strong and (not isinstance(self, (Group, Panels)) or spec.get("frame") == "none")
        for it in items:
            if isinstance(it, str):
                it = {"type": "text", "text": it}
            if not isinstance(it, dict):
                raise SpecError(f"items の中は {{...}} か文字だけです: {it!r}")
            if spread:
                it = {"strong": True, **it}
            # 中身から決まる名前にするので、間に部品を足しても、ほかの部品の線は変わらない
            sig = f"{it.get('type')}:{it.get('text') or it.get('caption') or it.get('says') or it.get('title') or ''}"
            counts[sig] = counts.get(sig, 0) + 1
            self.items.append(build(it, ctx, f"{self.key}>{sig}#{counts[sig]}"))
        self.arrange()

    def arrange(self):
        raise NotImplementedError

    def bounds(self):
        b = g.union(*[g.shift(n.ext, x, y) for n, x, y in self.kids]) if self.kids else (0, 0, 0, 0)
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        self.kids = [(n, x - cx, y - cy) for n, x, y in self.kids]
        self.body = g.shift(b, -cx, -cy)


def ids_in(node, out=None):
    out = [] if out is None else out
    if node.id:
        out.append(node.id)
    for n in getattr(node, "items", []) or [k[0] for k in node.kids]:
        ids_in(n, out)
    return out


def link_gap(a, b, ctx, axis, base):
    """a と b の間に矢印があるときに必要なすき間。"""
    ia, ib = set(ids_in(a)), set(ids_in(b))
    need = base
    t = ctx.style["text"]
    for l in ctx.links:
        f, to = l.get("from"), l.get("to")
        if (f in ia and to in ib) or (f in ib and to in ia):
            need = max(need, 118 if axis == "x" else 92)
            if l.get("label"):
                blk = ctx.shaper.layout(l["label"], float(l.get("size", t["caption"])), l.get("wrap", 260))
                need = max(need, blk.w + 62 if axis == "x" else blk.h + 74)
    return need


def align_captions(nodes):
    """横に並んだ部品の下の言葉を、同じ高さにそろえる。"""
    cap = [(n, y) for n, y in nodes if n.cap is not None and n.cap_side == "bottom"]
    if len(cap) < 2:
        return
    low = max(y + n.floor() for n, y in cap)
    top = [n.cap.body[1] for n, _ in cap]
    for n, y in cap:
        n.cap_drop = low - (y + n.floor())
    m = min(top)
    for (n, y), t in zip(cap, top):      # 行数が違っても、1 行目をそろえる
        n.cap_drop += t - m


class Row(Container):
    kind = "row"

    def arrange(self):
        s = self.spec
        items = self.items
        wrap = s.get("wrap")
        maxw = self.ctx.style["output"]["max_width"]
        if wrap is None or wrap == "auto":
            widths = [n.ext[2] - n.ext[0] for n in items]
            total = sum(widths) + sum(self._gap(items[i], items[i + 1]) for i in range(len(items) - 1))
            wrap = None
            if s.get("wrap") == "auto" and total > maxw and len(items) > 3:
                wrap = math.ceil(len(items) / math.ceil(total / maxw))
        if wrap:
            self._rows(items, int(wrap))
        else:
            self.kids = self._line(items)
        self.bounds()

    def _gap(self, a, b):
        return link_gap(a, b, self.ctx, "x", float(self.spec.get("gap", 64)))

    def _line(self, items, reverse=False):
        al = self.spec.get("align", "center")
        ys = []
        for n in items:
            b = n.body
            ys.append({"center": -(b[1] + b[3]) / 2, "bottom": -b[3], "top": -b[1]}.get(al))
            if ys[-1] is None:
                raise SpecError(f"align は center / bottom / top のどれかです: {al}")
        align_captions(list(zip(items, ys)))
        out, x = [], 0.0
        prev = None
        seq = list(zip(items, ys))
        for n, y in (reversed(seq) if reverse else seq):
            if isinstance(n, Line) and n.vert and n.auto:
                hs = [g.shift(m.ext, 0, yy) for m, yy in zip(items, ys) if m is not n]
                n.set(max(b[3] for b in hs) - min(b[1] for b in hs))
                y = (max(b[3] for b in hs) + min(b[1] for b in hs)) / 2
            e = n.ext
            if prev is not None:
                x += self._gap(prev, n)
            out.append((n, x - e[0], y))
            x += e[2] - e[0]
            prev = n
        return out

    def _rows(self, items, n):
        snake = self.spec.get("snake", bool(self.ctx.links))
        rows = [items[i:i + n] for i in range(0, len(items), n)]
        y, out = 0.0, []
        lines = []
        for i, r in enumerate(rows):
            lines.append(self._line(r, reverse=snake and i % 2 == 1))
        # 列の幅をそろえて、縦の矢印がまっすぐ下りるようにする
        cols = [0.0] * n
        for i, ln in enumerate(lines):
            for j, (m, x, _) in enumerate(ln):
                c = j if not (snake and i % 2 == 1) else n - len(ln) + j
                cols[c] = max(cols[c], m.ext[2] - m.ext[0])
        gap = max([self._gap(a, b) for r in rows for a, b in zip(r, r[1:])] or [64])
        xs = np.cumsum([0] + [c + gap for c in cols])[:-1] + np.array(cols) / 2
        for i, ln in enumerate(lines):
            box = g.union(*[g.shift(m.ext, 0, yy) for m, _, yy in ln])
            if i:
                y += max(float(self.spec.get("row_gap", 84)), 84) - box[1]
            else:
                y -= box[1]
            for j, (m, _, yy) in enumerate(ln):
                c = j if not (snake and i % 2 == 1) else n - len(ln) + j
                out.append((m, xs[c] - (m.body[0] + m.body[2]) / 2, y + yy))
            y += box[3]
        self.kids = out


class Col(Container):
    kind = "col"

    def arrange(self):
        s = self.spec
        al = s.get("align", "center")
        items = self.items
        y, prev, out = 0.0, None, []
        width = max([n.ext[2] - n.ext[0] for n in items if not (isinstance(n, Line) and n.auto)] or [300])
        for n in items:
            if isinstance(n, Line) and not n.vert and n.auto:
                n.set(width * (0.96 if al == "center" else 1.0))
            e = n.ext
            if prev is not None:
                y += link_gap(prev, n, self.ctx, "y", float(s.get("gap", 46)))
            if al == "left":
                x = -e[0]
            elif al == "right":
                x = -e[2]
            elif al == "center":
                x = -(n.body[0] + n.body[2]) / 2
            else:
                raise SpecError(f"縦の align は center / left / right のどれかです: {al}")
            out.append((n, x, y - e[1]))
            y += e[3] - e[1]
            prev = n
        self.kids = out
        self.bounds()


class Grid(Container):
    kind = "grid"

    def arrange(self):
        s = self.spec
        n = int(s.get("cols", 3))
        rows = [self.items[i:i + n] for i in range(0, len(self.items), n)]
        gx, gy = float(s.get("gap", 64)), float(s.get("row_gap", s.get("gap", 56)))
        cw = [max(r[c].ext[2] - r[c].ext[0] for r in rows if c < len(r)) for c in range(min(n, len(self.items)))]
        for r in rows:
            for a, b in zip(r, r[1:]):
                gx = max(gx, link_gap(a, b, self.ctx, "x", gx))
        if s.get("equal", False):
            cw = [max(cw)] * len(cw)
        xs = np.cumsum([0] + [w + gx for w in cw])[:-1] + np.array(cw) / 2
        y, out = 0.0, []
        al = s.get("align", "bottom" if all(isinstance(m, Art) for m in self.items) else "center")
        if al not in ("center", "bottom", "top"):
            raise SpecError(f"align は center / bottom / top のどれかです: {al}")
        for k, r in enumerate(rows):
            ys = [{"center": -(m.body[1] + m.body[3]) / 2, "bottom": -m.body[3], "top": -m.body[1]}[al] for m in r]
            align_captions(list(zip(r, ys)))
            box = g.union(*[g.shift(m.ext, 0, yy) for m, yy in zip(r, ys)])
            if k:
                for a in rows[k - 1]:
                    for b in r:
                        gy = max(gy, link_gap(a, b, self.ctx, "y", gy))
                y += gy
            y -= box[1]
            for c, (m, yy) in enumerate(zip(r, ys)):
                out.append((m, xs[c] - (m.ext[0] + m.ext[2]) / 2, y + yy))
            y += box[3]
        self.kids = out
        self.bounds()


class Cycle(Container):
    """丸く並べる。最初の部品が上、時計回り。center に真ん中の部品を置ける。"""
    kind = "cycle"

    def arrange(self):
        s = self.spec
        n = len(self.items)
        if n < 2:
            raise SpecError("cycle には 2 つ以上の部品が必要です")
        size = max(max(m.ext[2] - m.ext[0], m.ext[3] - m.ext[1]) for m in self.items)
        gap = float(s.get("gap", 110))
        r = max((size + gap) / 2 / math.sin(math.pi / n), 120 if n > 2 else (size + gap) / 2)
        mid = None
        if s.get("center"):
            c = s["center"]
            c = {"type": "text", "text": c} if isinstance(c, str) else c
            mid = build(c, self.ctx, self.key + ">center")
            e = mid.ext
            r = max(r, math.hypot(e[2] - e[0], e[3] - e[1]) / 2 + size / 2 + 34)
        rx, ry = float(s.get("rx", r * 1.06)), float(s.get("ry", r * 0.94))
        out = []
        for i, m in enumerate(self.items):
            t = math.tau * i / n - math.pi / 2 + math.radians(float(s.get("start", 0)))
            out.append((m, rx * math.cos(t) - (m.body[0] + m.body[2]) / 2, ry * math.sin(t) - (m.body[1] + m.body[3]) / 2))
        # 部品どうしをつなぐ矢印（links が無くても自動でつなぐ）
        self.auto = bool(s.get("arrows", True))
        if mid:
            out.append((mid, -(mid.body[0] + mid.body[2]) / 2, -(mid.body[1] + mid.body[3]) / 2))
            self.items.append(mid)
        self.ring = (rx, ry, n)
        self.kids = out
        self.bounds()
        c0 = self.kids[0]
        self.mid = (c0[1] - (rx * math.cos(-math.pi / 2 + math.radians(float(s.get("start", 0)))) - (c0[0].body[0] + c0[0].body[2]) / 2),
                    c0[2] - (ry * math.sin(-math.pi / 2 + math.radians(float(s.get("start", 0)))) - (c0[0].body[1] + c0[0].body[3]) / 2))


class Tree(Container):
    """階層。items の中の部品に children を書くと、下にぶら下がる。"""
    kind = "tree"

    def __init__(self, spec, ctx, key):
        self.edges = []
        super().__init__({**spec, "items": []}, ctx, key)
        roots = spec.get("items", [])
        self.spec = spec
        gx, gy = float(spec.get("gap", 52)), float(spec.get("row_gap", 92))
        level = {}

        def make(it, k, depth):
            it = {"type": "box", "text": it} if isinstance(it, str) else dict(it)
            it.setdefault("type", "box")
            ch = it.pop("children", [])
            node = build(it, ctx, k)
            self.items.append(node)
            level[depth] = max(level.get(depth, 0), node.ext[3] - node.ext[1])
            return node, [make(c, f"{k}.{i}", depth + 1) for i, c in enumerate(ch)]

        trees = [make(it, f"{self.key}>{i}", 0) for i, it in enumerate(roots)]
        tops, y = {}, 0.0
        for d in sorted(level):
            tops[d] = y
            y += level[d] + gy

        def width(t):
            n, ch = t
            w = n.ext[2] - n.ext[0]
            return max(w, sum(width(c) for c in ch) + gx * (len(ch) - 1)) if ch else w

        def put(t, x, d):
            n, ch = t
            w = width(t)
            total = sum(width(c) for c in ch) + gx * (len(ch) - 1) if ch else 0
            self.kids.append((n, x + w / 2 - (n.body[0] + n.body[2]) / 2, tops[d] - n.ext[1]))
            cx = x + (w - total) / 2
            for c in ch:
                put(c, cx, d + 1)
                self.edges.append((n, c[0]))
                cx += width(c) + gx

        x = 0.0
        for t in trees:
            put(t, x, 0)
            x += width(t) + gx * 1.4
        self.bounds()

    def arrange(self):
        self.kids = []

    def draw(self, pen):
        for a, b in self.edges:
            p0 = (a.x + (a.body[0] + a.body[2]) / 2, a.y + a.ext[3] + 8)
            p1 = (b.x + (b.body[0] + b.body[2]) / 2, b.y + b.ext[1] - 8)
            if a.cap is None and not a.extra:
                p0 = (p0[0], a.y + a.body[3] + 4)
            pen.at(p0[0], p0[1], f"{self.key}/{a.key}/{b.key}")
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            strong = a.strong and b.strong
            pen.line(g.bezier((0, 0), (0, dy * 0.55), (dx, dy * 0.45), (dx, dy), 40), f"{self.key}/{a.key}/{b.key}", strong, wobble=0.6)


class Free(Container):
    """自由に置く。at は、その入れ物の中での位置（中心。anchor で変えられる）。"""
    kind = "free"

    def arrange(self):
        order = sorted(range(len(self.items)), key=lambda i: (self.items[i].spec.get("z", 0), i))
        out = []
        for i in order:
            n = self.items[i]
            x, y = art._nums(n.spec.get("at", (0, 0)), 2, "at")
            b, an = n.body, n.spec.get("anchor", "center")
            dx = {"left": -b[0], "right": -b[2]}.get(an.split("-")[-1], -(b[0] + b[2]) / 2)
            dy = {"top": -b[1], "bottom": -b[3]}.get(an.split("-")[0], -(b[1] + b[3]) / 2)
            out.append((n, x + dx, y + dy))
        self.kids = out
        self.bounds()


class Timeline(Container):
    """時系列。1 本の線の上に、点と日時と言葉を並べる。"""
    kind = "timeline"

    def __init__(self, spec, ctx, key):
        self.marks = []
        items = []
        for it in spec.get("items", []):
            it = {"text": it} if isinstance(it, str) else dict(it)
            items.append(it)
        self.raw = items
        super().__init__({**spec, "items": []}, ctx, key)

    def arrange(self):
        c, s = self.ctx, self.spec
        t = c.style["text"]
        cols = []
        for i, it in enumerate(self.raw):
            k = f"{self.key}>{it.get('time', '')}{it.get('text', '')}{i}"
            strong = bool(it.get("strong"))
            time = Text({"text": it.get("time", ""), "size": t["caption"], "strong": strong}, c, k + "/time") if it.get("time") else None
            text = Text({"text": it.get("text", ""), "size": it.get("size", t["caption"]), "wrap": it.get("wrap", 220), "strong": strong}, c, k + "/text") if it.get("text") else None
            pic = None
            if it.get("art"):
                a = it["art"]
                a = {"type": a} if isinstance(a, str) else dict(a)
                pic = build(a, c, k + "/art")
                tall = pic.body[3] - pic.body[1]
                if "scale" not in a and tall > 128:      # 人だけ大きくならないように、背をそろえる
                    pic = build({**a, "scale": 128 / tall}, c, k + "/art")
            cols.append((time, text, pic, strong, max([n.ext[2] - n.ext[0] for n in (time, text, pic) if n] or [60])))
        x, out = 0.0, []
        gap = float(s.get("gap", 56))
        for i, (time, text, pic, strong, w) in enumerate(cols):
            cx = x + w / 2
            if pic:
                out.append((pic, cx - (pic.ext[0] + pic.ext[2]) / 2, -34 - pic.ext[3]))
            y = 34
            if time:
                out.append((time, cx, y - time.body[1]))
                y += time.body[3] - time.body[1] + 12
            if text:
                out.append((text, cx, y - text.body[1]))
            self.marks.append((cx, strong))
            x += w + gap
        self.items = [n for n, _, _ in out]
        self.kids = out
        b = g.union((-30, -12, x - gap + 44, 12), *[g.shift(n.ext, a, b) for n, a, b in out])
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        self.kids = [(n, a - cx, b2 - cy) for n, a, b2 in out]
        self.marks = [(m - cx, st) for m, st in self.marks]
        self.axis = (-30 - cx, x - gap + 44 - cx, -cy)
        self.body = g.shift(b, -cx, -cy)

    def draw(self, pen):
        pen.at(self.x, self.y, self.key)
        a, b, y = self.axis
        pen.line([[a, y], [b, y]], self.key + "/axis", free=False)
        arrow_head(pen, [b, y], [1, 0], self.key + "/axis", False)
        for i, (x, st) in enumerate(self.marks):
            p = pen.loop_path(g.ellipse(x, y, 9.5 if st else 7.5, 9.5 if st else 7.5), f"{self.key}/m{i}")
            pen.hide(p)
            if st:
                pen.hatch(p, f"{self.key}/m{i}", density=1.8, inset=0.4)
            pen.loop(p, f"{self.key}/m{i}", st, shut=True)


class Group(Container):
    """点線の囲み。title を書くと、左上に見出しが付く。"""
    kind = "group"

    def arrange(self):
        s = self.spec
        inner_type = s.get("layout", "row")
        cls = {"row": Row, "col": Col, "grid": Grid, "free": Free, "cycle": Cycle}.get(CONTAINERS.get(inner_type))
        if cls is None:
            raise SpecError(f"group の layout は row / col / grid / free / cycle のどれかです: {inner_type}")
        inner = cls.__new__(cls)
        Node.__init__(inner, {**s, "id": None, "strong": False}, self.ctx, self.key + ">in")
        inner.solid = False
        inner.items = self.items
        inner.arrange()
        self.inner = inner
        px, py = s.get("pad", [40, 34])
        b = inner.body
        w, h = b[2] - b[0] + px * 2, b[3] - b[1] + py * 2
        self.title = None
        top = 0.0
        if s.get("title"):
            self.title = Text({"text": s["title"], "size": s.get("title_size", self.ctx.style["text"]["caption"]), "strong": self.strong}, self.ctx, self.key + "/title")
            top = self.title.block.h + 8
            w = max(w, self.title.block.w + px * 2)
        w, h = max(w, float(s.get("w", 0))), max(h + top, float(s.get("h", 0)))
        self.body = (-w / 2, -h / 2, w / 2, h / 2)
        self.kids = [(inner, -(b[0] + b[2]) / 2, top / 2 - (b[1] + b[3]) / 2)]
        if self.title:
            self.kids.append((self.title, -w / 2 + px * 0.7 + self.title.block.w / 2, -h / 2 + 18 + self.title.block.h / 2))

    def place(self, x, y, out):
        super().place(x, y, out)

    def draw(self, pen):
        pen.at(self.x, self.y, self.key)
        x0, y0, x1, y1 = self.body
        p = art.rect_path(x0, y0, x1 - x0, y1 - y0, 24, self.ctx.style, self.key)
        path = pen.loop_path(p, self.key)
        if self.spec.get("frame", "dash") == "none":
            return
        pen.loop(path, self.key, self.strong, dash=self.spec.get("frame", "dash") == "dash")


class Window(Group):
    """ブラウザやアプリの画面。"""

    def arrange(self):
        self.spec = {"layout": "col", "pad": [34, 30], "gap": 24, **{k: v for k, v in self.spec.items() if k != "title"}}
        self.label = self.spec.get("url")
        super().arrange()
        x0, y0, x1, y1 = self.body
        self.bar = 48
        self.body = (x0, y0 - self.bar / 2, x1, y1 + self.bar / 2)
        self.kids = [(n, x, y + self.bar / 2) for n, x, y in self.kids]
        if self.label:
            t = Text({"text": self.label, "size": 28}, self.ctx, self.key + "/url")
            self.kids.append((t, 22, self.body[1] + self.bar / 2 + 1))

    def draw(self, pen):
        pen.at(self.x, self.y, self.key)
        x0, y0, x1, y1 = self.body
        path = pen.loop_path(art.rect_path(x0, y0, x1 - x0, y1 - y0, 16, self.ctx.style, self.key), self.key)
        pen.hide(path)
        pen.loop(path, self.key, self.strong)
        pen.line([[x0 + 1, y0 + self.bar], [x1 - 1, y0 + self.bar]], self.key + "/bar", width=pen.width() * 0.85, wobble=0.6)
        for i in range(2):
            c = pen.loop_path(g.ellipse(x0 + 24 + i * 19, y0 + self.bar / 2, 5, 5), f"{self.key}/o{i}")
            pen.loop(c, f"{self.key}/o{i}", shut=True, width=pen.width() * 0.8)
        r = art.rect_path(x0 + 64, y0 + 9, x1 - x0 - 84, self.bar - 18, 11, self.ctx.style, self.key + "/url")
        pen.loop(pen.loop_path(r, self.key + "/url"), self.key + "/url", width=pen.width() * 0.8, shut=True)


class Screen(Group):
    """スマホの画面。"""

    def arrange(self):
        self.spec = {"layout": "col", "pad": [30, 26], "gap": 22, **{k: v for k, v in self.spec.items() if k != "title"}}
        super().arrange()
        x0, y0, x1, y1 = self.body
        h = max(y1 - y0 + 92, (x1 - x0) * 1.5)
        dy = 0.0
        self.body = (x0, -h / 2, x1, h / 2)
        self.kids = [(n, x, y + dy) for n, x, y in self.kids]

    def draw(self, pen):
        pen.at(self.x, self.y, self.key)
        x0, y0, x1, y1 = self.body
        path = pen.loop_path(art.rect_path(x0, y0, x1 - x0, y1 - y0, 30, self.ctx.style, self.key), self.key)
        pen.hide(path)
        pen.loop(path, self.key, self.strong)
        pen.line([[-22, y0 + 21], [22, y0 + 21]], self.key + "/sp", width=pen.width() * 0.85, wobble=0.4)
        pen.loop(pen.loop_path(g.ellipse(0, y1 - 23, 8.5, 8.5), self.key + "/h"), self.key + "/h", shut=True, width=pen.width() * 0.85)


class Panels(Container):
    """コマ割り。どのコマも同じ幅で、高さは段ごとにそろえる。items の各コマは {title, layout, items, text}。"""
    kind = "panels"

    def __init__(self, spec, ctx, key):
        items = []
        for i, it in enumerate(spec.get("items", [])):
            it = dict(it)
            it.setdefault("type", "free")
            items.append(it)
        self.raw = items
        super().__init__({**spec, "items": []}, ctx, key)

    def arrange(self):
        s, c = self.spec, self.ctx
        t = c.style["text"]
        n = len(self.raw)
        if not n:
            raise SpecError("panels の items にコマを書いてください")
        cols = int(s.get("cols", 2 if n in (2, 4) else n if n < 4 else 2))
        px, py = s.get("pad", [38, 34])
        cells = []
        for i, it in enumerate(self.raw):
            k = f"{self.key}>{i}"
            title = Text({"text": it["title"], "size": it.get("title_size", t["caption"]), "strong": False}, c, k + "/title") if it.get("title") else None
            foot = Text({"text": it["text"], "size": it.get("size", t["caption"]), "wrap": it.get("wrap", 420), "strong": bool(it.get("strong"))},
                        c, k + "/text") if it.get("text") else None
            inner = build({"type": it["type"], **{q: v for q, v in it.items() if q not in ("title", "text", "size", "title_size", "wrap", "type", "strong")}},
                          c, k + "/in")
            cells.append((title, inner, foot, bool(it.get("strong")), it.get("align", "center")))
        w = max(max(m.ext[2] - m.ext[0] for m in (a, b, f) if m) for a, b, f, _, _ in cells) + px * 2
        ht = max([a.block.h + 20 for a, *_ in cells if a] or [0])
        hf = max([f.block.h + 20 for _, _, f, *_ in cells if f] or [0])
        rows = [cells[i:i + cols] for i in range(0, n, cols)]
        # 高さは段ごとに決める（段の中ではそろえる）。h を書けば全部その高さ
        hs = [max(max(b.ext[3] - b.ext[1] for _, b, *_ in r) + ht + hf + py * 2, float(s.get("h", 0))) for r in rows]
        w = max(w, float(s.get("w", 0)))
        gap = float(s.get("gap", 26))
        W, H = min(cols, n) * (w + gap) - gap, sum(hs) + gap * (len(rows) - 1)
        self.cells, self.kids, self.items = [], [], []
        top = -H / 2
        for r, h in zip(rows, hs):
            left = -(len(r) * (w + gap) - gap) / 2 if s.get("center_last") else -W / 2
            cy = top + h / 2
            for j, (a, b, f, strong, al) in enumerate(r):
                cx = left + w / 2 + j * (w + gap)
                self.cells.append((cx, cy, w, h, strong))
                if a:
                    self.kids.append((a, cx - w / 2 + 24 + a.block.w / 2, cy - h / 2 + 20 + a.block.h / 2))
                base = cy + h / 2 - py - hf                         # 絵の足元をそろえる
                e = b.ext
                self.kids.append((b, cx - (e[0] + e[2]) / 2, base - e[3] if al != "middle" else cy + (ht - hf) / 2 - (e[1] + e[3]) / 2))
                if f:
                    self.kids.append((f, cx, cy + h / 2 - py * 0.75 - f.block.h / 2))
                self.items += [m for m in (a, b, f) if m]
            top += h + gap
        self.body = (-W / 2, -H / 2, W / 2, H / 2)

    def draw(self, pen):
        for i, (x, y, w, h, st) in enumerate(self.cells):
            k = f"{self.key}/p{i}"
            pen.at(self.x + x, self.y + y, k)
            p = art.rect_path(-w / 2, -h / 2, w, h, 9, self.ctx.style, k)
            path = pen.loop_path(p, k)
            pen.loop(path, k, st)


def arrow_head(pen, tip, d, key, strong, size=None):
    """「く」の字の矢先。やわらかい曲線で描き、塗らない。"""
    st = pen.st["arrow"]
    rs = g.rng_for(key, "head")
    n = (st["head"] if size is None else size) * (1.16 if strong else 1.0)
    d = np.array(d, float) / max(np.hypot(*d), 1e-9)
    q = np.array([-d[1], d[0]])
    tip = np.array(tip, float)
    la, lb = n * rs.uniform(0.94, 1.1), n * rs.uniform(0.94, 1.1)
    wa, wb = rs.uniform(0.7, 0.8), rs.uniform(0.7, 0.8)
    a = tip - d * la + q * la * wa
    b = tip - d * lb - q * lb * wb
    c1 = g.bezier(a, a + d * la * 0.3 - q * la * wa * 0.42, tip - d * la * 0.36 + q * la * 0.13, tip, 16)
    c2 = g.bezier(tip, tip - d * lb * 0.36 - q * lb * 0.13, b + d * lb * 0.3 + q * lb * wb * 0.42, b, 16)
    pen.line(np.concatenate([c1, c2[1:]]), key + "/head", strong, wobble=0.3, taper=(0.75, 0.85), round_px=1.3)


def short(s, n=14):
    s = str(s or "").replace("\n", " ")
    return s if len(s) <= n else s[:n] + "…"


def build(spec, ctx, key):
    if isinstance(spec, str):
        spec = {"type": "text", "text": spec}
    if not isinstance(spec, dict):
        raise SpecError(f"部品は {{...}} の形で書いてください: {spec!r}")
    t = spec.get("type")
    if t is None:
        if "draw" in spec:
            t = "art"
        elif "text" in spec:
            t = "text"
        else:
            raise SpecError(f"type がありません: {short(spec, 60)}")
        spec = {**spec, "type": t}
    if t in ctx.defs or (t == "tree" and "items" not in spec):       # items の無い tree は、木の絵
        node = Art(spec, ctx, key)
    elif t in CONTAINERS:
        node = {"row": Row, "col": Col, "grid": Grid, "cycle": Cycle, "tree": Tree, "free": Free, "panels": Panels,
                "timeline": Timeline}[CONTAINERS[t]](spec, ctx, key)
    elif t in SHAPES:
        k = SHAPES[t]
        if k in ("ellipse", "circle"):
            node = make_ellipse(spec, ctx, key)
        else:
            node = {"box": Box, "text": Text, "note": Note, "bubble": Bubble, "thought": Thought, "line": Line, "space": Space,
                    "group": Group, "window": Window, "screen": Screen, "button": Button, "input": Input, "image": ImageBox,
                    "lines": Lines, "art": Art, "diamond": Diamond}[k](spec, ctx, key)
    elif parts.resolve(t):
        node = Art(spec, ctx, key)
    else:
        raise SpecError(f"type \"{t}\" はありません。部品の名前は references/parts.md を見てください。無い絵は define に自分で描けます")
    kind = None if isinstance(node, Art) else CONTAINERS.get(t) or SHAPES.get(t)
    known = COMMON | {"caption_wrap", "children"} | (PART_KEYS if kind is None else KEYS.get(kind, FRAME))
    for k in spec:
        if k not in known and not k.startswith("_"):
            ctx.warn(f"{t} の \"{k}\" という項目は知らないので無視しました")
    return node.attach()
