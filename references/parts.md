# 部品の一覧

`{"type": "名前"}` で描ける。英語の名前でも、日本語の名前でもよい。どんな絵かは [docs/images](../docs/images) の `parts-*.png` で見られる。

## 人 `person`（人）

必ず棒人間になる。組み合わせて使う。

```json
{"type": "person", "pose": "point", "mood": "happy", "wear": "tie", "hold": "document", "says": "これです"}
```

- `mood` 表情: smile（ふつう）happy（うれしい）trouble（困る）think（考える）surprise（驚く）idea（ひらめく）focus（集中する）sad（悲しい）sleep（眠い）angry（怒る）wink（ウインク）none（顔なし）
- `pose` ポーズ: stand（立つ）sit（座る）point（指さす）wave（手を振る）banzai（両手を上げる）think（考え込む）pc（PCを使う）phone（スマホを持つ）carry（荷物を持つ）walk（歩く）run（走る）shrug（お手上げ）sleep（居眠り）
- `wear` 身に付ける物: cap（帽子）tie（ネクタイ）glasses（めがね）ribbon（リボン）headphones（ヘッドホン）headset（ヘッドセット）helmet（ヘルメット）chef（コック帽）crown（王冠）straw（麦わら帽子）grad（角帽）scarf（マフラー）backpack（リュック）。`["cap", "glasses"]` のように 2 つ付けてもよい
- `hold` 持ち物: 下の部品の名前をどれでも。大きさは `hold_scale`
- `mark` 頭の上のしるし: `?` `!` sweat burst zzz music heart など

指す向きや歩く向きは `"flip": true` で左右を変える。

## 動物

`mood` `wear` `hold` `says` を、人と同じように付けられる。

cat（ねこ）dog（いぬ）bear（くま）bird（とり）rabbit（うさぎ）fish（さかな）penguin（ペンギン）frog（かえる）

## キャラクター

`mood` で表情を変えられる。`"mood": "none"` で顔を消せる。

- kari（カリカリ）: このスキルのマスコットのハリネズミ。`pose`: draw（鉛筆を持つ）banzai wave point stand
- robot（ロボット）: `pose`: wave banzai stand point pc
- ghost（おばけ）pc（パソコン）phone（スマホ）bulb（電球）server（サーバー）cloud（クラウド）

## 物

`mood` を書くと顔が付くものもある（顔の付かない部品では警告が出る）。truck、car、plane は右向き、fish は左向き。左へ進む段では `"flip": true` で向きを合わせる。shelf は本と箱の入った本棚。

document（書類） documents（書類の束） book（本） books（本の山） pencil（えんぴつ） memo（メモ） key（鍵） lock（錠） magnifier（虫めがね） package（荷物） gift（プレゼント） clock（時計） alarm（目覚まし時計） calendar（カレンダー） gear（歯車） mail（メール） plane（紙飛行機） folder（フォルダ） database（データベース） monitor（モニター） browser（ブラウザ） chart（グラフ） coin（お金） cup（コーヒー） bag（かばん） cart（買い物かご） flag（旗） star（星） heart（ハート） bell（ベル） camera（カメラ） mic（マイク） trash（ゴミ箱） tools（道具） brain（頭の中） desk（机） chair（いす） shelf（棚） rocket（ロケット） car（車） truck（トラック） ball（ボール） onigiri（おにぎり） faucet（蛇口）

## しるし

check（チェック） cross（ばつ） maru（まる） question（はてな） exclaim（びっくり） burst（ひらめき線） sparkle（きらきら） sweat（汗） zzz（ぐーぐー） music（音符） waves（電波） fire（火）

## 場所と自然

house（家） shop（店） school（学校） office（会社） hospital（病院） factory（工場） tree（木） plant（芽） flower（花） mountain（山） road（道） sun（太陽） moon（月） rain（雨） sea（波） globe（地球）

`tree` は、`items` を書かなければ木の絵になる（書くと階層の図になる）。

## 図形

box ellipse circle diamond note bubble thought text line button input image lines group window screen（書き方は [json.md](json.md)）
