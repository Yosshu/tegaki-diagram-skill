"""点の並び（N x 2 の配列）を作る・変形するための小さな道具。"""
import hashlib
import math

import numpy as np

TAU = math.pi * 2


def rng_for(*keys):
    """文字列から決まる乱数。同じ keys からはいつでも同じ並びが出る。"""
    h = hashlib.sha256("|".join(str(k) for k in keys).encode("utf-8")).digest()
    return np.random.RandomState(int.from_bytes(h[:4], "little"))


def arr(pts):
    return np.asarray(pts, dtype=float).reshape(-1, 2)


def arclen(p):
    d = np.hypot(*np.diff(p, axis=0).T) if len(p) > 1 else np.zeros(0)
    return np.concatenate([[0.0], np.cumsum(d)])


def length(p):
    return float(arclen(p)[-1])


def resample(p, step):
    """弧の長さがほぼ等間隔になるように点を打ち直す。"""
    p = arr(p)
    s = arclen(p)
    keep = np.concatenate([[True], np.diff(s) > 1e-9])
    p, s = p[keep], s[keep]
    if len(p) < 2:
        return p
    n = max(2, int(math.ceil(s[-1] / step)) + 1)
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1)


def smooth(p, sigma, closed=False):
    """線の端を動かさずに、角や曲がりをなめらかにする（sigma は点の数）。"""
    if sigma <= 0.05 or len(p) < 4:
        return p
    r = min(int(sigma * 3) + 1, len(p) - 1)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    out = np.empty_like(p)
    for c in range(2):
        v = p[:, c]
        if closed:
            e = np.concatenate([v[-r:], v, v[:r]])
        else:
            e = np.concatenate([2 * v[0] - v[r:0:-1], v, 2 * v[-1] - v[-2:-r - 2:-1]])
        out[:, c] = np.convolve(e, k, "valid")
    return out


def bezier(p0, p1, p2, p3, n=24):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = (np.asarray(q, float) for q in (p0, p1, p2, p3))
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


def ellipse(cx, cy, rx, ry, a0=0.0, a1=360.0, n=None):
    if n is None:
        n = max(16, int(max(rx, ry) * abs(a1 - a0) / 360 * 1.5) + 8)
    t = np.radians(np.linspace(a0, a1, n))
    return np.stack([cx + rx * np.cos(t), cy + ry * np.sin(t)], 1)


def spline(points, closed=False):
    """点を通るなめらかな曲線。[x, y, 1] のように 3 つ目が 1 の点は、とがった角になる。"""
    pts = [tuple(q) for q in points]
    xy = np.array([[q[0], q[1]] for q in pts], float)
    corner = [len(q) > 2 and bool(q[2]) for q in pts]
    n = len(xy)
    if n < 2:
        return xy
    if n == 2 and not closed:
        return xy
    segs = n if closed else n - 1

    def tangents(i):
        """点 i での接線（入る側, 出る側）。"""
        prev = xy[(i - 1) % n] if (closed or i > 0) else None
        nxt = xy[(i + 1) % n] if (closed or i < n - 1) else None
        here = xy[i]
        if prev is None:
            return None, None
        if nxt is None:
            return None, None
        if corner[i]:
            return None, None
        a, b = here - prev, nxt - here
        la, lb = np.hypot(*a), np.hypot(*b)
        if la < 1e-6 or lb < 1e-6:
            return None, None
        t = a / la * lb + b / lb * la  # 近い点の向きを重く見る
        lt = np.hypot(*t)
        if lt < 1e-6:
            return None, None
        t = t / lt
        return t * la, t * lb

    out = []
    for i in range(segs):
        j = (i + 1) % n
        p0, p3 = xy[i], xy[j]
        d = p3 - p0
        _, t0 = tangents(i)
        t1, _ = tangents(j)
        if t0 is None and t1 is None:
            seg = np.stack([p0 + d * u for u in np.linspace(0, 1, 6)])
        else:
            if t0 is None:
                t0 = d * 1.0 if t1 is None else 1.5 * d - 0.5 * t1
            if t1 is None:
                t1 = 1.5 * d - 0.5 * t0
            m = max(8, int(np.hypot(*d) / 3))
            seg = bezier(p0, p0 + t0 / 2.7, p3 - t1 / 2.7, p3, m)
        out.append(seg if i == segs - 1 and not closed else seg[:-1])
    return np.concatenate(out)


def affine(p, sx=1.0, sy=1.0, deg=0.0, dx=0.0, dy=0.0, cx=0.0, cy=0.0):
    a = math.radians(deg)
    q = arr(p) - [cx, cy]
    x, y = q[:, 0] * sx, q[:, 1] * sy
    c, s = math.cos(a), math.sin(a)
    return np.stack([x * c - y * s + cx + dx, x * s + y * c + cy + dy], 1)


def bbox(p):
    p = arr(p)
    return (float(p[:, 0].min()), float(p[:, 1].min()), float(p[:, 0].max()), float(p[:, 1].max()))


def union(*boxes):
    boxes = [b for b in boxes if b is not None]
    if not boxes:
        return (0.0, 0.0, 0.0, 0.0)
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def shift(b, dx, dy):
    return (b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy)


def grow(b, m):
    return (b[0] - m, b[1] - m, b[2] + m, b[3] + m)


def area(p):
    p = arr(p)
    x, y = p[:, 0], p[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def rot_ccw(p):
    """点の並びが画面上で時計回りになる向きにそろえる。"""
    x, y = p[:, 0], p[:, 1]
    return p if (np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) > 0 else p[::-1]


def scan_inside(poly, ang_deg, spacing, rs, jitter=0.25):
    """多角形の内側を平行な斜線で切り、(始点, 終点) の並びを返す。"""
    a = math.radians(ang_deg)
    u = np.array([math.cos(a), math.sin(a)])     # 斜線の向き
    v = np.array([-u[1], u[0]])                   # 斜線と直角の向き
    P = arr(poly)
    pu, pv = P @ u, P @ v
    lo, hi = pv.min(), pv.max()
    out = []
    t = lo + spacing * (0.6 + 0.3 * rs.rand())
    qu, qv = np.roll(pu, -1), np.roll(pv, -1)
    while t < hi - spacing * 0.35:
        cross = (pv <= t) != (qv <= t)
        if cross.any():
            f = (t - pv[cross]) / (qv[cross] - pv[cross])
            xs = np.sort(pu[cross] + f * (qu[cross] - pu[cross]))
            for k in range(0, len(xs) - 1, 2):
                out.append((u * xs[k] + v * t, u * xs[k + 1] + v * t, float(xs[k + 1] - xs[k])))
        t += spacing * (1 + jitter * (rs.rand() * 2 - 1))
    return out
