"""JSON 1 つから図 1 枚を組み立てる。配置、矢印、題名、画像の大きさ、確認の警告。"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

from . import art, layout
from . import geometry as g
from .art import SpecError
from .layout import Art, Bubble, Container, Ctx, Cycle, Framed, Free, Line, Space, Text, arrow_head, build, ids_in, short
from .pencil import Pen
from .text import Shaper

ROOT = Path(__file__).resolve().parents[2]
TOP = {"title", "layout", "links", "define", "size", "seed", "background", "margin", "style", "characters", "_memo", "$schema"}
PHONE = 390          # スマホの画面幅（CSS px）
PHONE_MIN = 8.2      # スマホで見たときに必要な文字の大きさ


def load_style(path=None, over=None):
    st = json.loads(Path(path or ROOT / "style.json").read_text(encoding="utf-8"))
    for k, v in (over or {}).items():
        if k not in st:
            raise SpecError(f"style に \"{k}\" という項目はありません（{' '.join(x for x in st if x[0] != '_')}）")
        st[k] = {**st[k], **v}
    return st


class Link:
    """部品と部品をつなぐ矢印。"""

    def __init__(self, spec, fig, i):
        self.spec, self.fig = spec, fig
        for k in ("from", "to"):
            if spec.get(k) not in fig.by_id:
                have = " ".join(sorted(fig.by_id)) or "（id の付いた部品がありません）"
                raise SpecError(f"links の {k}: \"{spec.get(k)}\" という id の部品がありません。ある id: {have}")
        self.a, self.b = fig.by_id[spec["from"]], fig.by_id[spec["to"]]
        self.strong = bool(spec.get("strong", self.b.strong))
        self.key = f"{fig.ctx.seed}/link/{spec['from']}>{spec['to']}/{i}"
        self.label = None

    def route(self, lane=0.0):
        st = self.fig.style["arrow"]
        s, a, b = self.spec, self.a, self.b
        A, B = g.shift(a.body, a.x, a.y), g.shift(b.body, b.x, b.y)
        EA, EB = g.shift(a.ext, a.x, a.y), g.shift(b.ext, b.x, b.y)
        gap = st["gap"]
        ca, cb = np.array([(A[0] + A[2]) / 2, (A[1] + A[3]) / 2]), np.array([(B[0] + B[2]) / 2, (B[1] + B[3]) / 2])
        fs, ts = s.get("from_side"), s.get("to_side")
        curve = s.get("curve")
        if a is b:
            raise SpecError("自分自身への矢印は描けません。吹き出しや言葉で表してください")
        if fs or ts:
            fs, ts = fs or _facing(ca, cb), ts or _facing(cb, ca)
            p0, n0 = _port(A, EA, fs, gap)
            p1, n1 = _port(B, EB, ts, gap)
            d = np.hypot(*(p1 - p0))
            k = (0.42 if fs != ts else 0.5) * (1.0 if curve is None else float(curve))
            h = max(40.0, d * k) if fs == ts else d * k
            self.path = g.bezier(p0, p0 + n0 * h, p1 + n1 * h, p1, 80)
            m = self.path[40]
            nor = m - (p0 + p1) / 2
            self.side = nor / np.hypot(*nor) if np.hypot(*nor) > 8 else np.array([0.0, -1.0])
            return
        ox = min(A[3], B[3]) - max(A[1], B[1])          # 縦方向の重なり（横向きの矢印が引けるか）
        oy = min(A[2], B[2]) - max(A[0], B[0])
        rot = 1.0
        if (B[0] >= A[2] or A[0] >= B[2]) and ox > min(30, 0.3 * min(A[3] - A[1], B[3] - B[1])):
            sg = 1 if cb[0] > ca[0] else -1
            lo, hi = max(A[1], B[1]) + 12, min(A[3], B[3]) - 12
            y = float(np.clip((ca[1] + cb[1]) / 2, min(lo, hi), max(lo, hi))) + lane
            x0 = _edge(a, y, sg, "x") + sg * (gap + 0.3 * abs((EA[2] - A[2]) if sg > 0 else (A[0] - EA[0])))
            x1 = _edge(b, y, -sg, "x") - sg * (gap + 0.3 * abs((B[0] - EB[0]) if sg > 0 else (EB[2] - B[2])))
            if (x1 - x0) * sg < 40:
                x0, x1 = _edge(a, y, sg, "x") + sg * gap * 0.6, _edge(b, y, -sg, "x") - sg * gap * 0.6
            p0, p1 = np.array([x0, y]), np.array([x1, y])
            rot = sg
        elif (B[1] >= A[3] or A[1] >= B[3]) and oy > min(30, 0.3 * min(A[2] - A[0], B[2] - B[0])):
            sg = 1 if cb[1] > ca[1] else -1
            lo, hi = max(A[0], B[0]) + 12, min(A[2], B[2]) - 12
            x = float(np.clip((ca[0] + cb[0]) / 2, min(lo, hi), max(lo, hi))) + lane
            y0 = _edge(a, x, sg, "y") + sg * gap
            y1 = _edge(b, x, -sg, "y") - sg * gap
            if sg > 0:
                y0, y1 = max(y0, EA[3] + gap * 0.7), min(y1, EB[1] - gap * 0.7)
            else:
                y0, y1 = min(y0, EA[1] - gap * 0.7), max(y1, EB[3] + gap * 0.7)
            p0, p1 = np.array([x, y0]), np.array([x, y1])
            rot = sg
        else:
            u = (cb - ca) / max(np.hypot(*(cb - ca)), 1e-6)
            q = np.array([-u[1], u[0]]) * lane
            p0 = _ray(a, ca + q, u) + u * gap
            p1 = _ray(b, cb + q, -u) - u * gap
            rot = 1 if u[0] >= 0 else -1
        d = p1 - p0
        L = np.hypot(*d)
        n = np.array([d[1], -d[0]]) / max(L, 1e-6) * rot      # 上（または右）へふくらませる
        if lane:
            n = np.array([d[1], -d[0]]) / max(L, 1e-6)
            n = n if np.dot(n, _lane_dir(d, lane)) > 0 else -n
        bow = float(np.clip(L * st["bow"], 5, 24)) if curve is None else L * float(curve)
        c = (p0 + p1) / 2 + n * bow * 2 * (1 + 0.12 * g.rng_for(self.key, "bow").uniform(-1, 1))
        c = c + d * 0.06 * g.rng_for(self.key, "skew").uniform(-1, 1)
        t = np.linspace(0, 1, 60)[:, None]
        self.path = (1 - t) ** 2 * p0 + 2 * t * (1 - t) * c + t * t * p1
        self.side = n if (curve is None or float(curve) >= 0) else -n
        if L < 34:
            self.fig.ctx.warn(f"矢印 {s['from']}→{s['to']} が短すぎます。gap を広げてください")

    def barbs(self):
        """矢先の開いた線の、だいたいの位置。"""
        out, p, n = [], self.path, self.fig.style["arrow"]["head"] * (1.16 if self.strong else 1.0)
        for on, tip, back in ((self.spec.get("head", True), p[-1], p[-8]), (self.spec.get("both"), p[0], p[7])):
            if on:
                d = (tip - back) / max(np.hypot(*(tip - back)), 1e-6)
                q = np.array([-d[1], d[0]])
                out += [tip - d * n * t + q * s * n * 0.8 * t for t in (0.5, 1.05) for s in (-1, 1)]
        return out

    def put_label(self, solids):
        s = self.spec
        if not s.get("label"):
            return
        ctx = self.fig.ctx
        t = Text({"text": s["label"], "size": s.get("size", ctx.style["text"]["caption"]), "strong": False, "wrap": s.get("wrap", 260)},
                 ctx, self.key + "/label")
        m = self.path[len(self.path) // 2]
        w, h = t.block.w / 2, t.block.h / 2
        best, own = None, list(self.path) + self.barbs()
        want = {"above": [0, -1], "below": [0, 1], "left": [-1, 0], "right": [1, 0]}.get(s.get("label_side"))
        sides = [np.array(want, float)] if want else [self.side, -self.side]
        for n in sides:
            off = abs(n[0]) * w + abs(n[1]) * h + 11 + 9 * abs(n[0]) + (4 if self.strong else 0)
            for more in range(0, 80, 5):                 # 矢印の線と、矢先の開いた線にふれない所まで離す
                c = m + n * (off + more)
                box = (c[0] - w - 4, c[1] - h - 2, c[0] + w + 4, c[1] + h + 2)
                if not any(box[0] - 5 < x < box[2] + 5 and box[1] - 5 < y < box[3] + 5 for x, y in own):
                    break
            hit = sum(_inter(box, x) for x in solids) + sum(_inter(box, l.label_box) for l in self.fig.links if l is not self and l.label)
            if best is None or hit < best[0] - 1:
                best = (hit, c, box)
        self.label = t
        self.label_box = best[2]
        t.x, t.y = best[1]
        if best[0] > 60:
            ctx.warn(f"矢印の言葉「{short(s['label'])}」がほかの部品に重なっています。gap を広げるか label_side を変えてください")

    def box(self):
        b = g.grow(g.bbox(self.path), 12)
        return g.union(b, self.label_box) if self.label else b

    def draw(self, pen):
        p = self.path
        pen.at(p[0][0], p[0][1], self.key)
        q = p - p[0]
        pen.color = layout.color_of(self.spec.get("color"), self.fig.ctx)
        if self.spec.get("dash"):
            pen.dashes(q, self.key, self.strong)
        else:
            pen.line(q, self.key, self.strong, wobble=0.55, taper=(1.0, 0.15 if self.spec.get("head", True) else 0.8))
        n = self.fig.style["arrow"]["head"]
        L = g.length(q)
        size = min(n, L * 0.42)
        if self.spec.get("head", True):
            i = np.searchsorted(g.arclen(q), L - size * 0.7)
            arrow_head(pen, q[-1], q[-1] - q[min(i, len(q) - 2)], self.key, self.strong, size)
        if self.spec.get("both"):
            i = np.searchsorted(g.arclen(q), size * 0.7)
            arrow_head(pen, q[0], q[0] - q[max(i, 1)], self.key + "/b", self.strong, size)
        pen.color = None
        if self.label:
            self.label.draw(pen)


def _lane_dir(d, lane):
    """往復の矢印 2 本を、たがいに外側へふくらませる向き。"""
    if abs(d[0]) >= abs(d[1]):
        return np.array([0.0, np.sign(lane)])
    return np.array([np.sign(lane), 0.0])


def _facing(a, b):
    d = b - a
    if abs(d[0]) > abs(d[1]):
        return "right" if d[0] > 0 else "left"
    return "bottom" if d[1] > 0 else "top"


def _port(body, ext, side, gap):
    x0, y0, x1, y1 = body
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    v = {"left": ((x0 - gap, cy), (-1, 0)), "right": ((x1 + gap, cy), (1, 0)), "top": ((cx, min(y0, ext[1]) - gap), (0, -1)),
         "bottom": ((cx, max(y1, ext[3]) + gap), (0, 1))}.get(side)
    if v is None:
        raise SpecError(f"from_side / to_side は left / right / top / bottom のどれかです: {side}")
    return np.array(v[0], float), np.array(v[1], float)


def _edge(node, at, sg, axis):
    """高さ（または横位置）at での、輪郭の端の位置。"""
    p = node.outline()
    i, j = (1, 0) if axis == "x" else (0, 1)
    q = np.roll(p, -1, axis=0)
    cross = (p[:, i] <= at) != (q[:, i] <= at)
    if not cross.any():
        return p[:, j].max() if sg > 0 else p[:, j].min()
    f = (at - p[cross, i]) / (q[cross, i] - p[cross, i])
    v = p[cross, j] + f * (q[cross, j] - p[cross, j])
    return v.max() if sg > 0 else v.min()


def _ray(node, c, u):
    """中心 c から向き u に進んで、輪郭から出る点。"""
    p = node.outline()
    a, b = p, np.roll(p, -1, axis=0)
    d = b - a
    den = u[0] * d[:, 1] - u[1] * d[:, 0]
    ok = np.abs(den) > 1e-9
    w = a[ok] - c
    t = (w[:, 0] * d[ok, 1] - w[:, 1] * d[ok, 0]) / den[ok]
    k = (w[:, 0] * u[1] - w[:, 1] * u[0]) / den[ok]
    t = t[(k >= -1e-6) & (k <= 1 + 1e-6) & (t > 0)]
    return c + u * (t.max() if len(t) else 0)


def _inter(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0


class Ring:
    """循環図の、丸い通り道に沿った矢印。"""

    def __init__(self, cyc, fig):
        self.fig, self.paths = fig, []
        rx, ry, n = cyc.ring
        cx, cy = cyc.x + cyc.mid[0], cyc.y + cyc.mid[1]
        st = math.radians(float(cyc.spec.get("start", 0))) - math.pi / 2
        gap = fig.style["arrow"]["gap"]
        for i in range(n):
            a, b = cyc.items[i], cyc.items[(i + 1) % n]
            t = np.linspace(st + math.tau * i / n, st + math.tau * (i + 1) / n, 200)
            p = np.stack([cx + rx * np.cos(t), cy + ry * np.sin(t)], 1)
            free = np.ones(len(p), bool)
            for m in (a, b):
                x0, y0, x1, y1 = g.grow(g.shift(m.ext, m.x, m.y), gap * 0.85)
                free &= ~((p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1))
            q = p[free]
            if len(q) < 12 or g.length(q) < 34:
                fig.ctx.warn("循環図の部品が近すぎて矢印が引けません。gap を広げてください")
                continue
            self.paths.append((q, f"{cyc.key}/ring{i}", b.strong))

    def box(self):
        return g.union(*[g.grow(g.bbox(p), 12) for p, _, _ in self.paths]) if self.paths else None

    def draw(self, pen):
        for p, k, strong in self.paths:
            pen.at(p[0][0], p[0][1], k)
            q = p - p[0]
            pen.line(q, k, strong, wobble=0.5, taper=(1.0, 0.15))
            i = np.searchsorted(g.arclen(q), g.length(q) - self.fig.style["arrow"]["head"] * 0.7)
            arrow_head(pen, q[-1], q[-1] - q[min(i, len(q) - 2)], k, strong)


class Figure:
    def __init__(self, spec, style=None, base=None):
        if not isinstance(spec, dict):
            raise SpecError("JSON の一番外側は { } にしてください")
        spec = dict(spec)
        if "layout" not in spec:
            if "items" in spec:
                keep = {k: spec.pop(k) for k in list(spec) if k not in TOP}
                spec["layout"] = {"type": "row", **keep}
            else:
                raise SpecError("layout がありません。{\"layout\": {\"type\": \"row\", \"items\": [...]}} のように書いてください")
        self.spec = spec
        self.style = style or load_style(over=spec.get("style"))
        if style is not None and spec.get("style"):
            for k, v in spec["style"].items():
                self.style[k] = {**self.style.get(k, {}), **v}
        defs = {}
        for f in _list(spec.get("characters")):
            p = Path(f)
            if not p.is_absolute():
                p = next((q for q in ((base or Path(".")) / p, ROOT / p) if q.exists()), p)
            if not p.exists():
                raise SpecError(f"characters のファイルがありません: {f}")
            d = json.loads(p.read_text(encoding="utf-8"))
            defs.update(d["define"] if isinstance(d.get("define"), dict) else d)   # define ごと保存したファイルも読む
        defs.update(spec.get("define") or {})
        self.ctx = Ctx(self.style, Shaper(self.style), defs, str(spec.get("seed", "tegaki")))
        for k in spec:
            if k not in TOP and not k.startswith("_"):
                self.ctx.warn(f"\"{k}\" という項目は知らないので無視しました")
        self.ctx.links = _list(spec.get("links"))
        self._layout()

    def _layout(self):
        spec, ctx = self.spec, self.ctx
        self.root = build(spec["layout"], ctx, f"{ctx.seed}>root")
        self.nodes = []
        self.root.place(0.0, 0.0, self.nodes)
        self.by_id = {}
        for n in self.nodes:
            if n.id:
                if n.id in self.by_id:
                    raise SpecError(f"id \"{n.id}\" が 2 回使われています")
                self.by_id[n.id] = n
        self.links = [Link(l, self, i) for i, l in enumerate(ctx.links)]
        self._route()
        self.rings = [Ring(n, self) for n in self.nodes if isinstance(n, Cycle) and n.auto]
        boxes = [g.shift(n.ext, n.x, n.y) for n in self.nodes] + [l.box() for l in self.links] + [r.box() for r in self.rings]
        b = g.union(*boxes)
        self.title = None
        t = spec.get("title")
        if t:
            t = t if isinstance(t, dict) else {"text": t}
            ts = self.style["text"]
            size = float(t.get("size", ts["title"]))
            self.title = Text({"text": t["text"], "size": size, "strong": True, "wrap": max(b[2] - b[0], 700), "align": t.get("align", "center")},
                              ctx, f"{ctx.seed}/title")
            tb = self.title.block
            self.title_line = t.get("underline", True)
            y = b[1] - (64 if self.title_line else 44) - tb.h / 2
            x = b[0] + tb.w / 2 + 6 if t.get("align") == "left" else (b[0] + b[2]) / 2
            self.title.x, self.title.y = x, y
            over = 34 if tb.w < 620 else 22
            self.title_rule = (x - tb.w / 2 - over, x + tb.w / 2 + over, y + tb.h / 2 + 15)
            b = g.union(b, (self.title_rule[0], y - tb.h / 2, self.title_rule[1], y + tb.h / 2 + 20))
        self.box = b

    def _route(self):
        """同じ組を結ぶ矢印が 2 本以上あるときは、少しずらして並べる。"""
        pair = {}
        for l in self.links:
            pair.setdefault(frozenset((l.spec["from"], l.spec["to"])), []).append(l)
        for ls in pair.values():
            auto = [l for l in ls if not (l.spec.get("from_side") or l.spec.get("to_side"))]
            for i, l in enumerate(ls):
                lane = 0.0
                if len(auto) > 1 and l in auto:
                    lane = (auto.index(l) - (len(auto) - 1) / 2) * 34
                l.route(lane)
        solids = [g.shift(n.body, n.x, n.y) for n in self.nodes if n.solid]
        for l in self.links:
            l.put_label(solids)

    # --- 確認 ---------------------------------------------------------
    def check(self, width):
        ctx = self.ctx
        texts = [n for n in self.nodes if isinstance(n, Text) and n.block.lines and n.block.w > 0] + [l.label for l in self.links if l.label]
        if texts:
            small = min(texts, key=lambda n: n.size)
            px = small.size * PHONE / width
            if px < PHONE_MIN:
                ctx.warn(f"横に広すぎます（幅 {width:.0f}u）。スマホの幅では「{short(small.spec.get('text'))}」の文字が {px:.1f}px になり読みにくいです。"
                         "縦に並べる、wrap で折り返す、図を分ける、のどれかにしてください")
        if self.box[3] - self.box[1] > 3.2 * max(self.box[2] - self.box[0], 1):
            ctx.warn("縦に長すぎます。横に並べるか、図を分けてください")
        free = set()
        for n in self.nodes:
            if isinstance(n, Free):
                stack = [k[0] for k in n.kids]
                while stack:
                    m = stack.pop()
                    free.add(id(m))
                    stack += [k[0] for k in m.kids] + [k[0] for k in m.extra] + ([m.cap] if m.cap else [])
        # 入れ子（枠と中の文字）は重なりとみなさない
        owner = {}

        def mark(n, top):
            for m, *_ in n.kids:
                owner[id(m)] = top
                mark(m, top)
        for n in self.nodes:
            if not isinstance(n, Container):
                mark(n, n)
        leaf = [n for n in self.nodes if not isinstance(n, (Container, Space, Line)) and id(n) not in owner]
        name = lambda n: n.id or short(n.spec.get("text") or n.spec.get("caption") or n.spec.get("type"))
        for i, a in enumerate(leaf):
            A = g.grow(g.shift(a.body, a.x, a.y), -3)
            for b in leaf[i + 1:]:
                B = g.grow(g.shift(b.body, b.x, b.y), -3)
                s = _inter(A, B)
                if s <= 0:
                    continue
                m = min((A[2] - A[0]) * (A[3] - A[1]), (B[2] - B[0]) * (B[3] - B[1]))
                both_free = id(a) in free and id(b) in free
                if both_free:
                    # 自由に置いた絵どうしの重なりは、わざとのことが多い。文字がからむときだけ知らせる
                    if not (isinstance(a, (Text, Bubble)) or isinstance(b, (Text, Bubble))) or s < 0.12 * m:
                        continue
                    if (isinstance(a, Framed) and isinstance(b, Text) and s > 0.95 * m) or (isinstance(b, Framed) and isinstance(a, Text) and s > 0.95 * m):
                        continue
                elif s < 0.02 * m:
                    continue
                ctx.warn(f"重なり: 「{name(a)}」と「{name(b)}」が重なっています。位置か gap を直してください")
        for l in self.links:
            near = {id(l.a), id(l.b)} | {id(self.by_id[k]) for k in ids_in(l.a) + ids_in(l.b) if k in self.by_id}
            for n in leaf + [x.label for x in self.links if x.label and x is not l]:
                if id(n) in near or n in [k[0] for k in l.a.extra + l.b.extra] or n is l.a.cap or n is l.b.cap:
                    continue
                if any(n is m for m, *_ in l.a.kids + l.b.kids):
                    continue
                x0, y0, x1, y1 = g.grow(g.shift(n.body, n.x, n.y), -5)
                p = l.path
                if ((p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1)).any():
                    ctx.warn(f"矢印 {l.spec['from']}→{l.spec['to']} が「{name(n)}」の上を通っています。from_side / to_side / curve で避けるか、並びを変えてください")
        for n in self.nodes:                    # まとめて太くした入れ物は、中の部品と合わせて 1 か所と数える
            if isinstance(n, Container) and n.strong:
                mark(n, n)
        strong = [n for n in self.nodes if n.strong and n is not self.title and id(n) not in owner and not isinstance(n, Text)]
        strong += [n for n in self.nodes if n.strong and isinstance(n, Text) and n.size < 40 and id(n) not in owner and not any(n is m.cap for m in self.nodes)]
        if len(strong) > 2:
            ctx.warn(f"「少し太い」が {len(strong)} か所あります。大事な所 1 か所だけにすると伝わりやすいです")
        if ctx.shaper.fallback:
            ctx.warn("線データが無い字はフォントで描きました: " + "".join(ctx.shaper.fallback))

    # --- 描く ----------------------------------------------------------
    def render(self, scale=None):
        out = self.style["output"]
        m = float(self.spec.get("margin", out["margin"]))
        x0, y0, x1, y1 = self.box
        W, H = x1 - x0 + 2 * m, y1 - y0 + 2 * m
        k = float(scale or out["scale"])
        fixed, ratio = _size(self.spec.get("size"))
        if fixed:
            k = min(fixed[0] / W, fixed[1] / H)
        elif ratio:
            if W / H < ratio:
                W = H * ratio
            else:
                H = W / ratio
        self.check(fixed[0] / k if fixed else W)
        pad = 40
        pen = Pen(self.style, math.ceil((x1 - x0 + 2 * pad) * k), math.ceil((y1 - y0 + 2 * pad) * k), k)
        ox, oy = pad - x0, pad - y0
        at = pen.at
        # 部品の原点は px の整数にそろえる。こうすると、ほかの部品が動いても線の形は変わらない
        pen.at = lambda x, y, seed: at(x + ox, y + oy, seed)
        for n in self.nodes:
            if isinstance(n, Container):
                n.draw(pen)
        for l in self.rings + self.links:
            l.draw(pen)
        for n in self.nodes:
            if not isinstance(n, Container):
                n.draw(pen)
        if self.title:
            self.title.draw(pen)
            if self.title_line:
                a, b, y = self.title_rule
                pen.at((a + b) / 2, y, "title-rule")
                pen.line([[a - (a + b) / 2, 0], [b - (a + b) / 2, 0]], self.ctx.seed + "/rule", free=True, wobble=1.0)
        if self.ctx.shaper.fallback:
            self.ctx.warn("線データが無い字はフォントで描きました: " + "".join(self.ctx.shaper.fallback))
        self._crop(pen, k, m, W, H, fixed, ratio)
        return pen

    def _crop(self, pen, k, m, W, H, fixed, ratio):
        """実際に描かれた線の範囲を測り、四辺の余白をそろえる。"""
        ys, xs = np.nonzero(pen.ink > 0.04)
        if len(xs) == 0:
            raise SpecError("何も描かれませんでした")
        a, b, c, d = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        w = max(b - a + round(2 * m * k), 1)
        h = max(d - c + round(2 * m * k), 1)
        if fixed:
            w, h = fixed
        elif ratio:
            w, h = (round(h * ratio), h) if w / h < ratio else (w, round(w / ratio))
        x, y = a - (w - (b - a)) // 2, c - (h - (d - c)) // 2
        pen.ink = _window(pen.ink, x, y, w, h, 0.0)
        if pen.rgb is not None:
            pen.rgb = _window(pen.rgb, x, y, w, h, 255.0)
        pen.w, pen.h = w, h


def _window(a, x, y, w, h, fill):
    out = np.full((h, w) + a.shape[2:], fill, a.dtype)
    sx, sy = max(x, 0), max(y, 0)
    ex, ey = min(x + w, a.shape[1]), min(y + h, a.shape[0])
    if ex > sx and ey > sy:
        out[sy - y:ey - y, sx - x:ex - x] = a[sy:ey, sx:ex]
    return out


def _list(v):
    return [] if v is None else v if isinstance(v, list) else [v]


def _size(v):
    """size の読み取り。(幅と高さの px, 比率) を返す。"""
    if v in (None, "auto", "自動"):
        return None, None
    if isinstance(v, dict):
        if "w" in v and "h" in v:
            return (int(v["w"]), int(v["h"])), None
        v = v.get("ratio", "auto")
    if isinstance(v, (list, tuple)) and len(v) == 2:
        return (int(v[0]), int(v[1])), None
    s = str(v).lower().replace("×", "x").replace("：", ":")
    try:
        if ":" in s:
            a, b = s.split(":")
            return None, float(a) / float(b)
        if "x" in s:
            a, b = s.split("x")
            return (int(a), int(b)), None
        return None, float(s)
    except ValueError:
        raise SpecError(f"size は \"16:9\" か \"1280x640\" のように書いてください: {v}")


def save_png(pen, path, transparent=False):
    im = pen.image(transparent)
    im.save(path, optimize=True)
    return im
