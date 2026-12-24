"""頼まれたときだけ使う SVG 出力。描き終えた線の濃さから輪郭を取り出し、塗りつぶしの path にする。"""
import numpy as np


def contours(a, level):
    """等高線をたどって、閉じた折れ線の並びを返す（marching squares）。"""
    a = np.pad(a, 1)
    b = a >= level
    code = (b[:-1, :-1] * 1 + b[:-1, 1:] * 2 + b[1:, 1:] * 4 + b[1:, :-1] * 8).astype(np.uint8)
    ys, xs = np.nonzero((code > 0) & (code < 15))
    # 辺の番号: 0=上 1=右 2=下 3=左。黒を右手に見て進む
    step = {1: [(3, 0)], 2: [(0, 1)], 3: [(3, 1)], 4: [(1, 2)], 5: [(3, 0), (1, 2)], 6: [(0, 2)], 7: [(3, 2)], 8: [(2, 3)], 9: [(2, 0)],
            10: [(0, 1), (2, 3)], 11: [(2, 1)], 12: [(1, 3)], 13: [(1, 0)], 14: [(0, 3)]}
    nxt = {}
    pos = {}
    c = code[ys, xs]

    def edge(x, y, e):
        return ((x, y, 0), (x + 1, y, 1), (x, y + 1, 0), (x, y, 1))[e]

    def point(k):
        x, y, v = k
        if k not in pos:
            p, q = (a[y, x], a[y, x + 1]) if v == 0 else (a[y, x], a[y + 1, x])
            t = 0.5 if p == q else float((level - p) / (q - p))
            pos[k] = (x + t - 0.5, y - 0.5) if v == 0 else (x - 0.5, y + t - 0.5)
        return pos[k]

    for x, y, k in zip(xs.tolist(), ys.tolist(), c.tolist()):
        for s, e in step[k]:
            nxt[edge(x, y, s)] = edge(x, y, e)
    out = []
    while nxt:
        start, cur = next(iter(nxt.items()))
        line = [point(start)]
        del nxt[start]
        while cur != start and cur in nxt:
            line.append(point(cur))
            cur = nxt.pop(cur)
        if len(line) > 3:
            out.append(np.array(line))
    return out


def simplify(p, tol):
    """形をほとんど変えずに点を減らす（Douglas-Peucker）。"""
    n = len(p)
    if n < 6:
        return p
    keep = np.zeros(n, bool)
    far = int(np.argmax(((p - p[0]) ** 2).sum(1)))
    keep[[0, far]] = True
    stack = [(0, far), (far, n)]
    q = np.concatenate([p, p[:1]])
    while stack:
        i, j = stack.pop()
        if j - i < 2:
            continue
        d = q[j] - q[i]
        L = np.hypot(*d)
        m = q[i + 1:j] - q[i]
        dist = np.abs(m[:, 0] * d[1] - m[:, 1] * d[0]) / L if L > 1e-9 else np.hypot(*m.T)
        k = int(np.argmax(dist))
        if dist[k] > tol:
            k += i + 1
            keep[k] = True
            stack += [(i, k), (k, j)]
    return p[keep]


def write(pen, path, transparent=False):
    k = pen.k
    w, h = pen.w / k, pen.h / k
    rows = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" viewBox="0 0 {pen.w} {pen.h}">']
    if not transparent:
        rows.append('<rect width="100%" height="100%" fill="#ffffff"/>')
    layers = [(None, pen.ink)]
    if pen.rgb is not None:                      # 色ごとに分ける
        q = (pen.rgb // 8).astype(int)
        key = q[..., 0] * 4096 + q[..., 1] * 64 + q[..., 2]
        vals, cnt = np.unique(key[pen.ink > 0.5], return_counts=True)
        layers = []
        for v in vals[np.argsort(-cnt)][:12]:
            sel = key == v
            c = pen.rgb[sel & (pen.ink > 0.5)].mean(0)
            layers.append(("#%02x%02x%02x" % tuple(int(x) for x in c), np.where(sel, pen.ink, 0)))
    for col, ink in layers:
        col = col or "#%02x%02x%02x" % pen.base
        for level, op in ((0.42, 0.72), (0.78, 0.86)):     # うすい所と、こい所の 2 枚重ね
            d = []
            for p in contours(ink, level):
                p = simplify(p, 0.28)
                if len(p) >= 3:
                    d.append("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in p.tolist()) + "Z")
            rows.append(f'<path fill="{col}" fill-opacity="{op}" fill-rule="evenodd" d="{"".join(d)}"/>')
    rows.append("</svg>")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(rows))
