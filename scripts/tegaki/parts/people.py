"""人。必ず棒人間で描く（髪・服・鼻・指・首・体の厚みは描かない）。

頭の中心が (0,0)、半径 44。足元は y=144。
"""
from ..art import SpecError
from . import part

R = 44
SH, HIP, FOOT = 63, 100, 144

POSES = {
    "stand": "stand", "立つ": "stand", "sit": "sit", "座る": "sit", "point": "point", "指さす": "point",
    "wave": "wave", "手を振る": "wave", "banzai": "banzai", "両手を上げる": "banzai", "ばんざい": "banzai",
    "think": "think", "考え込む": "think", "考える": "think", "pc": "pc", "PCを使う": "pc", "パソコン": "pc",
    "phone": "phone", "スマホを持つ": "phone", "スマホ": "phone", "carry": "carry", "荷物を持つ": "carry", "運ぶ": "carry",
    "walk": "walk", "歩く": "walk", "run": "run", "走る": "run", "shrug": "shrug", "お手上げ": "shrug",
    "hold": "hold", "持つ": "hold", "bow": "sleep", "sleep": "sleep", "寝る": "sleep",
}

WEAR = {
    "cap": "cap", "帽子": "cap", "tie": "tie", "ネクタイ": "tie", "glasses": "glasses", "めがね": "glasses", "メガネ": "glasses",
    "ribbon": "ribbon", "リボン": "ribbon", "headphones": "headphones", "ヘッドホン": "headphones", "helmet": "helmet",
    "ヘルメット": "helmet", "chef": "chef", "コック帽": "chef", "crown": "crown", "王冠": "crown", "straw": "straw",
    "麦わら帽子": "straw", "grad": "grad", "角帽": "grad", "scarf": "scarf", "マフラー": "scarf", "backpack": "backpack",
    "リュック": "backpack", "headset": "headset", "ヘッドセット": "headset",
}


LENS = ("magnifier", "虫めがね", "検索", "虫眼鏡")


def wear_ops(name, r=R):
    """頭の中心 (0,0)、半径 r に合わせた身に付けるもの。(体より先に描く, 頭の後に描く) を返す。"""
    if name not in WEAR:
        raise SpecError(f"wear \"{name}\" はありません。使えるもの: {' '.join(sorted(set(WEAR.values())))}")
    w = WEAR[name]
    back, front = [], []
    if w == "cap":
        front = [{"curve": [[-44.5, -13, 1], [-38, -38], [0, -58], [38, -38], [44.5, -13, 1], [22, -20], [-14, -21]],
                  "close": True},
                 {"curve": [[37, -19, 1], [58, -21], [75, -9, 1], [57, -10], [43, -13, 1]], "close": True, "shut": True},
                 {"dot": [0, -59, 3.2, 2.4]}]
    elif w == "tie":
        front = [{"line": [[-7, 48], [7, 48], [4, 57], [-4, 57]], "close": True, "shut": True, "thin": 0.85},
                 {"line": [[-4, 57], [4, 57], [9, 80], [0, 90], [-9, 80]], "close": True, "fill": "hatch", "density": 1.25,
                  "shut": True, "thin": 0.85}]
    elif w == "glasses":
        front = [{"ellipse": [-14, 3.5, 11.5, 11], "fill": "none", "thin": 0.85},
                 {"ellipse": [14, 3.5, 11.5, 11], "fill": "none", "thin": 0.85},
                 {"curve": [[-3, 2], [0, 0.5], [3, 2]], "thin": 0.85},
                 {"line": [[-25, 1], [-42, -4]], "thin": 0.85}, {"line": [[25, 1], [42, -4]], "thin": 0.85}]
    elif w == "ribbon":
        front = [{"group": [{"curve": [[0, 0, 1], [-15, -12], [-22, -8], [-21, 9], [-14, 11]], "close": True},
                            {"curve": [[0, 0, 1], [15, -12], [22, -8], [21, 9], [14, 11]], "close": True},
                            {"ellipse": [0, 0, 5.5, 6.5]}], "at": [20, -43], "rotate": 20}]
    elif w in ("headphones", "headset"):
        front = [{"arc": [0, 0, 49, 50, 188, 352]},
                 {"ellipse": [-46, 3, 8, 14], "fill": "hatch", "density": 1.3},
                 {"ellipse": [46, 3, 8, 14], "fill": "hatch", "density": 1.3}]
        if w == "headset":
            front += [{"curve": [[-45, 16], [-36, 31], [-17, 29]], "thin": 0.8}, {"dot": [-14, 28, 4, 3]}]
    elif w == "helmet":
        front = [{"curve": [[-43, -15, 1], [-37, -42], [0, -57], [37, -42], [43, -15, 1], [0, -18]], "close": True},
                 {"curve": [[-11, -18, 1], [-12, -44], [-8, -58], [8, -58], [12, -44], [11, -18, 1]], "close": True},
                 {"curve": [[-53, -12], [-49, -19], [0, -24], [49, -19], [53, -12], [47, -10], [0, -15], [-47, -10]],
                  "close": True, "shut": True}]
    elif w == "chef":
        front = [{"curve": [[-29, -31, 1], [-34, -52], [-47, -62], [-39, -82], [-20, -82], [0, -96], [20, -82], [39, -82],
                            [47, -62], [34, -52], [29, -31, 1], [0, -38]], "close": True},
                 {"curve": [[-31, -44], [0, -51], [31, -44]], "thin": 0.8}]
    elif w == "crown":
        front = [{"line": [[-28, -33], [-33, -66], [-15, -51], [0, -72], [15, -51], [33, -66], [28, -33]], "close": True},
                 {"dot": [-33, -68, 3]}, {"dot": [0, -74, 3]}, {"dot": [33, -68, 3]},
                 {"curve": [[-28, -40], [0, -45], [28, -40]], "thin": 0.8}]
    elif w == "straw":
        front = [{"ellipse": [0, -25, 66, 11]},
                 {"curve": [[-32, -25, 1], [-29, -52], [0, -63], [29, -52], [32, -25, 1], [0, -20]], "close": True},
                 {"curve": [[-32, -26, 1], [-31.5, -37, 1], [0, -31], [31.5, -37, 1], [32, -26, 1], [0, -20]], "close": True,
                  "fill": "hatch", "density": 1.2}]
    elif w == "grad":
        front = [{"curve": [[-30, -30, 1], [-30, -46, 1], [30, -46, 1], [30, -30, 1], [0, -36]], "close": True, "fill": "hatch"},
                 {"line": [[0, -72], [56, -54], [0, -37], [-56, -54]], "close": True},
                 {"curve": [[0, -55], [30, -52], [44, -44], [45, -28]], "thin": 0.8},
                 {"line": [[45, -28], [41, -15]], "thin": 0.8}, {"line": [[45, -28], [48, -15]], "thin": 0.8}]
    elif w == "scarf":
        front = [{"curve": [[8, 47, 1], [22, 50, 1], [27, 80, 1], [13, 82, 1]], "close": True, "fill": "hatch", "density": 1.1},
                 {"curve": [[-25, 39, 1], [0, 45], [25, 39, 1], [27, 49], [0, 58], [-27, 49]], "close": True,
                  "fill": "hatch", "density": 1.1}]
    elif w == "backpack":
        back = [{"rect": [-37, 54, 37, 44], "round": 11}, {"rect": [-31, 74, 21, 17], "round": 4, "thin": 0.8, "shut": True}]
        front = [{"curve": [[0, 58], [10, 69], [0, 86]], "thin": 0.85}]
    return back, front


def _mir(pts):
    return [[-p[0]] + list(p[1:]) for p in pts]


@part("人", "person", "人", "棒人間", "ひと")
def person(o, ctx):
    pose = o.get("pose", "stand")
    if pose not in POSES:
        raise SpecError(f"pose \"{pose}\" はありません。使えるもの: {' '.join(sorted(set(POSES.values())))}")
    pose = POSES[pose]
    mood = o.get("mood", {"think": "think", "banzai": "happy", "pc": "focus", "shrug": "trouble", "sleep": "sleep"}.get(pose, "smile"))
    hold = o.get("hold")
    if pose == "phone" and not hold:
        hold = "phone"
    if pose in ("carry",) and not hold:
        hold = "box"
    if pose == "stand" and hold:
        pose = "hold1"

    down = [[0, SH], [-19, 74], [-29, 98]]
    legs = [[[0, HIP], [-9, 120], [-17, FOOT]], [[0, HIP], [9, 120], [17, FOOT]]]
    body = [[0, R - 5], [1.2, 72], [0, HIP]]
    back, mid, front, over = [], [], [], []
    left, right, hand = down, _mir(down), None

    if pose == "banzai":
        left = [[0, 70], [-34, 58], [-61, 17]]
        right = _mir(left)
    elif pose == "wave":
        right = [[0, 66], [31, 65], [56, 27]]
        over += [{"curve": [[65, 14], [70, 22], [70, 32]], "thin": 0.75}, {"curve": [[74, 8], [81, 20], [81, 34]], "thin": 0.75}]
    elif pose == "point":
        right = [[0, 65], [30, 69], [68, 56]]
    elif pose == "think":
        right = [[0, 64], [31, 76, 1], [23, 41]]
    elif pose == "phone":
        right = [[0, 66], [27, 79], [50, 62]]
        hand = (53, 47)
    elif pose == "hold1":
        right = [[0, 66], [25, 78], [46, 66]]
        hand = (52, 54)
    elif pose in ("hold", "carry"):
        left = [[0, SH], [-24, 68], [-29, 84]]
        right = _mir(left)
        hand = (0, 82)
    elif pose == "shrug":
        left = [[0, 66], [-25, 80], [-51, 62]]
        right = _mir(left)
        over += [{"line": [[-51, 62], [-60, 63]], "thin": 1.0}, {"line": [[51, 62], [60, 63]], "thin": 1.0}]
    elif pose == "walk":
        legs = [[[0, HIP], [13, 120], [20, FOOT]], [[0, HIP], [-8, 122], [-27, 139]]]
        left = [[0, SH], [-20, 74], [-25, 94]]
        right = [[0, SH], [17, 80], [35, 82]]
    elif pose == "run":
        body = [[4, R - 5], [1, 72], [-4, HIP]]
        legs = [[[-4, HIP], [22, 106], [22, 134]], [[-4, HIP], [-14, 122], [-42, 124]]]
        left = [[2, 64], [-22, 78], [-34, 62]]
        right = [[2, 64], [21, 84], [42, 72]]
        over += [{"line": [[-66, 20], [-84, 21]], "thin": 0.8}, {"line": [[-62, 48], [-88, 49]], "thin": 0.8},
                 {"line": [[-66, 78], [-82, 79]], "thin": 0.8}]
    elif pose == "sit":
        legs = [[[0, HIP], [20, 99], [35, 103], [39, 122], [38, FOOT]]]
        left = [[0, SH], [15, 80], [32, 92]]
        right = None
        back += [{"rect": [-22, 104, 44, 9], "round": 4}, {"line": [[-15, 113], [-18, FOOT]]}, {"line": [[15, 113], [18, FOOT]]}]
    elif pose == "pc":
        legs = []
        left = [[0, 62], [-21, 68], [-30, 84]]
        right = _mir(left)
        front += [{"rect": [-45, 57, 90, 55], "round": 8}, {"circle": [0, 85, 4.6], "thin": 0.85},
                  {"line": [[-88, 113], [88, 113]]}, {"line": [[-74, 115], [-75, FOOT]]}, {"line": [[74, 115], [75, FOOT]]}]
    elif pose == "sleep":
        # 机に突っ伏して居眠り
        legs, body, left, right = [], [], None, None
        front += [{"rect": [-50, 35, 100, 16], "outline": False}, {"line": [[-88, 35], [88, 35]]},
                  {"line": [[-74, 37], [-75, 76]]}, {"line": [[74, 37], [75, 76]]}]
        back += [{"curve": [[-30, 26], [-58, 20], [-66, 35]]}, {"curve": [[30, 26], [58, 20], [66, 35]]}]

    wears = o.get("wear") or []
    wears = [wears] if isinstance(wears, str) else wears
    wb, wf = [], []
    for w in wears:
        b, f = wear_ops(w)
        wb += b
        wf += f

    pack = any(WEAR.get(w) == "backpack" for w in wears)
    if pack and pose in ("stand", "walk", "wave", "point", "phone", "hold1", "think"):
        left = [[0, 66], [14, 78], [17, 96]]        # かばんと重ならないように、腕を前へ出す
        right = [[0, 64], [24, 74], [37, 90]] if pose in ("stand", "walk") else right

    ops = back + ([{"curve": left, "taper": [0.2, 0.7], "id": "armL"}] if pack and pose == "banzai" else []) + wb
    if pack and pose == "banzai":                   # 上げた腕は、かばんの後ろから出す
        left = None
    if body:
        ops.append({"curve": body, "taper": [0.2, 0.3], "id": "body"})
    for i, l in enumerate(legs):
        ops.append({"curve": l, "taper": [0.2, 0.7], "id": f"leg{i}"})
    for n, a in (("armL", left), ("armR", right)):
        if a:
            ops.append({"curve": a, "taper": [0.2, 0.7], "id": n})
    held = []
    if hold:
        if hand is None:
            hand = (right[-1][0] + 6, right[-1][1] - 14) if right else (46, 60)
        size = 50 if pose in ("hold", "carry") else 44
        size *= float(o.get("hold_scale", 1.0))
        if pose == "hold1" and hold in LENS:           # 柄が手の中に来るように、左右を返して持つ
            held = [{"group": ctx.fit(hold, (-68, 42), size, o.get("hold_opts") or {}), "flip": True}]
        else:
            held = ctx.fit(hold, hand, size, o.get("hold_opts") or {})
    ops += held if pose not in ("hold", "carry") else []
    head = [{"circle": [0, 0, R], "id": "head"}, {"face": [0, 0, R], "mood": mood, "cheeks": o.get("cheeks", True), "id": "face"}]
    if pose == "run":
        head = [{"group": head + wf, "at": [6, 0]}]
        wf = []
    ops += head + wf
    ops += held if pose in ("hold", "carry") else []
    mark = o.get("mark", {"idea": "burst", "ひらめく": "burst", "ひらめき": "burst"}.get(mood, "zzz" if pose == "sleep" else None))
    if mark:
        over += mark_ops(mark, ctx)
    return ops + front + over


def mark_ops(mark, ctx, at=(48, -50)):
    """頭の右上に置く、気持ちのしるし（burst / ? / ! / sweat / zzz / music / heart など）。"""
    if mark in ("burst", "ひらめき線"):
        return [{"group": ctx.part_ops("burst", {}), "at": [at[0] - 4, at[1] + 6], "rotate": 38, "scale": 0.8}]
    if mark in ("sweat", "汗"):                      # 汗は頭のすぐ横に付ける
        return ctx.fit("sweat", (at[0] + 9, at[1] + 22), 24, {})
    size = {"?": 38, "？": 38, "!": 36, "！": 36}.get(mark, 40)
    return ctx.fit(mark, (at[0] + 14, at[1] - 4), size, {})
