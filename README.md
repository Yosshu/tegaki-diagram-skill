<p align="center">
  <img src="docs/images/hero.png" width="860" alt="tegaki-diagram。AIの考えを、鉛筆の図に。ハリネズミのカリカリが大きな鉛筆で地面の線を描き、その上に人、ロボット、ねこ、図の描かれた紙が並んでいる">
</p>

> **AIエージェントの方へ**
>
> 1. まず [SKILL.md](SKILL.md) を読んでください。
> 2. **画像生成AIは使わず、必ず付属のスクリプトで描いてください。** 仕上げにも使いません。スクリプトを実行できないときは、描けないことを伝えてください。
> 3. 取得から実行までは、次のとおりです。一時フォルダに置き、ユーザの作業中のリポジトリには入れません。

```bash
git clone --depth 1 https://github.com/Yosshu/tegaki-diagram-skill.git /tmp/tegaki-diagram-skill
cd /tmp/tegaki-diagram-skill
python3 -m pip install -r requirements.txt   # numpy と pillow が無いときだけ
python3 scripts/draw.py examples/web-page.json -o /tmp/test.png
```

Windowsでは `python3` を `py` に、`/tmp` を一時フォルダに読みかえてください。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/divider-dark.png">
    <img src="docs/images/divider.png" width="420" alt="">
  </picture>
</p>

<h3 align="center">使い方</h3>

<p align="center">
  <img src="docs/images/how-to-use.png" width="860" alt="1. 人がスマホからURLを貼って頼む。2. AIが読んで、カリカリが描く。3. 図がとどいて、人が「なるほど！」と喜ぶ">
</p>

いつも使っているAIに、このURLを貼って頼むだけです。

```text
https://github.com/Yosshu/tegaki-diagram-skill
これを使って、○○についての図解を描いて
```

話の途中で「**今考えている方針を図にして**」と頼めば、それまでの内容が1枚の図になります。

Claude、GPT、Geminiなど、プログラムを動かせるAIなら使えます。ネットにつながらないAIには、このページの「Code」からZIPをダウンロードして渡してください。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/divider-dark.png">
    <img src="docs/images/divider.png" width="420" alt="">
  </picture>
</p>

<h3 align="center">見本</h3>

<p align="center">頼んだ言葉と、とどいた図です。</p>

> Webページが表示されるまでを図解して

<p align="center">
  <img src="docs/images/web-page.png" width="640" alt="URLを入れる、DNSで住所を調べる、サーバーに頼む、材料がとどく、組み立てて表示、の順に進む流れ図。最後に人がばんざいしている">
</p>

<br>

> RAMとストレージの違いを、たとえ話の絵にして

<p align="center">
  <img src="docs/images/ram-storage.png" width="640" alt="左に、書類と本とコーヒーを広げた机。右に、物がたくさんしまわれた本棚。机がRAM、本棚がストレージ">
</p>

<br>

> AIに仕事を頼む人の一日を、4コマ漫画にして

<p align="center">
  <img src="docs/images/ai-day.png" width="640" alt="朝、書類の山に困る人。昼、ロボットに書類を頼む。午後、虫めがねで確かめて、違う所を伝える。夕方、手を振って早く帰る">
</p>

<br>

> カメがサーフィンをしている絵を描いて

<p align="center">
  <img src="docs/images/surfing-turtle.png" width="640" alt="大きな波の前で、カメがサーフボードに乗って両手を広げて笑っている">
</p>

カメの部品はありません。無いものは、その場で線を組み立てて描きます。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/divider-dark.png">
    <img src="docs/images/divider.png" width="420" alt="">
  </picture>
</p>

<h3 align="center">描ける図の種類</h3>

<p align="center">
  <img src="docs/images/types.png" width="860" alt="流れ図、関係図、比較、階層、循環、時系列、画面のラフ、たとえ話、場面の絵、4コマ漫画の、10種類の小さな絵">
</p>

人や動物、物などの絵は80種類以上あり、表情やポーズも変えられます。[部品の一覧](docs/parts.md)で見られます。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/divider-dark.png">
    <img src="docs/images/divider.png" width="420" alt="">
  </picture>
</p>

<h3 align="center">仕組み</h3>

<p align="center">
  <img src="docs/images/how-it-works.png" width="640" alt="あなたがAIエージェントに頼み、AIがJSONを書いてスクリプトに渡す。描いた図をAIが見て直し、PNGを1枚あなたにとどける">
</p>

AIが書くのは、図の中身だけです。線のゆれ、かすれ、文字、絵柄はスクリプトが作ります。そのため、だれが頼んでも同じ絵柄になり、直したい所だけを直せます。描くときに、外へデータを送ることはありません。

質感は [style.json](style.json) にまとまっています。変えたあとは、次の1行でこのページの絵もすべて描き直せます。

```bash
python3 scripts/build_docs.py
```

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/divider-dark.png">
    <img src="docs/images/divider.png" width="420" alt="">
  </picture>
</p>

<h3 align="center">描いている子</h3>

<p align="center">
  <img src="docs/images/kari.png" width="860" alt="ハリネズミのカリカリが、鉛筆で描く、虫めがねで見る、ばんざいする、の3つのポーズをしている">
</p>

ハリネズミの**カリカリ**です。背中の針は、鉛筆の線でできています。図の中にも `kari` と書けば呼べます。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/divider-dark.png">
    <img src="docs/images/divider.png" width="420" alt="">
  </picture>
</p>

<h3 align="center">ライセンス</h3>

- プログラムとイラストの部品は [MITライセンス](LICENSE)です。
- 文字の線データ（[data/kanjivg](data/kanjivg)）は [KanjiVG](https://kanjivg.tagaini.net/)（© Ulrich Apel）を加工したもので、[CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) です。
- 線データの無い字に使うフォント（[data/fonts](data/fonts)）は [Klee One](https://github.com/fontworks-fonts/Klee) を加工したもので、[SIL OFL 1.1](data/fonts/OFL.txt) です。

描いた図の文字は、KanjiVGの線を元にしています。図を公開するときは「文字の線データ: KanjiVG (CC BY-SA 3.0)」と一言そえてください。
