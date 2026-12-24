"""鉛筆 1 本分の描画。線の点の並びを受け取り、ゆれ・筆圧・かすれを付けて画面に置く。

座標はすべて u（倍率 1 のときの 1px）。画面へ置くときだけ px に直す。
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from . import geometry as g

TILE = 768


def _blur(a, sigma):
    """端がつながったまま、ぼかす。"""
    if sigma <= 0:
        return a
    f = np.fft.rfft2(a)
    ky = np.fft.fftfreq(a.shape[0])[:, None]
    kx = np.fft.rfftfreq(a.shape[1])[None, :]
    return np.fft.irfft2(f * np.exp(-2 * (math.pi * sigma) ** 2 * (kx ** 2 + ky ** 2)), a.shape)


def paper(size_px):
    """紙のでこぼこ。0〜1 が同じ割合で出るようにそろえた模様。"""
    rs = g.rng_for("paper")
    n = rs.normal(size=(TILE, TILE))
    m = rs.normal(size=(TILE, TILE))
    a, b = _blur(n, size_px), _blur(m, size_px * 3.2)
    h = a / a.std() + 0.55 * b / b.std()
    rank = np.empty(TILE * TILE, np.float32)
    rank[np.argsort(h.ravel(), kind="stable")] = np.linspace(0, 1, TILE * TILE, dtype=np.float32)
    return rank.reshape(TILE, TILE)


def hex_rgb(c):
    c = c.lstrip("#")
    if len(c) == 3:
        c = "".join(x * 2 for x in c)
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


class Wave:
    """弧の長さに沿った、ゆったりした変化。closed なら始めと終わりがつながる。"""

    def __init__(self, rs, total, wave, closed, n=4):
        total = max(total, 1e-6)
        self.parts = []
        if closed:
            top = max(2, int(round(total / wave)))
            ks = range(2, min(top + 2, 9))
            for k in ks:
                self.parts.append((g.TAU * k / total, rs.rand() * g.TAU, (0.6 + 0.8 * rs.rand()) / k ** 0.7))
        else:
            for i in range(n):
                lam = wave * (0.62 + 0.5 * i) * (0.85 + 0.3 * rs.rand())
                self.parts.append((g.TAU / lam, rs.rand() * g.TAU, 0.55 + 0.5 * rs.rand()))
        amp = math.sqrt(sum(p[2] ** 2 for p in self.parts) / 2) or 1.0
        self.parts = [(w, f, a / amp) for w, f, a in self.parts]

    def __call__(self, s):
        out = np.zeros_like(s)
        for w, f, a in self.parts:
            out += a * np.sin(w * s + f)
        return out


class Pen:
    """画面と鉛筆。at() で原点を動かしながら部品を描く。"""

    def __init__(self, style, w, h, scale):
        self.st = style
        self.k = float(scale)
        self.w, self.h = int(w), int(h)
        self.ink = np.zeros((self.h, self.w), np.float32)
        self.rgb = None
        self.base = hex_rgb(style["pencil"]["color"])
        self.color = None
        self.ox = self.oy = 0          # 原点（px の整数）
        self.grain_off = (0, 0)
        self.tile = paper(style["grain"]["size"] * scale * 0.8)

    # --- 位置と色 -------------------------------------------------
    def at(self, x, y, seed):
        """原点を (x, y) に移す。紙の模様は部品に付いて動くので、位置が変わっても線は同じになる。"""
        self.ox, self.oy = int(round(x * self.k)), int(round(y * self.k))
        rs = g.rng_for(seed, "grain")
        self.grain_off = (rs.randint(TILE) - self.ox, rs.randint(TILE) - self.oy)

    def width(self, strong=False, shade=False):
        p = self.st["pencil"]
        w = p["normal"] * (p["strong"] if strong else 1.0)
        return w * p["shade"] if shade else w

    # --- いちばん下の描画 -------------------------------------------
    def _put(self, box, cover, dep, solid):
        """覆っている割合 cover と黒鉛の量 dep から、かすれを付けて画面に重ねる。"""
        x0, y0, x1, y1 = box
        gr = self.st["grain"]
        gx, gy = self.grain_off
        ix = (np.arange(x0, x1) + gx) % TILE
        iy = (np.arange(y0, y1) + gy) % TILE
        h = self.tile[np.ix_(iy, ix)]
        t = (dep - h * gr["amount"] * (1 - solid)) / gr["soft"] + 0.5
        a = cover * np.clip(t, 0, 1) * np.clip(0.55 + 0.45 * dep, 0, 1) * (1 - gr["tone"] * h) * self.st["pencil"]["darkness"]
        cx0, cy0, cx1, cy1 = max(x0, 0), max(y0, 0), min(x1, self.w), min(y1, self.h)
        if cx0 >= cx1 or cy0 >= cy1:
            return
        a = a[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0].astype(np.float32)
        view = self.ink[cy0:cy1, cx0:cx1]
        if self.color is not None or self.rgb is not None:
            if self.rgb is None:
                self.rgb = np.empty((self.h, self.w, 3), np.float32)
                self.rgb[:] = self.base
            c = np.array(self.color or self.base, np.float32)
            v = self.rgb[cy0:cy1, cx0:cx1]
            tot = np.maximum(view * (1 - a) + a, 1e-6)
            v[:] = (v * (view * (1 - a) / tot)[..., None]) + c * (a / tot)[..., None]
            view[:] = tot
        else:
            # 鉛筆は、重ねてもほとんど濃くならない
            view[:] = np.maximum(view, a)

    def stamp(self, p, w, dep, solid=0.0, edge=None):
        """点 p（u）に沿って、太さ w（u）・濃さ dep の線を置く。"""
        edge = self.st["grain"]["edge"] if edge is None else edge
        q = p * self.k + [self.ox, self.oy]
        r = np.maximum(w * self.k / 2, 0.55)
        R = int(math.ceil(r.max() + 1))
        ci = np.floor(q).astype(int)
        x0, y0 = ci[:, 0].min() - R, ci[:, 1].min() - R
        x1, y1 = ci[:, 0].max() + R + 1, ci[:, 1].max() + R + 1
        if x1 < 0 or y1 < 0 or x0 > self.w or y0 > self.h:
            return
        W, H = x1 - x0, y1 - y0
        cover = np.zeros(W * H, np.float32)
        depos = np.zeros(W * H, np.float32)
        o = np.arange(-R, R + 1)
        oy, ox = [v.ravel() for v in np.meshgrid(o, o, indexing="ij")]
        for i in range(0, len(q), 4096):
            c, rr, dd, qq = ci[i:i + 4096], r[i:i + 4096, None], dep[i:i + 4096, None], q[i:i + 4096]
            px = c[:, 0:1] + ox
            py = c[:, 1:2] + oy
            d = np.sqrt((px + 0.5 - qq[:, 0:1]) ** 2 + (py + 0.5 - qq[:, 1:2]) ** 2)
            cv = np.clip(rr - d + 0.5, 0, 1)
            hit = cv > 0
            idx = ((py - y0) * W + (px - x0))[hit]
            u = np.minimum(d / rr, 1.0)
            de = (dd * (1 - edge * u ** 3))[hit]
            np.maximum.at(cover, idx, cv[hit].astype(np.float32))
            np.maximum.at(depos, idx, de.astype(np.float32))
        self._put((x0, y0, x1, y1), cover.reshape(H, W), depos.reshape(H, W), solid)

    def _poly_mask(self, poly, ss=1):
        q = (g.arr(poly) * self.k + [self.ox, self.oy])
        x0, y0 = np.floor(q.min(0)).astype(int) - 1
        x1, y1 = np.ceil(q.max(0)).astype(int) + 2
        im = Image.new("L", ((x1 - x0) * ss, (y1 - y0) * ss), 0)
        pts = [((a - x0) * ss, (b - y0) * ss) for a, b in q.tolist()]
        ImageDraw.Draw(im).polygon(pts, fill=255)
        if ss > 1:
            im = im.resize((x1 - x0, y1 - y0), Image.BOX)
        return (x0, y0, x1, y1), np.asarray(im, np.float32) / 255

    def hide(self, poly):
        """形の内側を白く消す（後ろの線を隠す）。"""
        (x0, y0, x1, y1), m = self._poly_mask(poly)
        cx0, cy0, cx1, cy1 = max(x0, 0), max(y0, 0), min(x1, self.w), min(y1, self.h)
        if cx0 >= cx1 or cy0 >= cy1:
            return
        self.ink[cy0:cy1, cx0:cx1] *= 1 - m[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]

    def solid(self, poly):
        """目や鼻など、小さい部分の塗りつぶし。"""
        box, m = self._poly_mask(poly, 4)
        self._put(box, m, np.full_like(m, 0.94), 0.35)

    # --- 線 ---------------------------------------------------------
    def _pressure(self, rs, s, total, closed, calm):
        p = self.st["pressure"]
        a = Wave(rs, total, p["wave"], closed)(s)
        b = Wave(rs, total, p["wave"] * 0.8, closed)(s)
        w = 1 + p["width"] * calm * np.clip(a, -1.8, 1.8) * 0.6
        d = 0.93 + p["dark"] * calm * np.clip(0.75 * a + 0.5 * b, -2, 1.2) * 0.7
        return w, d

    def _taper(self, s, total, w, d, head=1.0, tail=1.0, tip=None):
        p = self.st["pressure"]
        tip = p["tip"] if tip is None else tip
        L = max(1e-6, min(p["taper"], total * 0.3))
        for dist, amt in ((s - s[0], head), (s[-1] - s, tail)):
            e = np.clip(dist / L, 0, 1)
            e = e * e * (3 - 2 * e)
            w = w * (1 - (1 - tip) * amt * (1 - e))
            d = d * (1 - (1 - p["tip_dark"]) * amt * (1 - e))
        return w, d

    def line(self, pts, key, strong=False, shade=False, wobble=1.0, width=None, taper=(1.0, 1.0), solid=0.0,
             free=False, round_px=1.6, dep=1.0):
        """開いた線。端の位置は動かさない（free=True のときだけ端もゆれる）。"""
        rs = g.rng_for(key)
        p = g.resample(pts, 1.0 / self.k)
        if len(p) < 2:
            return p
        p = g.smooth(p, round_px * self.k)
        s = g.arclen(p)
        L = s[-1]
        wb = self.st["wobble"]
        calm = min(1.0, L / wb["short"])
        amp = wb["amount"] * wobble * calm ** 0.8 * 0.7
        d = np.stack([Wave(rs, L, wb["wave"], False)(s), Wave(rs, L, wb["wave"], False)(s)], 1) * amp
        if not free:
            t = (s / L)[:, None]
            d = d - d[0] * (1 - t) - d[-1] * t
        p = p + d
        w, de = self._pressure(rs, s, L, False, 0.35 + 0.65 * calm)
        # 短い線は、端の細りと薄れを弱める
        k = 0.45 + 0.55 * calm
        w, de = self._taper(s, L, w, de, taper[0] * k, taper[1] * k)
        base = self.width(strong, shade) if width is None else width
        self.stamp(p, w * base, de * dep, solid)
        return p

    def dashes(self, pts, key, strong=False, closed=False, on=15.0, off=10.5, shade=False):
        """点線。1 本ずつ短い線として描く。"""
        rs = g.rng_for(key, "dash")
        p = g.resample(pts, 1.5)
        s = g.arclen(p)
        L = s[-1]
        n = max(2, int(round((L + (0 if closed else off)) / (on + off))))
        unit = (L + (0 if closed else off)) / n
        for i in range(n):
            a = i * unit + rs.uniform(-1.2, 1.2) * (1 if i else 0)
            b = a + on * unit / (on + off) + rs.uniform(-1.6, 1.6)
            t = np.clip(np.linspace(a, b, 12), 0, L)
            q = np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1)
            self.line(q, f"{key}/d{i}", strong, shade, wobble=0.6, taper=(0.5, 0.7))
        return p

    def loop_path(self, pts, key, wobble=1.0):
        """ぐるっと囲む線の、ゆれを付けた 1 周分。始点は形の下側に置く。"""
        rs = g.rng_for(key)
        p = g.arr(pts)
        if np.hypot(*(p[0] - p[-1])) > 1e-6:
            p = np.concatenate([p, p[:1]])
        p = g.resample(p, 1.0 / self.k)[:-1]
        n = len(p)
        x0, y0, x1, y1 = g.bbox(p)
        # つなぎ目: 下側 3 割の点から選ぶ
        low = np.nonzero(p[:, 1] > y0 + (y1 - y0) * 0.72)[0]
        i = int(low[rs.randint(len(low))]) if len(low) else 0
        p = np.roll(p, -i, axis=0)
        p = g.smooth(p, min(1.6 * self.k, n / 20), closed=True)
        q = np.concatenate([p, p[:1]])
        s = g.arclen(q)
        L = s[-1]
        wb = self.st["wobble"]
        calm = min(1.0, L / (wb["short"] * 2.4))
        amp = wb["amount"] * wobble * calm * 0.62
        d = np.stack([Wave(rs, L, wb["wave"], True)(s), Wave(rs, L, wb["wave"], True)(s)], 1) * amp
        return q + d

    def loop(self, path, key, strong=False, shade=False, shut=False, width=None, dash=False):
        """loop_path で作った 1 周分を、つなぎ目を付けて描く。"""
        if dash:
            self.dashes(path, key, strong, closed=True)
            return
        rs = g.rng_for(key, "joint")
        jt = self.st["joint"]
        base = self.width(strong, shade) if width is None else width
        s = g.arclen(path)
        L = s[-1]
        x0, y0, x1, y1 = g.bbox(path)
        small = max(x1 - x0, y1 - y0) < jt["small"] or min(x1 - x0, y1 - y0) < jt["small"] * 0.55
        u, v = rs.rand(), rs.rand()
        mode = "closed"
        if not (small or shut):
            tot = jt["closed"] + jt["overlap"] + jt["gap"]
            if u > jt["closed"] / tot:
                mode = "overlap" if u < (jt["closed"] + jt["overlap"]) / tot else "gap"
        calm = min(1.0, L / 260)
        rs2 = g.rng_for(key, "press")
        if mode == "closed":
            w, de = self._pressure(rs2, s, L, True, 0.35 + 0.65 * calm)
            self.stamp(path, w * base, de)
            return
        step = L / (len(path) - 1)
        if mode == "overlap":
            over = base * (jt["over"][0] + (jt["over"][1] - jt["over"][0]) * v)
            t = np.arange(0, L + over, step)
            side = (1 if rs.rand() < 0.5 else -1) * base * jt["shift"] * (0.55 + 0.45 * rs.rand())
        else:
            hole = base * (jt["open"][0] + (jt["open"][1] - jt["open"][0]) * v) + base * 0.62
            t = np.arange(0, L - hole, step)
            side = (1 if rs.rand() < 0.5 else -1) * base * 0.3 * rs.rand()
        m = np.mod(t, L)
        q = np.stack([np.interp(m, s, path[:, 0]), np.interp(m, s, path[:, 1])], 1)
        # 描き終わりに向かって、線がゆっくり横へずれていく
        tan = np.gradient(q, axis=0)
        tan /= np.maximum(np.hypot(*tan.T), 1e-9)[:, None]
        nor = np.stack([-tan[:, 1], tan[:, 0]], 1)
        span = min(L * 0.2, 90)
        e = np.clip((t - (t[-1] - span)) / span, 0, 1)
        q = q + nor * (side * e * e * (3 - 2 * e))[:, None]
        w, de = self._pressure(rs2, m, L, True, 0.35 + 0.65 * calm)
        w, de = self._taper(t, t[-1], w, de, 0.8, 0.9)
        self.stamp(q, w * base, de)

    def hatch(self, poly, key, strong=False, density=1.0, angle=None, inset=None):
        """鉛筆の斜線で塗る。斜線は輪郭の内側に収める。"""
        ht = self.st["hatch"]
        rs = g.rng_for(key, "hatch")
        w = self.width(False, True)
        ang = (ht["angle"] if angle is None else angle) + rs.uniform(-3, 3)
        inset = (ht["inset"] if inset is None else inset) + self.width(strong) * 0.5
        sp = ht["space"] / density
        x0, y0, x1, y1 = g.bbox(poly)
        small = min(1.0, min(x1 - x0, y1 - y0) / 60)
        sp *= 0.72 + 0.28 * small
        for i, (a, b, ln) in enumerate(g.scan_inside(poly, ang, sp, rs)):
            i0, i1 = inset * rs.uniform(0.7, 1.7), inset * rs.uniform(0.7, 1.9)
            if ln - i0 - i1 < 3.0:
                continue
            u = (b - a) / ln
            a, b = a + u * i0, b - u * i1
            L = np.hypot(*(b - a))
            m = (a + b) / 2 + np.array([-u[1], u[0]]) * rs.uniform(-1, 1) * min(1.2, L * 0.012)
            q = np.stack([(1 - t) ** 2 * a + 2 * t * (1 - t) * m + t * t * b for t in np.linspace(0, 1, 12)])
            if rs.rand() < 0.5:
                q = q[::-1]
            self.line(q, f"{key}/h{i}", width=w * rs.uniform(0.85, 1.15), wobble=0.35, taper=(0.7, 1.0),
                      dep=rs.uniform(0.86, 1.0))

    # --- 仕上げ ------------------------------------------------------
    def image(self, transparent=False):
        a = np.clip(self.ink, 0, 1)
        if transparent:
            out = np.empty((self.h, self.w, 4), np.uint8)
            out[..., :3] = self.base if self.rgb is None else np.clip(self.rgb + 0.5, 0, 255)
            out[..., 3] = (a * 255 + 0.5).astype(np.uint8)
            return Image.fromarray(out)
        if self.rgb is None:
            c = np.array(self.base, np.float32)
            if c.max() - c.min() < 1:
                return Image.fromarray((255 - a * (255 - c[0]) + 0.5).astype(np.uint8))
            rgb = c
        else:
            rgb = self.rgb
        return Image.fromarray(np.clip(255 - a[..., None] * (255 - rgb) + 0.5, 0, 255).astype(np.uint8))
