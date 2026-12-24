# 文字の線データ

`strokes.txt.gz` は [KanjiVG](https://kanjivg.tagaini.net/) を加工したものです。

- 元のデータ: KanjiVG, Copyright (C) 2009/2010/2011 Ulrich Apel
- 取得元: https://github.com/KanjiVG/kanjivg （コミット 9b39713b8901dbd8ac7fc69d27935168e3e44553）
- ライセンス: [Creative Commons Attribution-Share Alike 3.0](https://creativecommons.org/licenses/by-sa/3.0/)（全文は [COPYING](COPYING)）

加工した所: SVG から 1 画ごとの線だけを取り出し、座標を 3 次ベジェ曲線にそろえて、1 行 1 文字のテキストにまとめました。書き順の番号、部首などの情報は入っていません。作り方は `tools/build_kanjivg.py` にあります。

加工したこのデータも、元と同じ CC BY-SA 3.0 で配布します。リポジトリのほかの部分の MIT ライセンスは、このフォルダには当てはまりません。
