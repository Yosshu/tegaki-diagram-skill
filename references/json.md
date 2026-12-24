# JSON の書き方

いちばん小さい例。

```json
{
  "title": "お茶をいれる",
  "layout": {
    "type": "row",
    "items": [
      {"type": "box", "id": "boil", "text": "お湯をわかす"},
      {"type": "cup", "id": "tea", "caption": "そそぐ"},
      {"type": "person", "id": "me", "mood": "うれしい", "says": "おいしい"}
    ]
  },
  "links": [
    {"from": "boil", "to": "tea"},
    {"from": "tea", "to": "me", "label": "3分待つ"}
  ]
}
```

長さの単位は u（出力画像では 1u = 2px）。文字の大きさはふつう 36u、下の言葉は 32u。変える必要はほとんど無い。

## 一番外側

| 項目 | 内容 |
|---|---|
| `title` | 題名。省ける。`{"text": "…", "underline": false, "align": "left"}` とも書ける |
| `layout` | 図の中身（必ず書く） |
| `links` | 矢印の並び |
| `define` | その場で描いた絵、使い回すキャラクター（[draw-your-own.md](draw-your-own.md)） |
| `characters` | 別のファイルに保存したキャラクターを読み込む。例 `"characters": "mycat.json"` |
| `size` | 頼まれたときだけ。`"16:9"`（比率）、`"1280x640"`（px ちょうど） |
| `background` | 頼まれたときだけ `"transparent"` |

## 並べ方（layout の type）

どれも `items` に部品を並べる。入れ子にしてよい。`gap` で間隔を変える。

| type | 並べ方 | 主な項目 |
|---|---|---|
| `row` | 横に並べる | `align`: center / top / bottom、`wrap`: 1 段の数（3 など）か `"auto"`、`row_gap`。矢印があるときは、折り返すと次の段が右から左へ進む（いつも左からにするなら `"snake": false`） |
| `col` | 縦に並べる | `align`: center / left / right |
| `grid` | 格子に並べる | `cols`、`row_gap`、`equal`: 列の幅をそろえる |
| `cycle` | 丸く並べて、時計回りの矢印でつなぐ | `center`: 真ん中の部品、`arrows`: false で矢印なし |
| `tree` | 階層。部品に `children` を書くと下にぶら下がる | `row_gap` |
| `timeline` | 時系列。項目は `{"time": "4月", "text": "企画", "art": "bulb", "strong": true}` | |
| `panels` | コマ割り。項目は `{"title": "朝", "text": "下の言葉", "items": [...]}`。中は `free` と同じ | `cols` |
| `free` | 自由に置く。部品に `"at": [横, 縦]` を書く。下と右が正の向き | 部品に `"anchor": "bottom"` を書くと、at が足元の位置になる |
| `group` | 点線で囲む。`title` を付けられる | `layout`: 中の並べ方（row / col / grid）、`frame`: `"solid"` で実線、`"none"` で線なし |
| `window` | ブラウザの枠。`url` を書ける | `layout`（ふつうは縦並び） |
| `screen` | スマホの枠 | `layout`（ふつうは縦並び） |

## 図形

| type | 内容 |
|---|---|
| `box` `ellipse` `circle` `diamond` `note` `bubble` `thought` | 四角、丸、真丸、ひし形、付箋、吹き出し、考え中。`text` を中に書く。`w` `h` で大きさ、`icon` で中に絵、`fill: "hatch"` で斜線、`dash: true` で点線の枠 |
| `text` | 文字だけ。`size`: small / normal / large / title か数字、`underline: true`、`align`、`wrap`: 折り返す幅 |
| `line` | 区切り線。長さは自動。`dash`、`dir: "v"` で縦 |
| `button` `input` `image` `lines` | 画面のラフ用。ボタン、入力欄、画像の場所、文章の場所 |
| `space` | すき間。`w` `h` |

`items` の中に文字だけを書くと `text` になる（`tree` の中では `box` になる）。改行は `\n`。

## どの部品にも書けること

| 項目 | 内容 |
|---|---|
| `id` | 矢印でつなぐための名前。付けておくと、言葉を直しても線の形が変わらない |
| `caption` | 下にそえる言葉。`caption_side`: top / left / right、`caption_wrap`: 折り返す幅、`caption_size`: 文字の大きさ |
| `says` `thinks` | 吹き出し、考え中の吹き出し。`{"text": "はい", "side": "right"}` で場所を変える（top / top-left / top-right / left / right） |
| `strong` | `true` で少し太い。1 枚に 1 か所を目安に。枠の無い入れ物（`row`、`"frame": "none"` の `group` など）に付けると、中の部品もまとめて太くなる |
| `color` | 頼まれたときだけ。red blue green yellow orange pink purple brown gray か `#RRGGBB` |

イラストの部品には、さらに `scale`（大きさ）、`flip`（左右反転）、`rotate`（傾き）、`mood` `pose` `wear` `hold` `mark` を書ける（[parts.md](parts.md)）。

## 矢印（links）

`{"from": "id", "to": "id"}` が基本。向き、長さ、曲がりは自動で決まる。

| 項目 | 内容 |
|---|---|
| `label` | そえる言葉。`label_side`: above / below / left / right |
| `dash` | 点線（戻り、任意、弱いつながり） |
| `both` | 両側に矢先 |
| `head` | `false` で矢先なし |
| `from_side` `to_side` | 出る辺と入る辺（left / right / top / bottom）。遠回りの矢印や、戻る矢印に使う |
| `curve` | 曲がりの強さ。0.3 など。負の数で逆向き |

往復は、矢印を 2 本書く。自動で上下に分かれる。`group` の中の部品から外へ矢印を引いてもよい（枠をまたいで描かれる）。強調した部品へ向かう矢印は、自動で太くなる。

## 型ごとの例

関係図（入れ子と往復）

```json
{"layout": {"type": "row", "gap": 170, "items": [
   {"type": "person", "id": "user", "caption": "お客さん"},
   {"type": "group", "id": "shop", "title": "お店", "items": [
      {"type": "robot", "id": "clerk", "caption": "受付"},
      {"type": "database", "id": "stock", "caption": "在庫"}]}]},
 "links": [{"from": "user", "to": "shop", "label": "注文"}, {"from": "shop", "to": "user", "label": "商品"}]}
```

分かれ道のある流れ

```json
{"layout": {"type": "col", "gap": 90, "items": [
   {"type": "person", "id": "ask", "pose": "think", "caption": "速さを測る"},
   {"type": "diamond", "id": "ok", "text": "足りた？"},
   {"type": "row", "gap": 170, "items": [
      {"type": "person", "id": "done", "pose": "banzai", "mood": "happy", "caption": "おわり"},
      {"type": "tools", "id": "more", "caption": "次の手を足す"}]}]},
 "links": [{"from": "ask", "to": "ok"}, {"from": "ok", "to": "done", "label": "はい"}, {"from": "ok", "to": "more", "label": "いいえ", "dash": true}]}
```

階層

```json
{"layout": {"type": "tree", "items": [
   {"text": "会社", "children": [
      {"text": "作る", "children": ["設計", "開発"]},
      {"text": "売る", "children": ["営業", "広告"]}]}]}}
```

循環

```json
{"layout": {"type": "cycle", "center": {"type": "kari", "mood": "happy"}, "items": [
   {"type": "box", "text": "ためす"}, {"type": "box", "text": "見る"}, {"type": "box", "text": "直す"}]}}
```

時系列

```json
{"layout": {"type": "timeline", "items": [
   {"time": "4月", "text": "考える", "art": "bulb"},
   {"time": "5月", "text": "作る", "art": {"type": "person", "pose": "pc"}},
   {"time": "6月", "text": "公開！", "art": "rocket", "strong": true}]}}
```

画面のラフ

```json
{"layout": {"type": "screen", "items": [
   {"type": "text", "text": "ログイン"}, {"type": "input", "text": "メール"}, {"type": "button", "text": "入る"}]}}
```

比較、たとえ話、場面の絵、4 コマ、その場で描いた絵の例は [examples](../examples) にある。

## 警告が出たら

| 警告 | 直し方 |
|---|---|
| 横に広すぎます | `row` に `"wrap": 3` を付ける、`col` に変える、図を分ける |
| 縦に長すぎます | 近い物を `row` で横に並べる、図を分ける |
| 重なり | `gap` を広げる。`free` なら `at` を直す |
| 矢印が上を通っています | 並び順を変える、`from_side` / `to_side` を書く |
| 矢印が短すぎます | `gap` を広げる |
| 「少し太い」が多い | `strong` を 1 か所に減らす |
| 太くするとつぶれる字 | そのままでよい |
| 線データが無い字はフォントで | 手書き風のフォントで代わりに描いている。形を目で見て確かめる |
