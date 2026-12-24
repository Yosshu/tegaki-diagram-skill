"""物。輪郭を 1 本線で、中の線は少なめに。mood を付けると顔が付く。"""
import math

from . import part
from .characters import pencil_ops


def _mood(o, cx, cy, r):
    if o.get("mood") is None:
        return []
    return [{"face": [cx, cy, r], "mood": o["mood"], "cheeks": o.get("cheeks", False)}]


def _lines(x0, x1, ys, last=0.6, thin=0.8):
    out = []
    for i, y in enumerate(ys):
        e = x1 if i < len(ys) - 1 else x0 + (x1 - x0) * last
        out.append({"line": [[x0, y], [e, y]], "thin": thin})
    return out


@part("物", "document", "書類", "文書", "ファイル", "紙")
def document(o, ctx):
    ops = [{"line": [[-42, -56], [20, -56], [42, -33], [42, 56], [-42, 56]], "close": True},
           {"line": [[20, -56], [20, -33], [42, -33]], "thin": 0.9}]
    return ops + (_mood(o, 0, 0, 38) or _lines(-27, 27, (-32, -14, 4, 22, 40))[1:] + [{"line": [[-27, -32], [6, -32]], "thin": 0.8}])


@part("物", "documents", "書類の束", "資料")
def documents(o, ctx):
    return [{"rect": [-44, -56, 78, 104], "round": 5, "rotate": -9}, {"rect": [-38, -54, 78, 104], "round": 5, "rotate": 5},
            {"group": _lines(-22, 24, (-30, -13, 4, 21)), "rotate": 5}]


@part("物", "book", "本")
def book(o, ctx):
    return [
        {"curve": [[0, 40, 1], [-28, 30], [-62, 36, 1], [-62, -34, 1], [-28, -40], [0, -29, 1]], "close": True},
        {"curve": [[0, 40, 1], [28, 30], [62, 36, 1], [62, -34, 1], [28, -40], [0, -29, 1]], "close": True},
        {"curve": [[-49, -19], [-30, -23], [-13, -17]], "thin": 0.75}, {"curve": [[-49, -3], [-30, -7], [-13, -1]], "thin": 0.75},
        {"curve": [[-49, 13], [-30, 9], [-13, 15]], "thin": 0.75},
        {"curve": [[13, -17], [30, -23], [49, -19]], "thin": 0.75}, {"curve": [[13, -1], [30, -7], [49, -3]], "thin": 0.75},
        {"curve": [[13, 15], [30, 9], [49, 13]], "thin": 0.75},
    ]


@part("物", "books", "本の山", "積んだ本")
def books(o, ctx):
    return [{"rect": [-54, 18, 108, 26], "round": 6}, {"line": [[-38, 19], [-38, 43]], "thin": 0.8}, {"line": [[-30, 19], [-30, 43]], "thin": 0.8},
            {"rect": [-46, -9, 96, 26], "round": 6, "fill": "hatch"},
            {"rect": [-52, -36, 92, 26], "round": 6}, {"line": [[24, -35], [24, -11]], "thin": 0.8}]


@part("物", "pencil", "えんぴつ", "鉛筆")
def pencil(o, ctx):
    return [{"group": pencil_ops(124), "rotate": o.get("tilt", 28)}]


@part("物", "memo", "メモ", "ノート")
def memo(o, ctx):
    rings = [{"line": [[x, -58], [x, -44]], "thin": 1.0} for x in (-28, -10, 8, 26)]
    return [{"rect": [-44, -50, 86, 104], "round": 8}] + rings + (_mood(o, 0, 4, 38) or _lines(-28, 27, (-22, -4, 14, 32)))


@part("物", "key", "鍵", "かぎ", "カギ")
def key(o, ctx):
    return [{"line": [[-8, -7], [62, -7], [62, 7], [50, 7], [50, 20], [40, 20], [40, 7], [30, 7], [30, 15], [21, 15], [21, 7], [-8, 7]],
             "close": True},
            {"circle": [-33, 0, 29]}, {"circle": [-40, 0, 9], "thin": 0.9}] + _mood(o, -30, 0, 26)


@part("物", "lock", "錠", "南京錠", "ロック")
def lock(o, ctx):
    return [{"curve": [[-26, 0, 1], [-26, -26], [-20, -46], [0, -54], [20, -46], [26, -26], [26, 0, 1], [15, 0, 1], [15, -25],
                       [10, -38], [0, -43], [-10, -38], [-15, -25], [-15, 0, 1]], "close": True},
            {"rect": [-42, -8, 84, 62], "round": 12}] + (_mood(o, 0, 20, 36) or [
                {"circle": [0, 17, 6.5], "fill": "black", "shut": True}, {"line": [[0, 20], [0, 34]]}])


@part("物", "magnifier", "虫めがね", "検索", "虫眼鏡")
def magnifier(o, ctx):
    return [{"line": [[24, 21], [31, 14], [62, 45], [62, 55], [54, 56], [22, 24]], "close": True, "fill": "hatch", "density": 1.3},
            {"circle": [-8, -14, 41]}, {"circle": [-8, -14, 33], "thin": 0.85}] + (_mood(o, -8, -14, 34) or [
                {"arc": [-8, -14, 23, 23, 195, 250], "thin": 0.85}])


@part("物", "package", "荷物", "box", "箱", "段ボール", "ダンボール")
def box(o, ctx):
    return [{"rect": [-50, -36, 100, 78], "round": 5},
            {"line": [[-50, -14], [50, -14]], "thin": 0.9},
            {"line": [[-9, -36], [9, -36], [9, 2], [4, -3], [0, 2], [-4, -3], [-9, 2]], "close": True, "thin": 0.85, "fill": "hatch",
             "density": 1.1, "shut": True}] + (_mood(o, 0, 14, 36) or [
                {"line": [[22, 31], [40, 31]], "thin": 0.75}])


@part("物", "gift", "プレゼント", "贈り物")
def gift(o, ctx):
    return [{"rect": [-42, -14, 84, 62], "round": 5}, {"rect": [-8, -14, 16, 62], "round": 1, "fill": "hatch", "thin": 0.85, "shut": True},
            {"rect": [-49, -30, 98, 19], "round": 5}, {"rect": [-8, -30, 16, 19], "round": 1, "fill": "hatch", "thin": 0.85, "shut": True},
            {"curve": [[0, -31, 1], [-12, -53], [-29, -52], [-27, -36]], "close": True},
            {"curve": [[0, -31, 1], [12, -53], [29, -52], [27, -36]], "close": True}] + _mood(o, 0, 14, 34)


@part("物", "clock", "時計")
def clock(o, ctx):
    a = math.radians(float(o.get("hour", 10)) * 30 - 90)
    b = math.radians(float(o.get("minute", 10)) * 6 - 90)
    a += math.radians(float(o.get("minute", 10)) / 2)
    ticks = [{"line": [[40 * math.cos(math.radians(t)), 40 * math.sin(math.radians(t))],
                       [46 * math.cos(math.radians(t)), 46 * math.sin(math.radians(t))]], "thin": 0.85} for t in (0, 90, 180, 270)]
    return [{"circle": [0, 0, 54]}] + ticks + [
        {"line": [[0, 0], [25 * math.cos(a), 25 * math.sin(a)]]}, {"line": [[0, 0], [37 * math.cos(b), 37 * math.sin(b)]], "thin": 0.85},
        {"dot": [0, 0, 3.2]}] + _mood(o, 0, 8, 36)


@part("物", "alarm", "目覚まし時計", "目覚まし")
def alarm(o, ctx):
    return [{"line": [[-26, 38], [-36, 54]]}, {"line": [[26, 38], [36, 54]]}, {"line": [[0, -44], [0, -56]]},
            {"curve": [[-44, -26, 1], [-48, -46], [-32, -56], [-14, -46, 1]], "close": True, "fill": "hatch"},
            {"curve": [[44, -26, 1], [48, -46], [32, -56], [14, -46, 1]], "close": True, "fill": "hatch"},
            {"circle": [0, 0, 45]}, {"circle": [0, 0, 36], "thin": 0.8},
            {"arc": [0, -8, 72, 66, 196, 222], "thin": 0.85}, {"arc": [0, -8, 72, 66, 318, 344], "thin": 0.85}] + (
                _mood(o, 0, 0, 36) or [{"line": [[0, 0], [0, -24]]}, {"line": [[0, 0], [16, 9]]}, {"dot": [0, 0, 3]}])


@part("物", "calendar", "カレンダー", "予定")
def calendar(o, ctx):
    label = o.get("label")
    ops = [{"rect": [-50, -46, 100, 98], "round": 9}, {"curve": [[-50, -20], [0, -21], [50, -20]], "thin": 0.9},
           {"line": [[-26, -56], [-26, -38]]}, {"line": [[26, -56], [26, -38]]}]
    if label:
        return ops + [{"text": str(label), "at": [0, 16], "size": 44}]
    dots = [{"rect": [x - 5, y - 5, 10, 10], "round": 2, "thin": 0.75, "shut": True, "fill": "hatch" if (x, y) == (0, 14) else "white",
             "density": 1.6} for y in (-4, 14, 32) for x in (-28, 0, 28)]
    return ops + (_mood(o, 0, 14, 38) or dots)


@part("物", "gear", "歯車", "設定", "ギア")
def gear(o, ctx):
    pts, n = [], 8
    for i in range(n):
        c = 360 / n * i
        for da, r in ((-13.5, 41), (-9.5, 54), (9.5, 54), (13.5, 41)):
            t = math.radians(c + da - 90)
            pts.append([r * math.cos(t), r * math.sin(t)])
    ops = [{"line": pts, "close": True}]
    return ops + (_mood(o, 0, 0, 36) or [{"circle": [0, 0, 17]}])


@part("物", "mail", "メール", "手紙", "封筒")
def mail(o, ctx):
    return [{"rect": [-58, -38, 116, 78], "round": 7}] + (
        [{"curve": [[-54, -35, 1], [0, 1], [54, -35, 1]], "thin": 0.95}] + _mood(o, 0, 14, 32)
        + ([] if o.get("mood") else [{"line": [[-54, 36], [-20, 4]], "thin": 0.8}, {"line": [[54, 36], [20, 4]], "thin": 0.8}]))


@part("物", "plane", "紙飛行機", "送信", "紙ひこうき")
def plane(o, ctx):
    return [{"line": [[-54, -4], [56, -46], [22, 40], [-6, 16]], "close": True},
            {"line": [[-6, 16], [56, -46], [-20, 6], [-18, 40]], "close": True, "fill": "hatch"},
            {"line": [[-18, 40], [3, 24]], "thin": 0.9},
            {"curve": [[-34, 44], [-48, 52], [-64, 50]], "thin": 0.75}, {"curve": [[-46, 24], [-58, 30], [-72, 28]], "thin": 0.75}]


@part("物", "folder", "フォルダ", "フォルダー")
def folder(o, ctx):
    return [{"line": [[-56, -38], [-20, -38], [-10, -25], [54, -25], [54, 42], [-56, 42]], "close": True},
            {"line": [[-56, 42], [-48, -8], [62, -8], [54, 42]], "close": True}] + _mood(o, 2, 14, 34)


@part("物", "database", "データベース", "DB", "ストレージ")
def database(o, ctx):
    return [{"curve": [[-44, -40, 1], [-44, 40, 1], [-28, 51], [0, 55], [28, 51], [44, 40, 1], [44, -40, 1], [0, -40]], "close": True},
            {"ellipse": [0, -40, 44, 14]},
            {"curve": [[-44, -13], [-26, -2], [0, 1], [26, -2], [44, -13]], "thin": 0.9},
            {"curve": [[-44, 14], [-26, 25], [0, 28], [26, 25], [44, 14]], "thin": 0.9 if not o.get("mood") else 0.01}][:4 if not o.get("mood") else 2] \
        + _mood(o, 0, 8, 38)


@part("物", "monitor", "モニター", "画面", "デスクトップPC")
def monitor(o, ctx):
    return [{"line": [[-8, 32], [8, 32], [11, 50], [-11, 50]], "close": True}, {"line": [[-30, 51], [30, 51]]},
            {"rect": [-64, -50, 128, 84], "round": 10}] + (_mood(o, 0, -10, 40) or _lines(-44, 40, (-28, -10, 8)))


@part("物", "browser", "ブラウザ", "Webページ", "ウェブページ", "サイト")
def browser(o, ctx):
    return [{"rect": [-66, -50, 132, 102], "round": 10}, {"line": [[-66, -28], [66, -28]], "thin": 0.9},
            {"circle": [-53, -39, 3.4], "thin": 0.75}, {"circle": [-41, -39, 3.4], "thin": 0.75},
            {"rect": [-28, -45, 80, 11], "round": 5, "thin": 0.75, "shut": True}] + (_mood(o, 0, 8, 38) or [
                {"rect": [-50, -14, 42, 50], "round": 5, "thin": 0.85, "fill": "hatch"}] + _lines(8, 50, (-8, 8, 24)))


@part("物", "chart", "グラフ", "棒グラフ")
def chart(o, ctx):
    bars = [{"rect": [x, 40 - h, 18, h], "round": 2, "fill": f, "shut": True} for x, h, f in
            ((-38, 26, "white"), (-11, 46, "white"), (16, 72, "hatch"))]
    return [{"line": [[-52, -48], [-52, 41], [54, 41]]}] + bars


@part("物", "coin", "お金", "コイン", "硬貨")
def coin(o, ctx):
    return [{"circle": [0, 0, 44]}, {"circle": [0, 0, 35], "thin": 0.8}] + (_mood(o, 0, 0, 36) or [
        {"text": o.get("label", "¥"), "at": [0, 0], "size": 46}])


@part("物", "cup", "コーヒー", "カップ", "お茶", "マグカップ")
def cup(o, ctx):
    return [{"curve": [[30, -14, 1], [54, -15], [61, 2], [50, 17], [28, 22, 1]], "close": True},
            {"curve": [[30, -5, 1], [48, -6], [51, 3], [45, 10], [28, 13, 1]], "close": True, "thin": 0.85},
            {"curve": [[-38, -22, 1], [-36, 14], [-27, 32], [-14, 38], [14, 38], [27, 32], [36, 14], [38, -22, 1]], "close": True},
            {"curve": [[-12, -34], [-18, -43], [-10, -51], [-15, -60]], "thin": 0.8},
            {"curve": [[8, -34], [2, -43], [10, -51], [5, -60]], "thin": 0.8}] + _mood(o, 0, 4, 36)


@part("物", "bag", "かばん", "カバン", "鞄")
def bag(o, ctx):
    return [{"curve": [[-18, -26, 1], [-17, -44], [17, -44], [18, -26, 1], [10, -26, 1], [9, -36], [-9, -36], [-10, -26, 1]], "close": True},
            {"rect": [-54, -27, 108, 72], "round": 10}, {"curve": [[-54, 2], [0, 12], [54, 2]], "thin": 0.9},
            {"rect": [-8, 3, 16, 14], "round": 3, "shut": True}]


@part("物", "cart", "買い物かご", "カート", "ショッピングカート")
def cart(o, ctx):
    return [{"line": [[-62, -42], [-46, -42], [-30, 22], [40, 22]]},
            {"line": [[-42, -28], [54, -28], [42, 8], [-33, 8]], "close": True, "fill": "hatch", "density": 0.8},
            {"circle": [-22, 38, 8]}, {"circle": [32, 38, 8]}]


@part("物", "flag", "旗", "ゴール", "目標")
def flag(o, ctx):
    return [{"line": [[-30, -56], [-30, 56]]},
            {"curve": [[-30, -52, 1], [-8, -58], [16, -48], [42, -53, 1], [40, -12, 1], [16, -8], [-8, -18], [-30, -12, 1]],
             "close": True, "fill": "hatch" if o.get("fill", True) else "white"}, {"curve": [[-46, 56], [-30, 53], [-14, 56]]}]


@part("物", "star", "星")
def star(o, ctx):
    pts = []
    for i in range(10):
        r = 50 if i % 2 == 0 else 24
        t = math.radians(36 * i - 90)
        pts.append([r * math.cos(t), r * math.sin(t)])
    return [{"line": pts, "close": True, "fill": o.get("fill", "white")}] + _mood(o, 0, 0, 30)


@part("物", "heart", "ハート")
def heart(o, ctx):
    return [{"curve": [[0, 44, 1], [-36, 12], [-48, -14], [-36, -38], [-14, -38], [0, -20, 1], [14, -38], [36, -38], [48, -14],
                       [36, 12]], "close": True, "fill": o.get("fill", "white")}] + _mood(o, 0, -6, 34)


@part("物", "bell", "ベル", "通知", "お知らせ")
def bell(o, ctx):
    return [{"ellipse": [0, 43, 10, 9]}, {"circle": [0, -48, 6]},
            {"curve": [[-46, 36, 1], [-34, 20], [-32, -14], [-18, -38], [0, -43], [18, -38], [32, -14], [34, 20], [46, 36, 1], [0, 38]],
             "close": True}] + _mood(o, 0, 2, 32) + [
        {"arc": [0, -8, 58, 54, 200, 226], "thin": 0.85}, {"arc": [0, -8, 58, 54, 314, 340], "thin": 0.85}]


@part("物", "camera", "カメラ", "写真")
def camera(o, ctx):
    return [{"line": [[-18, -28], [-11, -43], [13, -43], [20, -28]], "close": True}, {"rect": [-56, -29, 112, 74], "round": 11},
            {"circle": [0, 8, 25]}, {"circle": [0, 8, 14], "thin": 0.85, "fill": "hatch", "density": 1.4}, {"dot": [40, -14, 3.6]}]


@part("物", "mic", "マイク", "録音")
def mic(o, ctx):
    return [{"line": [[0, 34], [0, 52]]}, {"line": [[-20, 53], [20, 53]]}, {"arc": [0, -2, 31, 36, 0, 180]},
            {"rect": [-18, -56, 36, 74], "round": 18, "fill": "hatch", "density": 0.9}]


@part("物", "trash", "ゴミ箱", "ごみ箱", "削除")
def trash(o, ctx):
    return [{"line": [[-34, -26], [34, -26], [27, 50], [-27, 50]], "close": True}, {"rect": [-42, -37, 84, 12], "round": 5, "shut": True},
            {"curve": [[-12, -38], [-10, -48], [10, -48], [12, -38]]}] + (_mood(o, 0, 8, 34) or [
                {"line": [[-13, -12], [-10, 37]], "thin": 0.8}, {"line": [[0, -12], [0, 37]], "thin": 0.8}, {"line": [[13, -12], [10, 37]], "thin": 0.8}])


@part("物", "tools", "道具", "工具", "レンチ")
def tools(o, ctx):
    return [{"group": [{"curve": [[-9, -8, 1], [-9, 50], [0, 57], [9, 50], [9, -8, 1], [22, -20], [24, -40], [12, -54, 1], [10, -34, 1],
                                  [-10, -34, 1], [-12, -54, 1], [-24, -40], [-22, -20]], "close": True}, {"circle": [0, 44, 4], "thin": 0.8}],
             "rotate": 38}]


@part("物", "brain", "頭の中", "脳", "頭脳")
def brain(o, ctx):
    return [{"curve": [[0, -38, 1], [14, -47], [30, -43, 1], [44, -36], [49, -18, 1], [58, -4], [52, 14, 1], [44, 32], [24, 33, 1], [12, 42],
                       [0, 36, 1], [-12, 42], [-24, 33, 1], [-44, 32], [-52, 14, 1], [-58, -4], [-49, -18, 1], [-44, -36], [-30, -43, 1],
                       [-14, -47]], "close": True}] + (
        _mood(o, 0, -2, 40) or [
            {"curve": [[0, -37], [2, 0], [0, 31]], "thin": 0.85},
            {"curve": [[-44, -22], [-28, -20], [-24, -6]], "thin": 0.8}, {"curve": [[-52, 8], [-34, 6], [-22, 18]], "thin": 0.8},
            {"curve": [[44, -22], [28, -20], [24, -6]], "thin": 0.8}, {"curve": [[52, 8], [34, 6], [22, 18]], "thin": 0.8}])


@part("物", "desk", "机", "テーブル")
def desk(o, ctx):
    return [{"line": [[-62, -20], [-64, 44]]}, {"line": [[62, -20], [64, 44]]}, {"rect": [-78, -32, 156, 12], "round": 5}]


@part("物", "chair", "いす", "椅子", "イス")
def chair(o, ctx):
    return [{"line": [[-24, 8], [-27, 52]]}, {"line": [[24, 8], [27, 52]]}, {"rect": [-25, -56, 50, 44], "round": 10},
            {"line": [[-16, -12], [-17, 0]]}, {"line": [[16, -12], [17, 0]]}, {"rect": [-32, -1, 64, 12], "round": 5}]


@part("物", "shelf", "棚", "本棚", "引き出し")
def shelf(o, ctx):
    ops = [{"rect": [-54, -62, 108, 122], "round": 6}, {"line": [[-54, -22], [54, -22]]}, {"line": [[-54, 19], [54, 19]]}]

    def book(x, y, w, h, fill="white", lean=0):
        b = {"rect": [-w / 2, -h, w, h], "round": 1.5, "fill": fill, "thin": 0.85, "shut": True, "density": 1.2}
        lift = abs(math.sin(math.radians(lean))) * w / 2
        return {"group": [b], "at": [x + w / 2, y - lift], "rotate": lean}

    ops += [book(-46, -23.5, 10, 27), book(-36, -23.5, 12, 30, "hatch"), book(-24, -23.5, 9, 25), book(-15, -23.5, 11, 29),
            book(0, -23.5, 9, 26, "white", -14),
            {"rect": [18, -45, 28, 21], "round": 3, "thin": 0.85, "shut": True}, {"line": [[27, -36], [37, -36]], "thin": 0.75},
            {"rect": [-45, -8, 40, 25], "round": 3, "thin": 0.85, "shut": True}, {"line": [[-32, 3], [-18, 3]], "thin": 0.75},
            book(6, 17.5, 11, 28, "hatch"), book(17, 17.5, 9, 25), book(26, 17.5, 12, 29), book(38, 17.5, 9, 26),
            {"rect": [-46, 48, 38, 10], "round": 2.5, "thin": 0.85, "shut": True},
            {"rect": [-43, 38, 33, 10], "round": 2.5, "thin": 0.85, "shut": True, "fill": "hatch", "density": 1.2},
            {"rect": [-45, 28, 35, 10], "round": 2.5, "thin": 0.85, "shut": True},
            book(4, 58, 10, 27), book(14, 58, 9, 25), book(23, 58, 12, 30, "hatch"), book(35, 58, 10, 26)]
    return ops


@part("物", "rocket", "ロケット", "リリース")
def rocket(o, ctx):
    return [{"group": [
        {"curve": [[-18, 18, 1], [-36, 34], [-36, 52, 1], [-14, 40, 1]], "close": True, "fill": "hatch"},
        {"curve": [[18, 18, 1], [36, 34], [36, 52, 1], [14, 40, 1]], "close": True, "fill": "hatch"},
        {"curve": [[-9, 42], [-10, 56], [0, 70, 1], [10, 56], [9, 42]], "close": True, "thin": 0.9},
        {"curve": [[0, -64, 1], [18, -38], [22, -4], [15, 42, 1], [-15, 42, 1], [-22, -4], [-18, -38]], "close": True},
        {"circle": [0, -14, 10]}] + _mood(o, 0, 12, 26), "rotate": o.get("tilt", 24)}]


@part("物", "car", "車", "くるま", "自動車")
def car(o, ctx):
    return [{"curve": [[-36, -10, 1], [-24, -38], [-14, -42], [16, -42], [26, -37], [42, -10, 1]], "close": True},
            {"line": [[2, -41], [2, -12]], "thin": 0.85},
            {"rect": [-64, -12, 128, 40], "round": 14}, {"circle": [-34, 28, 15]}, {"circle": [34, 28, 15]},
            {"circle": [-34, 28, 5.5], "thin": 0.85}, {"circle": [34, 28, 5.5], "thin": 0.85}, {"line": [[48, 4], [58, 4]], "thin": 0.9}]


@part("物", "truck", "トラック", "配送", "配達")
def truck(o, ctx):
    return [{"line": [[22, -22], [46, -22], [62, 2], [62, 28], [22, 28]], "close": True},
            {"line": [[32, -13], [43, -13], [52, 3], [32, 3]], "close": True, "thin": 0.85, "shut": True},
            {"rect": [-66, -44, 88, 72], "round": 6}, {"circle": [-38, 30, 13]}, {"circle": [40, 30, 13]},
            {"circle": [-38, 30, 4.6], "thin": 0.85}, {"circle": [40, 30, 4.6], "thin": 0.85}] + _mood(o, -22, -10, 34)


@part("物", "ball", "ボール")
def ball(o, ctx):
    return [{"circle": [0, 0, 38]}, {"curve": [[-28, -25], [-6, -6], [-10, 36]], "thin": 0.85}, {"curve": [[6, -37], [14, -8], [37, 6]], "thin": 0.85}]


@part("物", "onigiri", "おにぎり", "food", "ごはん", "お弁当")
def food(o, ctx):
    return [{"curve": [[0, -44], [16, -34], [42, 14], [38, 32], [20, 37], [-20, 37], [-38, 32], [-42, 14], [-16, -34]], "close": True},
            {"rect": [-15, 9, 30, 28], "round": 2, "fill": "hatch", "density": 1.6, "shut": True}] + _mood(o, 0, -12, 32)


@part("物", "faucet", "蛇口", "水道")
def faucet(o, ctx):
    return [{"line": [[-6, -30], [-6, -44]]}, {"rect": [-26, -52, 40, 10], "round": 5, "shut": True},
            {"curve": [[-52, -22, 1], [10, -22], [34, -12], [36, 14, 1], [20, 14, 1], [18, 2], [6, -3], [-52, -3, 1]], "close": True},
            {"rect": [-60, -28, 10, 31], "round": 3, "shut": True},
            {"curve": [[28, 24, 1], [35, 38], [28, 46], [21, 38]], "close": True, "thin": 0.9}]


# --- しるし -----------------------------------------------------------------
@part("しるし", "check", "チェック", "まる印", "OK")
def check(o, ctx):
    return [{"curve": [[-30, 2], [-10, 26, 1], [34, -28]], "strong": True}]


@part("しるし", "cross", "ばつ", "バツ", "×", "NG")
def cross(o, ctx):
    return [{"curve": [[-25, -25], [1, 2], [25, 25]], "strong": True}, {"curve": [[25, -26], [-1, 1], [-25, 25]], "strong": True}]


@part("しるし", "maru", "まる", "○", "丸印")
def maru(o, ctx):
    return [{"circle": [0, 0, 28], "fill": "none", "strong": True}]


@part("しるし", "question", "はてな", "？", "?")
def question(o, ctx):
    return [{"text": "?", "size": 84}]


@part("しるし", "exclaim", "びっくり", "！", "!")
def exclaim(o, ctx):
    return [{"text": "!", "size": 84}]


@part("しるし", "burst", "ひらめき線", "注目線")
def burst(o, ctx):
    return [{"line": [[-24, -2], [-34, -20]], "thin": 0.95}, {"line": [[0, -8], [0, -30]], "thin": 0.95}, {"line": [[24, -2], [34, -20]], "thin": 0.95}]


@part("しるし", "sparkle", "きらきら", "キラキラ")
def sparkle(o, ctx):
    def s(x, y, r):
        k = r * 0.2
        return {"curve": [[x, y - r, 1], [x + k, y - k], [x + r * 0.74, y, 1], [x + k, y + k], [x, y + r, 1], [x - k, y + k],
                          [x - r * 0.74, y, 1], [x - k, y - k]], "close": True, "shut": True, "thin": 0.9}
    return [s(-8, 4, 26), s(22, -20, 13), s(20, 24, 9)]


@part("しるし", "sweat", "汗", "あせ")
def sweat(o, ctx):
    return [{"curve": [[0, -20, 1], [10, 2], [0, 14], [-10, 2]], "close": True, "shut": True, "thin": 0.9}]


@part("しるし", "zzz", "ぐーぐー", "Zzz")
def zzz(o, ctx):
    return [{"text": "z", "at": [-20, 14], "size": 28}, {"text": "z", "at": [0, -2], "size": 36}, {"text": "Z", "at": [26, -24], "size": 40}]


@part("しるし", "music", "音符", "♪")
def music(o, ctx):
    return [{"ellipse": [-18, 22, 10, 7.5], "rotate": -15, "fill": "black"}, {"ellipse": [18, 16, 10, 7.5], "rotate": -15, "fill": "black"},
            {"line": [[-9, 20], [-9, -24], [27, -31], [27, 13]]}]


@part("しるし", "waves", "電波", "ゆれ")
def waves(o, ctx):
    return [{"arc": [-26, 0, r, r * 1.25, -42, 42], "thin": 0.95} for r in (18, 34, 50)]


@part("しるし", "fire", "火", "炎")
def fire(o, ctx):
    return [{"curve": [[0, 46], [-30, 34], [-34, 8], [-18, -14], [-14, -2, 1], [-4, -24], [2, -50, 1], [22, -22], [30, 4], [28, 34]],
             "close": True}, {"curve": [[0, 40], [-14, 32], [-12, 16], [0, 0, 1], [12, 16], [14, 32]], "close": True, "thin": 0.85}]
