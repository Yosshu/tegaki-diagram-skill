"""場所と自然。"""
import math

from . import part
from .things import _mood


@part("場所", "house", "家", "おうち", "自宅")
def house(o, ctx):
    return [{"line": [[26, -40], [26, -58], [40, -58], [40, -26]], "close": True},
            {"rect": [-46, -12, 92, 68], "round": 3},
            {"line": [[-62, -8], [0, -58], [62, -8]], "close": True, "fill": "hatch" if o.get("roof", False) else "white"},
            {"rect": [-13, 16, 26, 40], "round": 4}, {"dot": [7, 37, 1.9]}] + (_mood(o, 0, -26, 26) or [
                {"circle": [0, -28, 7], "thin": 0.85}])


@part("場所", "shop", "店", "お店", "ショップ")
def shop(o, ctx):
    ops = [{"rect": [-54, -22, 108, 78], "round": 3}, {"rect": [-42, 4, 44, 30], "round": 4, "thin": 0.9}, {"rect": [14, 4, 27, 52], "round": 4},
           {"dot": [20, 32, 1.9]}]
    xs = [-64 + 32 * i for i in range(5)]
    for i in range(4):
        a, b = xs[i], xs[i + 1]
        ops.append({"curve": [[a * 0.86, -48, 1], [b * 0.86, -48, 1], [b, -20, 1], [(a + b) / 2, -8], [a, -20, 1]], "close": True,
                    "fill": "hatch" if i % 2 == 0 else "white", "shut": True})
    return ops + [{"rect": [-57, -58, 114, 12], "round": 4, "shut": True}]


@part("場所", "school", "学校", "大学")
def school(o, ctx):
    ops = [{"line": [[0, -52], [0, -74]]}, {"line": [[0, -74], [20, -68], [0, -61]], "close": True, "fill": "hatch", "density": 1.4, "shut": True},
           {"rect": [-76, -10, 152, 66], "round": 3}, {"line": [[-24, 56], [-24, -30], [0, -52], [24, -30], [24, 56]], "close": True},
           {"circle": [0, -20, 9.5], "thin": 0.9}, {"line": [[0, -26], [0, -20], [4, -18]], "thin": 0.75}, {"rect": [-11, 24, 22, 32], "round": 4}]
    for x in (-64, -44, 34, 54):
        for y in (2, 27):
            ops.append({"rect": [x - 1, y, 12, 14], "round": 2, "thin": 0.85, "shut": True})
    return ops


@part("場所", "office", "会社", "ビル", "オフィス")
def office(o, ctx):
    ops = [{"rect": [-38, -64, 76, 120], "round": 4}]
    for y in (-50, -26, -2):
        for x in (-25, -6.5, 12):
            ops.append({"rect": [x, y, 13, 14], "round": 2, "thin": 0.85, "shut": True, "fill": "hatch" if (x + y) % 3 == 0 else "white",
                        "density": 1.5})
    return ops + [{"rect": [-12, 26, 24, 30], "round": 3}, {"line": [[0, 27], [0, 55]], "thin": 0.75}]


@part("場所", "hospital", "病院")
def hospital(o, ctx):
    ops = [{"rect": [-58, -30, 116, 86], "round": 4}, {"rect": [-26, -60, 52, 116], "round": 4},
           {"line": [[-5, -50], [5, -50], [5, -41], [14, -41], [14, -31], [5, -31], [5, -22], [-5, -22], [-5, -31], [-14, -31], [-14, -41],
                     [-5, -41]], "close": True, "fill": "hatch", "density": 1.4, "shut": True, "thin": 0.9}, {"rect": [-12, 22, 24, 34], "round": 3}]
    for x in (-48, 36):
        for y in (-14, 12):
            ops.append({"rect": [x, y, 13, 14], "round": 2, "thin": 0.85, "shut": True})
    return ops


@part("場所", "factory", "工場")
def factory(o, ctx):
    return [{"line": [[34, 8], [38, -52], [52, -52], [56, 8]], "close": True},
            {"curve": [[46, -60], [52, -72], [66, -70], [74, -78]], "thin": 0.85},
            {"line": [[-64, 56], [-64, -18], [-32, -36], [-32, -14], [0, -34], [0, -12], [32, -32], [32, -4], [64, -4], [64, 56]], "close": True},
            {"rect": [-48, 10, 18, 16], "round": 2, "thin": 0.85, "shut": True}, {"rect": [-18, 10, 18, 16], "round": 2, "thin": 0.85, "shut": True},
            {"rect": [20, 18, 26, 38], "round": 2, "fill": "hatch"}]


@part("場所", "tree", "木", "き", "樹")
def tree(o, ctx):
    return [{"curve": [[-15, 58, 1], [-9, 46], [-8, 14, 1], [8, 14, 1], [9, 46], [15, 58, 1], [0, 57]], "close": True},
            {"curve": [[-16, 24, 1], [-36, 27], [-51, 12], [-46, -6, 1], [-52, -24], [-38, -40], [-24, -37, 1], [-14, -56], [10, -60],
                       [24, -42, 1], [42, -42], [53, -24], [46, -6, 1], [52, 12], [36, 27], [16, 24, 1], [0, 32]], "close": True}] + (_mood(o, 0, -14, 38) or [
                {"curve": [[-20, -14], [-12, -8], [-3, -13]], "thin": 0.75},
                {"curve": [[12, 6], [20, 12], [30, 6]], "thin": 0.75}])


@part("場所", "plant", "芽", "植物", "成長", "ふたば")
def plant(o, ctx):
    return [{"curve": [[0, 10], [2, -10], [0, -28]]},
            {"curve": [[0, -26, 1], [-14, -48], [-42, -48, 1], [-34, -26]], "close": True, "fill": "hatch"},
            {"curve": [[0, -30, 1], [12, -56], [42, -58, 1], [34, -34]], "close": True},
            {"line": [[-30, 12], [30, 12], [22, 50], [-22, 50]], "close": True}, {"rect": [-36, 4, 72, 12], "round": 4, "shut": True}] \
        + _mood(o, 0, 28, 28)


@part("場所", "flower", "花", "はな")
def flower(o, ctx):
    ops = [{"curve": [[0, 0], [3, 30], [0, 58]]}, {"curve": [[1, 40, 1], [16, 24], [32, 26, 1], [20, 40]], "close": True, "fill": "hatch"}]
    for i in range(6):
        t = math.radians(60 * i - 90)
        ops.append({"ellipse": [23 * math.cos(t), -20 + 23 * math.sin(t), 13, 13], "shut": True})
    return ops + [{"circle": [0, -20, 15]}] + (_mood(o, 0, -21, 18) or [])


@part("場所", "mountain", "山", "やま")
def mountain(o, ctx):
    return [{"line": [[4, 44], [44, -22], [88, 44]], "close": True},
            {"line": [[-82, 44], [-19, -53], [-9, -53], [52, 44]], "close": True},
            {"line": [[-41, -19], [-29, -9], [-18, -22], [-6, -8], [5, -20], [13, -18]], "thin": 0.9}]


@part("場所", "road", "道", "道路", "みち")
def road(o, ctx):
    return [{"line": [[-86, -34], [86, -34]], "thin": 0.85},
            {"line": [[-10, -34], [10, -34], [58, 50], [-58, 50]], "close": True, "outline": False},
            {"line": [[-10, -34], [-58, 50]]}, {"line": [[10, -34], [58, 50]]},
            {"line": [[0, -26], [0, -16]], "thin": 0.8}, {"line": [[0, -5], [0, 12]], "thin": 0.95}, {"line": [[0, 26], [0, 48]], "thin": 1.1}]


@part("場所", "sun", "太陽", "晴れ", "お日さま", "朝")
def sun(o, ctx):
    rays = [{"line": [[r1 * math.cos(t), r1 * math.sin(t)], [r2 * math.cos(t), r2 * math.sin(t)]], "thin": 0.95}
            for t, r1, r2 in ((math.radians(a), 39, 53) for a in range(0, 360, 45))]
    return rays + [{"circle": [0, 0, 29]}] + _mood(o, 0, 0, 30)


@part("場所", "moon", "月", "夜")
def moon(o, ctx):
    out = [[44 * math.cos(math.radians(a)), 44 * math.sin(math.radians(a))] for a in range(-72, -307, -18)]
    inn = [[17 + 37 * math.cos(math.radians(a)), 37 * math.sin(math.radians(a))] for a in range(110, 251, 20)]
    out[0].append(1), out[-1].append(1)
    pts = [[x + 6, y] + z for x, y, *z in out + inn]
    return [{"curve": pts, "close": True, "rotate": 18}] \
        + (_mood(o, -16, 2, 20) if o.get("mood") else [])


@part("場所", "rain", "雨", "雨雲")
def rain(o, ctx):
    drops = [{"line": [[x, 24], [x - 7, 42]], "thin": 0.95} for x in (-34, -12, 10, 32)]
    return drops + [{"curve": [[-36, 14], [-58, 6], [-58, -14], [-42, -23, 1], [-36, -42], [-14, -47], [0, -37, 1], [14, -48], [38, -40],
                               [42, -20, 1], [60, -14], [60, 4], [40, 14], [0, 15]], "close": True}] + _mood(o, 0, -12, 32)


@part("場所", "sea", "波", "海", "うみ")
def sea(o, ctx):
    def w(y, x0, n):
        pts = []
        for i in range(n):
            pts += [[x0 + i * 32, y, 1 if i else 0], [x0 + i * 32 + 16, y + 11]]
        return {"curve": pts + [[x0 + n * 32, y]]}
    return [w(-14, -80, 5), w(10, -64, 4), {**w(34, -48, 3), "thin": 0.85}]


@part("場所", "globe", "地球", "インターネット", "世界", "ネット")
def globe(o, ctx):
    return [{"circle": [0, 0, 50]}] + (_mood(o, 0, 0, 40) or [
        {"ellipse": [0, 0, 21, 49], "fill": "none", "thin": 0.85}, {"curve": [[-49, -4], [0, 1], [49, -4]], "thin": 0.85},
        {"curve": [[-40, -30], [0, -22], [40, -30]], "thin": 0.85}, {"curve": [[-41, 27], [0, 21], [41, 27]], "thin": 0.85}])
