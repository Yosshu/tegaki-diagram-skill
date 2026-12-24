"""文字を並べ、図形と同じ鉛筆で 1 画ずつ描く。"""
import functools
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import geometry as g
from . import glyphs

EM = 109.0
KINSOKU_HEAD = set("、。，．・：；？！）］｝」』】〉ーぁぃぅぇぉっゃゅょァィゥェォッャュョ…,.!?:;")
KINSOKU_TAIL = set("（［｛「『【〈")
FONT = glyphs.DATA / "fonts" / "KleeOne-subset.ttf"


class Glyph:
    """形を整えた 1 文字。座標は「文字の大きさ = 1」で、(0,0) が枠の中心。"""

    __slots__ = ("ch", "kind", "strokes", "x0", "x1", "y0", "y1", "dense", "count", "font")

    def __init__(self, ch, kind, strokes, font=None):
        self.ch, self.kind, self.strokes, self.font = ch, kind, strokes, font
        self.count = len(strokes)
        if strokes:
            p = np.concatenate(strokes)
            self.x0, self.y0 = p.min(0)
            self.x1, self.y1 = p.max(0)
        else:
            self.x0 = self.x1 = self.y0 = self.y1 = 0.0
        self.dense = _density(strokes) if strokes else 0.0


VOICED = set("がぎぐげござじずぜぞだぢづでどばびぶべぼゔガギグゲゴザジズゼゾダヂヅデドバビブベボヴ")
HALF_VOICED = set("ぱぴぷぺぽパピプペポ")


def _open_marks(ch, raw):
    """濁点の 2 画がくっつかないように間を広げ、半濁点の丸を少し大きくする。"""
    if ch in VOICED and len(raw) >= 3:
        a, b = raw[-2], raw[-1]
        ca, cb = a.mean(0), b.mean(0)
        d = a[-1] - a[0]
        n = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-6)
        s = np.sign(np.dot(cb - ca, n)) or 1.0
        need = max(0.0, 12.5 - abs(np.dot(cb - ca, n)))
        return raw[:-2] + [a - n * s * need * 0.5, b + n * s * need * 0.5]
    if ch in HALF_VOICED:
        c = (raw[-1].max(0) + raw[-1].min(0)) / 2
        return raw[:-1] + [(raw[-1] - c) * 1.22 + c]
    return raw


def _density(strokes):
    """込み合い具合。文字を細かいます目に描き、縦横に切ったときの線どうしの近さで測る。"""
    n = 48
    im = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(im)
    for s in strokes:
        d.line([((x + 0.5) * (n - 4) + 2, (y + 0.5) * (n - 4) + 2) for x, y in s[:: max(1, len(s) // 14)].tolist()]
               + [tuple(((s[-1] + 0.5) * (n - 4) + 2).tolist())], fill=1)
    a = np.asarray(im) > 0
    # 縦・横に見て、線が 1 本のます目あたり何回出てくるか（上位の平均）
    rows = np.maximum(a[:, 1:] & ~a[:, :-1], 0).sum(1)
    cols = np.maximum(a[1:] & ~a[:-1], 0).sum(0)
    top = np.sort(cols)[-10:].mean(), np.sort(rows)[-10:].mean()
    ys, xs = np.nonzero(a)
    if len(xs) == 0:
        return 0.0
    hh, ww = max(8, ys.max() - ys.min()) / n, max(8, xs.max() - xs.min()) / n
    return float(max(top[0] / hh, top[1] / ww * 0.94) / 20)


class Shaper:
    def __init__(self, style):
        self.st = style
        self.t = style["text"]
        self.cache = {}
        self.fallback = []

    def glyph(self, ch):
        if ch not in self.cache:
            self.cache[ch] = self._make(ch)
        return self.cache[ch]

    def _make(self, ch):
        kd = glyphs.kind(ch)
        if kd == "space":
            return Glyph(ch, kd, [])
        raw = glyphs.raw(ch)
        if raw is None:
            if ch not in self.fallback:
                self.fallback.append(ch)
            return self._from_font(ch, kd)
        t = self.t
        raw = _open_marks(ch, raw)
        n = len(raw)
        sx, sy, up = t["wide"], t["flat"], 1.13
        if kd in ("kana", "small"):
            up *= t["kana"]
        elif kd in ("latin", "digit"):
            sx, sy, up = 1.0, 0.97, 1.0
        elif kd == "sign":
            sx, sy, up = 1.0, 0.97, 1.0
        # 画数の多い字は、丸めすぎると形が崩れる
        sig = t["round"] * (1.0 if n <= 6 else max(0.45, 1.0 - (n - 6) * 0.055))
        if kd in ("latin", "digit", "sign"):
            sig *= 0.75
        elif kd in ("kana", "small"):
            sig *= 1.2
        out = []
        for s in raw:
            q = g.resample(s, 1.0)
            L = g.length(q)
            q = g.smooth(q, min(sig, L / 9))
            q = (q - 54.5) / EM * [sx * up, sy * up]
            if kd in ("kana", "small"):
                q[:, 1] += 0.012
            out.append(q)
        return Glyph(ch, kd, out)

    def _from_font(self, ch, kd):
        """線データが無い文字。手書き風フォントの形を借りて、同じかすれを付ける。"""
        try:
            f = _font(200)
        except OSError:
            return Glyph(ch, kd, [])
        box = f.getbbox(ch, anchor="ls")
        gl = Glyph(ch, kd, [], font=ch)
        cx = f.getlength(ch) / 2
        gl.x0, gl.x1 = (box[0] - cx) / 200, (box[2] - cx) / 200
        gl.y0, gl.y1 = box[1] / 200 + 0.36, box[3] / 200 + 0.36
        gl.count = 8
        gl.dense = 0.3
        return gl

    def pen_width(self, gl, size, heavy):
        """文字の線の太さ（u）。込み合う字と小さい字は少し細くする。"""
        t = self.t
        busy = np.clip((gl.dense - 0.2) / 0.3, 0, 1)
        lw = size * t["thin"] * (1 - t["dense_thin"] * busy) * (1 - 0.06 * np.clip((34 - size) / 16, 0, 1))
        return max(lw * (t["strong"] if heavy else 1), 1.05)

    def white(self, gl, size, heavy):
        """いちばん込み合う所で、線と線の間に残る白の幅（u）。"""
        return size / max(gl.dense * 20, 1) - self.pen_width(gl, size, heavy)

    # --- 並べる ------------------------------------------------------
    def advance(self, gl):
        """(左の余白を含む開始位置, 送り幅)。どちらも文字の大きさに対する割合。"""
        sp = self.t["space"]
        if gl.kind == "space":
            return 0.0, 0.55 if gl.ch == "\u3000" else 0.3
        w = gl.x1 - gl.x0
        if gl.kind in ("latin", "digit"):
            gap = 0.15
            return -gl.x0 + gap / 2, w + gap
        if gl.ch in "、。，．,.":
            return -gl.x0 + 0.06, w + 0.3
        if gl.ch in "（「『【［〈｛":
            return -gl.x0 + 0.16, w + 0.24
        if gl.ch in "）」』】］〉｝":
            return -gl.x0 + 0.08, w + 0.24
        if gl.kind == "sign":
            return -gl.x0 + 0.11, w + 0.22
        full = {"kanji": 0.9, "kana": 0.8, "small": 0.62}.get(gl.kind, 0.9)
        w2 = max(w, full * 0.62) * 0.72 + full * 0.28
        w2 = max(w2, w)
        return -(gl.x0 + gl.x1) / 2 + (w2 + sp) / 2, w2 + sp

    def line_width(self, text, size):
        ws = [self.advance(self.glyph(c))[1] for c in text]
        return sum(ws) * size

    def wrap(self, text, size, width):
        """width に収まるように折り返す。句読点などは行の頭に置かない。"""
        out = []
        for para in text.split("\n"):
            if not width or self.line_width(para, size) <= width:
                out.append(para)
                continue
            # 1 行だけ短くならないように、行数に合わせて幅をならす
            units = _units(para)
            n = math.ceil(self.line_width(para, size) / width)
            for k in range(n, n + 6):
                target = min(width, self.line_width(para, size) / k * 1.12 + size * 0.5)
                lines, cur = [], ""
                for u in units:
                    if cur and self.line_width(cur + u, size) > target:
                        lines.append(cur)
                        cur = u.lstrip(" ")
                    else:
                        cur += u
                lines.append(cur)
                if all(self.line_width(x, size) <= width * 1.02 for x in lines):
                    break
            out += [x.rstrip(" ") for x in lines]
        return out

    def layout(self, text, size, width=None, align="center", strong=False):
        text = glyphs.normalize(str(text))
        lines = self.wrap(text, size, width)
        return Block(self, lines, size, align, strong)


def _units(s):
    """折り返しの単位。英単語は切らず、禁則の文字は前後にくっつける。"""
    out = []
    for ch in s:
        glue = False
        if out:
            p = out[-1]
            ascii_run = ch.isascii() and p[-1].isascii() and ch != " " and p[-1] != " "
            glue = ascii_run or ch in KINSOKU_HEAD or p[-1] in KINSOKU_TAIL or ch == " "
        if glue:
            out[-1] += ch
        else:
            out.append(ch)
    return out


@functools.lru_cache(maxsize=8)
def _font(size):
    return ImageFont.truetype(str(FONT), size)


class Block:
    """何行かの文字のかたまり。(0,0) が中心。"""

    def __init__(self, sh, lines, size, align, strong):
        self.sh, self.lines, self.size, self.align, self.strong = sh, lines, size, align, strong
        t = sh.t
        self.widths = [sh.line_width(x, size) for x in lines]
        self.w = max(self.widths + [0])
        self.lh = size * t["line"]
        self.h = self.lh * (len(lines) - 1) + size * 0.96
        gl = [sh.glyph(c) for x in lines for c in x if c not in " \u3000"]
        self.heavy = False
        self.crushed = []
        if strong and gl:
            # 1 文字でもつぶれそうなら、全体をふつうの太さに戻す（1 つの言葉の中で太さをまぜない）
            self.crushed = sorted({c.ch for c in gl if c.kind == "kanji" and sh.white(c, size, True) < t["min_white"]})
            self.heavy = not self.crushed

    def box(self):
        return (-self.w / 2, -self.h / 2, self.w / 2, self.h / 2)

    def draw(self, pen, x, y, key):
        """pen の原点から見た (x, y) を中心に描く。"""
        t = self.sh.t
        S = self.size
        cy = y - self.lh * (len(self.lines) - 1) / 2
        for li, line in enumerate(self.lines):
            w = self.widths[li]
            cx = x - w / 2
            if self.align == "left":
                cx = x - self.w / 2
            elif self.align == "right":
                cx = x + self.w / 2 - w
            seen = {}
            for ci, ch in enumerate(line):
                gl = self.sh.glyph(ch)
                off, adv = self.sh.advance(gl)
                n = seen[ch] = seen.get(ch, 0) + 1
                if gl.kind != "space":
                    self._char(pen, gl, cx + off * S, cy, f"{key}/{li}/{ch}{n}")
                cx += adv * S
            cy += self.lh

    def _char(self, pen, gl, x, y, key):
        t = self.sh.t
        S = self.size
        rs = g.rng_for(key)
        # 込み合う字や小さい字は、変化を弱めて線を細くする
        busy = np.clip((gl.dense - 0.2) / 0.3, 0, 1)
        small = np.clip((34 - S) / 16, 0, 1)
        calm = t["vary"] * (1 - 0.55 * busy) * (1 - 0.3 * small)
        ang = rs.normal() * 1.5 * calm
        sc = 1 + rs.normal() * 0.022 * calm
        dx, dy = rs.normal(size=2) * [0.008, 0.014] * calm * S
        if gl.kind == "sign":
            ang, dy = ang * 0.4, dy * 0.4
        lw = self.sh.pen_width(gl, S, self.heavy)
        solid = min(0.9, t["solid"] + 0.2 * busy + 0.15 * small)
        if gl.font:
            self._font_char(pen, gl, x + dx, y + dy, S * sc, ang)
            return
        # 字の全体をゆるくゆがませる（画の付き方は保たれる）
        a = rs.normal(size=(2, 6)) * 0.02 * calm
        for i, s in enumerate(gl.strokes):
            u, v = s[:, 0], s[:, 1]
            warp = np.stack([a[0, 0] * u * v * 4 + a[0, 1] * v * v * 2 + a[0, 2] * np.sin(5 * v + a[0, 3] * 90),
                             a[1, 0] * u * v * 4 + a[1, 1] * u * u * 2 + a[1, 2] * np.sin(5 * u + a[1, 3] * 90)], 1)
            q = s + warp + rs.normal(size=2) * 0.0035 * calm
            q = g.affine(q * S, sc, sc, ang, x + dx, y + dy)
            r = g.rng_for(key, i)
            q = g.resample(q, 1.0 / pen.k)
            if len(q) < 2:
                continue
            n = len(q)
            e = np.linspace(0, 1, n)
            f = r.rand() * 6.28
            w = lw * (1 + 0.07 * calm * np.sin(e * 5 + f)) * (1 - 0.08 * np.clip((e - 0.75) / 0.25, 0, 1))
            d = 0.95 - 0.06 * np.clip((e - 0.7) / 0.3, 0, 1) + 0.03 * np.sin(e * 4 + f)
            pen.stamp(q, w, np.clip(d, 0, 1), solid=solid)

    def _font_char(self, pen, gl, x, y, S, ang):
        k = pen.k
        px = max(8, int(round(S * k)))
        f = _font(px)
        m = px
        im = Image.new("L", (px * 2 + 2 * m, px * 2 + 2 * m), 0)
        c = im.width // 2
        ln = f.getlength(gl.font)
        ImageDraw.Draw(im).text((c - ln / 2, c + 0.36 * px), gl.font, font=f, fill=255, anchor="ls",
                                stroke_width=1 if self.heavy else 0, stroke_fill=255)
        im = im.rotate(-ang, resample=Image.BICUBIC, center=(c, c))
        a = np.asarray(im, np.float32) / 255
        X, Y = int(round(x * k)) + pen.ox - c, int(round(y * k)) + pen.oy - c
        pen._put((X, Y, X + a.shape[1], Y + a.shape[0]), a, np.full_like(a, 0.93), 0.45)
