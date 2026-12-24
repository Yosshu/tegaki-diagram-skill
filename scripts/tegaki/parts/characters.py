"""キャラクター。マスコット、ロボット、おばけ、顔の付いた物。"""
import math

from . import part
from .animals import _hold, _wear
from .people import LENS


def _spikes(cx, cy, rx, ry, a0, a1, n, depth):
    """ハリネズミの背中。とがった先が外を向くギザギザの輪郭。"""
    pts = []
    for i in range(n + 1):
        t = math.radians(a0 + (a1 - a0) * i / n)
        pts.append([cx + rx * math.cos(t), cy + ry * math.sin(t), 1])
        if i < n:
            u = math.radians(a0 + (a1 - a0) * (i + 0.5) / n)
            pts.append([cx + (rx + depth) * math.cos(u), cy + (ry + depth) * math.sin(u), 1])
    return pts


@part("キャラクター", "kari", "カリカリ", "マスコット", "hedgehog", "ハリネズミ", "はりねずみ")
def kari(o, ctx):
    """マスコットの「カリカリ」。背中の針が鉛筆の斜線でできたハリネズミ。"""
    wb, wf = _wear(o, 44, -2, eyes=(15.6, 9.6))
    pose = o.get("pose", "draw" if not o.get("hold") else "hold")
    back = _spikes(0, 12, 55, 58, 152, 388, 13, 13)
    ops = wb + [
        {"ellipse": [-17, 78, 13, 7]}, {"ellipse": [17, 78, 13, 7]},
        {"curve": back + [[36, 62], [0, 72], [-36, 62]], "close": True, "fill": "hatch", "density": 1.12, "id": "back"},
    ]
    arms = []
    if pose in ("draw", "描く"):
        arms = [{"curve": [[-26, 44], [-36, 52], [-31, 59], [-21, 53]], "close": True}]
        pen = [{"group": pencil_ops(78), "at": [48, 32], "rotate": 24}]
        arms += pen + [{"curve": [[27, 43], [42, 38], [48, 45], [42, 53], [27, 54]], "close": True}]
    elif pose in ("banzai", "ばんざい", "両手を上げる"):
        ops += [{"curve": [[-30, 44], [-58, 20], [-66, 24], [-60, 36], [-34, 58]], "close": True},
                {"curve": [[30, 44], [58, 20], [66, 24], [60, 36], [34, 58]], "close": True}]
    elif pose in ("wave", "手を振る"):
        ops += [{"curve": [[30, 44], [58, 20], [66, 24], [60, 36], [34, 58]], "close": True}]
        arms = [{"curve": [[-26, 44], [-36, 52], [-31, 59], [-21, 53]], "close": True}]
    elif pose in ("point", "指さす"):
        ops += [{"curve": [[28, 44], [64, 36], [70, 42], [64, 48], [32, 58]], "close": True}]
        arms = [{"curve": [[-26, 44], [-36, 52], [-31, 59], [-21, 53]], "close": True}]
    elif not o.get("hold"):
        arms = [{"curve": [[-26, 44], [-16, 50], [-13, 58], [-21, 60], [-30, 55]], "close": True},
                {"curve": [[26, 44], [16, 50], [13, 58], [21, 60], [30, 55]], "close": True}]
    ops += [
        {"curve": [[-32, 30], [-36, 54], [-26, 72], [0, 77], [26, 72], [36, 54], [32, 30]], "close": True, "id": "belly"},
        {"circle": [-37, -24, 10.5]}, {"circle": [37, -24, 10.5]},
        {"ellipse": [-37, -23.5, 4.6, 4.8], "fill": "hatch", "outline": False, "density": 1.6},
        {"ellipse": [37, -23.5, 4.6, 4.8], "fill": "hatch", "outline": False, "density": 1.6},
        {"curve": [[0, -20, 1], [16, -32], [36, -22], [46, 6], [38, 32], [16, 45], [0, 47], [-16, 45], [-38, 32], [-46, 6],
                   [-36, -22], [-16, -32]], "close": True, "id": "face"},
        {"face": [0, 6, 45], "mood": o.get("mood", "smile"), "mouth": "w", "spread": 1.12, "eye": 1.12},
        {"dot": [0, 17.5, 5.2, 3.8]},
    ]
    if o.get("hold"):
        paw = [{"curve": [[27, 43], [42, 38], [48, 45], [42, 53], [27, 54]], "close": True}]
        if o["hold"] in LENS:
            return ops + wf + [{"group": _hold(o, ctx, (-62, 24), 50), "flip": True}] + paw
        return ops + wf + _hold(o, ctx, (55, 34), 46) + paw
    return ops + arms + wf


def pencil_ops(n=90):
    """長さ n の鉛筆。中心が原点で、先が下を向く。"""
    a, b, w = -n / 2, n / 2, n * 0.085
    w = max(5.2, min(w, 9))
    tip = w * 2.5
    return [
        {"line": [[-w, a + w * 1.7], [w, a + w * 1.7], [w, b - tip], [0, b], [-w, b - tip]], "close": True, "shut": True},
        {"curve": [[-w, b - tip], [-w * 0.45, b - tip + 2], [0, b - tip - 1], [w * 0.45, b - tip + 2], [w, b - tip]], "thin": 0.8},
        {"line": [[-w * 0.36, b - tip * 0.36], [w * 0.36, b - tip * 0.36], [0, b]], "close": True, "fill": "black", "shut": True,
         "thin": 0.7},
        {"line": [[w * 0.3, a + w * 2.6], [w * 0.3, b - tip - 3]], "thin": 0.65},
        {"rect": [-w, a, w * 2, w * 1.8], "round": w * 0.6, "fill": "hatch", "density": 1.6, "shut": True},
    ]


@part("キャラクター", "robot", "ロボット")
def robot(o, ctx):
    pose = o.get("pose", "wave")
    mood = o.get("mood", "smile")
    ops = [{"line": [[0, -40], [0, -58]]}, {"circle": [0, -64, 6.5], "fill": "hatch", "density": 1.5}]
    up = {"curve": [[34, 62], [56, 58], [62, 38]]}
    dn = {"curve": [[34, 62], [54, 68], [58, 88]]}
    mir = lambda d: {"curve": [[-x, y] for x, y in d["curve"]]}
    if pose in ("banzai", "ばんざい", "両手を上げる"):
        ops += [up, mir(up), {"circle": [63, 31, 7]}, {"circle": [-63, 31, 7]}]
    elif pose in ("stand", "立つ") and o.get("hold"):
        ops += [{"curve": [[34, 62], [54, 74], [74, 70]]}, mir(dn), {"circle": [-58, 95, 7]}]
    elif pose in ("stand", "立つ"):
        ops += [dn, mir(dn), {"circle": [58, 95, 7]}, {"circle": [-58, 95, 7]}]
    elif pose in ("point", "指さす"):
        ops += [{"curve": [[34, 62], [54, 66], [72, 58]]}, mir(dn), {"circle": [79, 56, 7]}, {"circle": [-58, 95, 7]}]
    elif pose in ("pc", "PCを使う", "パソコン"):
        ops += []
    else:
        ops += [up, mir(dn), {"circle": [63, 31, 7]}, {"circle": [-58, 95, 7]}]
    desk = pose in ("pc", "PCを使う", "パソコン")
    ops += [] if desk else [{"circle": [-17, 113, 9.5]}, {"circle": [17, 113, 9.5]}, {"dot": [-17, 113, 2.4]}, {"dot": [17, 113, 2.4]}]
    ops += [
        {"rect": [-36, 46, 72, 58], "round": 13}, {"rect": [-9, 36, 18, 12], "round": 2, "shut": True},
        {"rect": [-20, 59, 40, 26], "round": 6, "thin": 0.85, "id": "panel"},
        {"line": [[-12, 77], [-12, 72]], "thin": 0.9}, {"line": [[-4, 77], [-4, 67]], "thin": 0.9}, {"line": [[4, 77], [4, 70]], "thin": 0.9},
        {"line": [[12, 77], [12, 65]], "thin": 0.9},
        {"ellipse": [-47, -2, 6, 11], "fill": "hatch", "density": 1.4}, {"ellipse": [47, -2, 6, 11], "fill": "hatch", "density": 1.4},
        {"rect": [-47, -40, 94, 78], "round": 24},
        {"rect": [-36, -26, 72, 50], "round": 17, "thin": 0.8},
        {"face": [0, -6, 38], "mood": mood, "cheeks": False, "spread": 1.15, "eye": 1.15},
    ]
    if desk:
        ops += [{"rect": [-45, 57, 90, 55], "round": 8}, {"circle": [0, 85, 4.6], "thin": 0.85},
                {"line": [[-88, 113], [88, 113]]}, {"line": [[-74, 115], [-75, 144]]}, {"line": [[74, 115], [75, 144]]}]
    _, wf = _wear(o, 46, -4, eyes=(13.6, -3))
    if pose in ("stand", "立つ") and o.get("hold"):
        hold = _hold(o, ctx, (82, 48), 46) + [{"circle": [78, 70, 7]}]
    else:
        hold = _hold(o, ctx, (72, 18) if pose == "wave" else (0, 74), 42)
    return ops + wf + hold


@part("キャラクター", "ghost", "おばけ", "オバケ")
def ghost(o, ctx):
    _, wf = _wear(o, 42, -12, eyes=(15, -10.5))
    return [
        {"curve": [[-38, 6], [-58, 2], [-63, 12], [-54, 20], [-38, 26]], "close": True},
        {"curve": [[38, 6], [58, 2], [63, 12], [54, 20], [38, 26]], "close": True},
        {"curve": [[0, -56], [30, -44], [43, -12], [45, 30], [46, 58, 1], [32, 46], [23, 60, 1], [11, 48], [0, 62, 1], [-11, 48],
                   [-23, 60, 1], [-32, 46], [-46, 58, 1], [-45, 30], [-43, -12], [-30, -44]], "close": True},
        {"face": [0, -14, 44], "mood": o.get("mood", "smile"), "spread": 1.1},
    ] + wf + _hold(o, ctx, (0, 30), 40)


def _face(o, cx, cy, r, default="smile", **kw):
    return [{"face": [cx, cy, r], "mood": o.get("mood", default), "cheeks": o.get("cheeks", False), **kw}]


@part("キャラクター", "pc", "パソコン", "ノートPC", "laptop", "PC")
def pc(o, ctx):
    return [
        {"rect": [-62, -52, 124, 84], "round": 11},
        {"rect": [-53, -44, 106, 67], "round": 6, "thin": 0.8, "id": "screen"},
        {"line": [[-62, 33], [62, 33], [81, 49], [79, 55], [-79, 55], [-81, 49]], "close": True},
        {"line": [[-16, 45], [16, 45]], "thin": 0.75},
    ] + _face(o, 0, -13, 42)


@part("キャラクター", "phone", "スマホ", "スマートフォン", "携帯")
def phone(o, ctx):
    return [
        {"rect": [-36, -62, 72, 124], "round": 13},
        {"line": [[-8, -52], [8, -52]], "thin": 0.8}, {"circle": [0, 49, 5], "thin": 0.8},
    ] + _face(o, 0, -9, 38)


@part("キャラクター", "bulb", "電球", "ひらめき電球")
def bulb(o, ctx):
    rays = [{"line": [[r1 * math.cos(t), -14 + r1 * math.sin(t)], [r2 * math.cos(t), -14 + r2 * math.sin(t)]], "thin": 0.9}
            for t, r1, r2 in ((math.radians(a), 51, 63) for a in (-160, -125, -90, -55, -20))]
    return (rays if o.get("on", True) else []) + [
        {"rect": [-15, 32, 30, 11], "round": 4, "shut": True}, {"rect": [-13, 43, 26, 9], "round": 4, "shut": True},
        {"curve": [[-16, 33, 1], [-20, 20], [-36, 2], [-38, -22], [-22, -46], [0, -52], [22, -46], [38, -22], [36, 2], [20, 20],
                   [16, 33, 1]], "close": True},
    ] + _face(o, 0, -17, 38)


@part("キャラクター", "server", "サーバー", "サーバ")
def server(o, ctx):
    ops = []
    for i, y in enumerate((-60, -19, 22)):
        ops += [{"rect": [-52, y, 104, 38], "round": 8}, {"circle": [-37, y + 19, 4.8], "thin": 0.85}]
        if i != 1 or o.get("mood") in ("none", "なし", False):
            ops += [{"line": [[-12, y + 19], [34, y + 19]], "thin": 0.75}]
    return ops + [{"group": _face(o, 0, 0, 40), "at": [8, -8]}]


@part("キャラクター", "cloud", "クラウド", "雲")
def cloud(o, ctx):
    return [
        {"curve": [[-50, 38], [-76, 26], [-78, 0], [-56, -13, 1], [-52, -36], [-24, -46], [-6, -32, 1], [10, -50], [42, -44],
                   [51, -14, 1], [74, -8], [80, 16], [66, 36], [48, 39], [0, 40]], "close": True},
    ] + _face(o, 0, 0, 44)
