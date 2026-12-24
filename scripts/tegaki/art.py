"""絵の部品を「図形の指示（op）の並び」から組み立てて描く。

op は JSON でそのまま書ける辞書。並べた順に描き、閉じた形は後ろの線を隠す。
書き方は references/draw-your-own.md を参照。
"""
import math

import numpy as np

from . import geometry as g

SHAPES = ("ellipse", "circle", "rect", "curve", "line", "arc", "dot", "face", "text", "part", "group")


class SpecError(ValueError):
    """JSON の書き方の間違い。使う人にそのまま見せる。"""


class Prim:
    __slots__ = ("kind", "pts", "fill", "outline", "strong", "thin", "shut", "dash", "angle", "density", "color",
                 "key", "block", "wobble", "taper")

    def __init__(self, kind, pts, key, **kw):
        self.kind, self.pts, self.key = kind, pts, key
        self.fill = kw.get("fill", "none")
        self.outline = kw.get("outline", True)
        self.strong = kw.get("strong", False)
        self.thin = kw.get("thin", False)
        self.shut = kw.get("shut", False)
        self.dash = kw.get("dash", False)
        self.angle = kw.get("angle")
        self.density = kw.get("density", 1.0)
        self.color = kw.get("color")
        self.block = kw.get("block")
        self.wobble = kw.get("wobble", 1.0)
        self.taper = kw.get("taper", (1.0, 1.0))

    def box(self):
        if self.kind == "text":
            b = self.block.box()
            return g.shift(b, *self.pts[0])
        return g.grow(g.bbox(self.pts), 1.6)


class Mat:
    """拡大・反転・回転・移動をまとめた変換。"""

    def __init__(self, a=1.0, b=0.0, c=0.0, d=1.0, e=0.0, f=0.0):
        self.v = (a, b, c, d, e, f)

    def __call__(self, p):
        a, b, c, d, e, f = self.v
        p = g.arr(p)
        return np.stack([a * p[:, 0] + c * p[:, 1] + e, b * p[:, 0] + d * p[:, 1] + f], 1)

    def then(self, o):
        """自分の内側に o を置く（先に o、次に自分）。"""
        a, b, c, d, e, f = self.v
        A, B, C, D, E, F = o.v
        return Mat(a * A + c * B, b * A + d * B, a * C + c * D, b * C + d * D, a * E + c * F + e, b * E + d * F + f)

    @property
    def size(self):
        a, b, c, d, _, _ = self.v
        return math.sqrt(abs(a * d - b * c))

    @staticmethod
    def make(at=(0, 0), scale=1.0, rotate=0.0, flip=False, about=(0, 0)):
        sx, sy = scale if isinstance(scale, (list, tuple)) else (scale, scale)
        if flip:
            sx = -sx
        r = math.radians(rotate)
        co, si = math.cos(r), math.sin(r)
        cx, cy = about
        a, b, c, d = co * sx, si * sx, -si * sy, co * sy
        return Mat(a, b, c, d, at[0] + cx - a * cx - c * cy, at[1] + cy - b * cx - d * cy)


# --- 図形の点の並び ------------------------------------------------------
def rect_path(x, y, w, h, r, st, key, sharp=False):
    """角の丸みを少しずつ変え、辺をわずかに曲げた四角。"""
    rs = g.rng_for(key, "rect")
    sh = st["shape"]
    r = max(0.0, min(r, w / 2, h / 2))
    rr = r * (1 + sh["radius_vary"] * rs.uniform(-1, 1, 4)) if r < min(w, h) / 2 - 0.5 else np.full(4, r)
    rr = np.minimum(rr, min(w, h) / 2)
    bow = np.clip(rs.normal(0.35, 0.9, 4), -1.3, 1.6) * np.minimum(
        np.array([w, h, w, h]) * sh["bow"], sh["bow_max"]) * 0.7
    c = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    out = []
    dirs = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    norm = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    for i in range(4):
        j = (i + 1) % 4
        d, n = np.array(dirs[i], float), np.array(norm[i], float)
        a = np.array(c[i]) + d * rr[i]
        b = np.array(c[j]) - d * rr[j]
        L = np.hypot(*(b - a))
        t = np.linspace(0, 1, max(4, int(L / 4)))[:, None]
        out.append(a + (b - a) * t + n * bow[i] * np.sin(np.pi * t))
        if rr[j] > 0.3:
            q = np.array(c[j], float)
            nd = np.array(dirs[j], float)
            k = 0.45
            out.append(g.bezier(b, b + d * rr[j] * (1 - k), q + nd * rr[j] * k, q + nd * rr[j], 12)[1:-1])
    p = np.concatenate(out)
    return np.concatenate([p, p[:1]])


def ellipse_path(cx, cy, rx, ry, st, key):
    """少しだけゆがんだ丸。"""
    rs = g.rng_for(key, "ellipse")
    v = st["shape"]["round_vary"] * min(1.0, max(rx, ry) / 26)
    p = g.ellipse(0, 0, 1, 1, 0, 360, max(40, int(max(rx, ry) * 1.6)))
    t = np.arctan2(p[:, 1], p[:, 0])
    k = 1 + v * (rs.normal() * 0.8 * np.cos(2 * t + rs.rand() * 6.3) + rs.normal() * 0.55 * np.cos(3 * t + rs.rand() * 6.3))
    return p * k[:, None] * [rx, ry] + [cx, cy]


# --- 顔 -----------------------------------------------------------------
MOODS = {
    "smile": "smile", "ふつう": "smile", "にこ": "smile", "normal": "smile", "笑顔": "smile",
    "happy": "happy", "うれしい": "happy", "嬉しい": "happy", "楽しい": "happy",
    "trouble": "trouble", "困る": "trouble", "困った": "trouble",
    "think": "think", "考える": "think",
    "surprise": "surprise", "驚く": "surprise", "おどろく": "surprise",
    "idea": "idea", "ひらめく": "idea", "ひらめき": "idea",
    "focus": "focus", "集中": "focus", "集中する": "focus", "真剣": "focus",
    "sad": "sad", "悲しい": "sad", "sleep": "sleep", "眠い": "sleep", "ねる": "sleep", "寝る": "sleep",
    "angry": "angry", "怒る": "angry", "wink": "wink", "ウインク": "wink",
    "none": "none", "なし": "none",
}


def mood_name(m):
    if m in (None, True):
        return "smile"
    if m is False:
        return "none"
    if m not in MOODS:
        raise SpecError(f"表情 \"{m}\" はありません。使えるもの: smile happy trouble think surprise idea focus sad sleep angry wink none")
    return MOODS[m]


def face(cx, cy, r, mood="smile", mouth="u", cheeks=True, spread=1.0, eye=1.0):
    """顔。r は頭の半径の目安。mouth: u=ふつう, w=動物の口, none=口なし（くちばしなどを別に描くとき）"""
    mood = mood_name(mood)
    if mood == "none":
        return []
    ops = []
    ex, ey = 0.31 * r * spread, 0.08 * r
    rx, ry = 0.088 * r * eye, 0.122 * r * eye
    my = cy + 0.4 * r

    def eyes_dot(dx=0.0, dy=0.0, k=1.0):
        for s in (-1, 1):
            ops.append({"dot": [cx + s * ex + dx, cy + ey + dy, rx * k, ry * k]})

    def eye_arc(s, up=True, k=1.0):
        x, y, w, h = cx + s * ex, cy + ey, 0.135 * r * k * eye, 0.12 * r * k * eye
        d = -1 if up else 1
        ops.append({"curve": [[x - w, y - d * h * 0.45], [x, y + d * h * 0.55], [x + w, y - d * h * 0.45]], "thin": 0.85})

    def brow(s, inner, outer, y=-0.22):
        x = cx + s * ex
        ops.append({"curve": [[x - s * 0.13 * r, cy + y * r + inner * r], [x, cy + y * r + (inner + outer) / 2 * r - 0.012 * r],
                              [x + s * 0.12 * r, cy + y * r + outer * r]], "thin": 0.72})

    def lip(pts):
        ops.append({"curve": [[cx + a * r, my + b * r] for a, b in pts], "thin": 0.85})

    def soft_smile(k=1.0):
        if mouth == "w":
            lip([(-0.17, -0.02), (-0.125, 0.07), (-0.05, 0.065), (0, -0.03, 1)][:3] + [(0, -0.035)])
            lip([(0, -0.035), (0.05, 0.065), (0.125, 0.07), (0.17, -0.02)])
        elif mouth == "u":
            lip([(-0.13 * k, -0.02), (-0.06 * k, 0.05 * k), (0.06 * k, 0.05 * k), (0.13 * k, -0.02)])

    def open_smile(k=1.0):
        if mouth == "none":
            return
        w, h = 0.185 * r * k, 0.21 * r * k
        y = my - 0.05 * r
        ops.append({"curve": [[cx - w, y, 1], [cx, y + 0.03 * r], [cx + w, y, 1], [cx + w * 0.6, y + h * 0.82],
                              [cx, y + h], [cx - w * 0.6, y + h * 0.82]], "close": True, "thin": 0.85})

    if mood == "smile":
        eyes_dot()
        soft_smile()
    elif mood == "happy":
        eye_arc(-1), eye_arc(1)
        open_smile()
    elif mood == "wink":
        ops.append({"dot": [cx - ex, cy + ey, rx, ry]})
        eye_arc(1)
        soft_smile(1.1)
    elif mood == "trouble":
        eyes_dot()
        brow(-1, -0.055, 0.045), brow(1, -0.055, 0.045)
        if mouth != "none":
            lip([(-0.13, 0.055), (-0.065, 0.0), (0.0, 0.045), (0.065, 0.0), (0.13, 0.05)])
    elif mood == "think":
        eyes_dot(0.05 * r, -0.05 * r)
        brow(-1, 0.0, 0.0, -0.17), brow(1, -0.03, -0.03, -0.21)
        if mouth != "none":
            lip([(-0.07, 0.03), (0.0, 0.0), (0.08, 0.02)])
    elif mood == "surprise":
        eyes_dot(0, 0, 1.05)
        brow(-1, -0.045, 0.0, -0.25), brow(1, -0.045, 0.0, -0.25)
        if mouth != "none":
            ops.append({"ellipse": [cx, my + 0.045 * r, 0.08 * r, 0.105 * r], "thin": 0.85})
    elif mood == "idea":
        eyes_dot(0, -0.02 * r, 1.08)
        brow(-1, -0.03, 0.0, -0.23), brow(1, -0.03, 0.0, -0.23)
        open_smile(0.88)
    elif mood == "focus":
        eyes_dot(0, 0.03 * r)
        brow(-1, 0.035, -0.02, -0.17), brow(1, 0.035, -0.02, -0.17)
        if mouth != "none":
            lip([(-0.08, 0.015), (0.08, 0.01)])
    elif mood == "sad":
        eyes_dot(0, 0.02 * r)
        brow(-1, -0.06, 0.04), brow(1, -0.06, 0.04)
        if mouth != "none":
            lip([(-0.11, 0.07), (0.0, 0.0), (0.11, 0.07)])
        x, y = cx + ex + 0.1 * r, cy + ey + 0.24 * r
        ops.append({"curve": [[x, y - 0.1 * r, 1], [x + 0.055 * r, y + 0.03 * r], [x, y + 0.08 * r], [x - 0.055 * r, y + 0.03 * r]],
                    "close": True, "thin": 0.7})
    elif mood == "sleep":
        eye_arc(-1, False), eye_arc(1, False)
        if mouth != "none":
            lip([(-0.06, 0.01), (0.0, 0.04), (0.06, 0.01)])
    elif mood == "angry":
        eyes_dot(0, 0.02 * r)
        brow(-1, 0.05, -0.05, -0.18), brow(1, 0.05, -0.05, -0.18)
        if mouth != "none":
            lip([(-0.11, 0.06), (0.0, 0.005), (0.11, 0.06)])
    if cheeks:
        for s in (-1, 1):
            for k in (0, 1):
                x = cx + s * ex * 1.95 + (k - 0.5) * 0.15 * r
                y = cy + 0.34 * r
                ops.append({"line": [[x - 0.045 * r, y + 0.08 * r], [x + 0.045 * r, y - 0.08 * r]], "thin": 0.55})
    return ops


# --- op を部品の形に直す ----------------------------------------------------
def _nums(v, n, what):
    try:
        out = [float(x) for x in v]
    except (TypeError, ValueError):
        raise SpecError(f"{what} は数字 {n} 個の並びで書いてください: {v!r}")
    if len(out) != n:
        raise SpecError(f"{what} は数字 {n} 個の並びで書いてください: {v!r}")
    return out


def compile_ops(ops, ctx, mat, key, strong=False, color=None):
    """op の並びを Prim の並びに直す。ctx は style / shaper / 部品の辞書を持つ。"""
    out = []
    if isinstance(ops, dict):
        ops = [ops]
    order = sorted(range(len(ops)), key=lambda i: (ops[i].get("z", 0) if isinstance(ops[i], dict) else 0, i))
    for i in order:
        op = ops[i]
        if not isinstance(op, dict):
            raise SpecError(f"絵の指示は {{...}} の形で書いてください: {op!r}")
        k = f"{key}.{op.get('id', i)}"
        name = next((n for n in SHAPES if n in op), None)
        if name is None:
            raise SpecError(f"絵の指示に形の名前がありません（使えるもの: {' '.join(SHAPES)}）: {op!r}")
        out += _one(op, name, ctx, mat, k, strong or bool(op.get("strong")), op.get("color", color))
    return out


def _one(op, name, ctx, mat, key, strong, color):
    st = ctx.style
    if name in ("group", "part"):
        about = (0, 0)
        m = mat.then(Mat.make(op.get("at", (0, 0)), op.get("scale", 1.0), op.get("rotate", 0.0), op.get("flip", False), about))
        inner = op["group"] if name == "group" else ctx.part_ops(op["part"], op)
        return compile_ops(inner, ctx, m, key, strong, color)
    if name == "face":
        cx, cy, r = _nums(op["face"], 3, "face")
        sub = face(cx, cy, r, op.get("mood", "smile"), op.get("mouth", "u"), op.get("cheeks", True),
                   op.get("spread", 1.0), op.get("eye", 1.0))
        return compile_ops(sub, ctx, mat, key, False, color)
    if name == "text":
        size = float(op.get("size", st["text"]["caption"])) * mat.size
        at = mat([op.get("at", (0, 0))])
        blk = ctx.shaper.layout(op["text"], size, op.get("wrap"), op.get("align", "center"), strong)
        return [Prim("text", at, key, block=blk, color=color)]

    thin = op.get("thin", False)
    rot = float(op.get("rotate", 0.0))
    s = mat.size
    closed = True
    c = None
    if name == "dot":
        v = op["dot"]
        v = list(v) + [v[2]] if len(v) == 3 else v
        cx, cy, rx, ry = _nums(v, 4, "dot")
        p = g.ellipse(cx, cy, rx, ry, 0, 360, 28)
        if rot:
            p = g.affine(p, deg=rot, cx=cx, cy=cy)
        return [Prim("dot", mat(p), key, color=color)]
    if name in ("ellipse", "circle"):
        v = op[name]
        if name == "circle":
            cx, cy, r = _nums(v, 3, "circle")
            rx = ry = r
        else:
            cx, cy, rx, ry = _nums(v, 4, "ellipse")
        c = (cx, cy)
        p = ellipse_path(cx, cy, rx, ry, st, key)
    elif name == "rect":
        x, y, w, h = _nums(op["rect"], 4, "rect")
        c = (x + w / 2, y + h / 2)
        p = rect_path(x, y, w, h, float(op.get("round", min(w, h) * 0.12)), st, key)
    elif name == "arc":
        cx, cy, rx, ry, a0, a1 = _nums(op["arc"], 6, "arc")
        c = (cx, cy)
        p = g.ellipse(cx, cy, rx, ry, a0, a1)
        closed = False
    else:
        pts = op[name]
        if not isinstance(pts, (list, tuple)) or len(pts) < 2:
            raise SpecError(f"{name} には点を 2 つ以上書いてください: {pts!r}")
        closed = bool(op.get("close", False))
        if name == "line":
            p = g.arr([[q[0], q[1]] for q in pts])
            if closed:
                p = np.concatenate([p, p[:1]])
        else:
            p = g.spline(pts, closed)
            if closed:
                p = np.concatenate([p, p[:1]])
        c = (p[:, 0].mean(), p[:, 1].mean())
    if rot:
        p = g.affine(p, deg=rot, cx=c[0], cy=c[1])
    p = mat(p)
    fill = op.get("fill", "white" if closed else "none")
    if fill in (True, False, None):
        fill = "hatch" if fill else "none"
    if fill not in ("white", "none", "hatch", "black"):
        raise SpecError(f"fill は white / none / hatch / black のどれかです: {fill!r}")
    kw = dict(fill=fill, outline=op.get("outline", True), strong=strong, thin=thin, dash=op.get("dash", False),
              angle=op.get("angle"), density=float(op.get("density", 1.0)), color=color, shut=op.get("shut", False),
              wobble=op.get("wobble", 1.0), taper=tuple(op.get("taper", (1.0, 1.0))))
    if closed:
        # 小さい形はゆれを弱める
        return [Prim("loop", p, key, **kw)]
    return [Prim("line", p, key, **kw)]


def prims_box(prims):
    return g.union(*[p.box() for p in prims]) if prims else (0, 0, 0, 0)


def draw_prims(prims, pen, warn=None):
    base = pen.st["pencil"]["normal"]
    for p in prims:
        pen.color = p.color
        if p.kind == "text":
            p.block.draw(pen, p.pts[0][0], p.pts[0][1], p.key)
        elif p.kind == "dot":
            pen.solid(p.pts)
        else:
            width = None
            if p.thin:
                width = base * (p.thin if p.thin is not True else 0.62) * (1.2 if p.strong else 1.0)
            if p.kind == "loop":
                path = pen.loop_path(p.pts, p.key, p.wobble)
                if p.fill in ("white", "hatch", "black"):
                    pen.hide(path)
                if p.fill == "black":
                    b = g.bbox(path)
                    if min(b[2] - b[0], b[3] - b[1]) <= 26:
                        pen.solid(path)
                    else:                       # 広い所はベタ塗りにせず、こい斜線にする
                        pen.hatch(path, p.key, p.strong, 1.7, p.angle)
                elif p.fill == "hatch":
                    pen.hatch(path, p.key, p.strong, p.density, p.angle, None if p.outline else 0.0)
                if p.outline:
                    pen.loop(path, p.key, p.strong, shut=p.shut, width=width, dash=p.dash)
            else:
                if p.fill in ("white", "hatch", "black"):   # 開いた線でも、始めと終わりを結んだ内側を塗れる
                    path = np.concatenate([p.pts, p.pts[:1]])
                    pen.hide(path)
                    if p.fill != "white":
                        pen.hatch(path, p.key, p.strong, p.density if p.fill == "hatch" else 1.7, p.angle)
                if not p.outline:
                    continue
                if p.dash:
                    pen.dashes(p.pts, p.key, p.strong)
                else:
                    pen.line(p.pts, p.key, p.strong, width=width, wobble=p.wobble, taper=p.taper)
    pen.color = None
