# note 観測ノート

note(sane_salvia3005)のフォロワーとスキを、毎晩自動で記録してグラフにする。
長屋晴太さんの「note観測ノート」(https://note.com/ha_03ru_01/n/n0c152926b75a)の仕組みを手本にした。

- グラフのページ: https://mokuku2-create.github.io/note-kansoku/
- 毎晩 23:30 ごろ、GitHub Actions(`.github/workflows/daily.yml`)が `collect.py` → `analyze.py` を動かし、`data/` をコミットする。PC の電源は要らない。

## 集めるもの(公開の数字だけ。ログインしない)

| ファイル | 中身 |
|---|---|
| `data/daily.json` | 日ごとのフォロワー・フォロー・記事ごとのスキとコメント |
| `data/notes.json` | 記事の題・公開日時・タグ・note の自動の分類 |
| `data/likes_by_day.json` | 記事ごと・日ごとのスキ。スキの付いた日時から毎回数え直すので、記録を始める前の分も入る(ログインして付いたスキだけ) |
| `data/followers_seed.json` | 記録を始める前のフォロワー数。手で書き留めていた記録(10/7〜11/28 の38点)から |
| `data/summary.json` | グラフのページが読むまとめ(`analyze.py` が作る) |

閲覧数(PV)はログインが要るので入れていない。

## unityroom(2026-11-29 に足した)

- ページ: https://mokuku2-create.github.io/note-kansoku/unityroom.html
- `collect_unityroom.py` が作者ページの作品を見つけ、作品ごとの閲覧・評価・コメントと、板(公開のランキングに見える件数・登録ユーザーの数・1位)を集める。`analyze_unityroom.py` がまとめる。
- 閲覧はページを開いた回数で、人数(UU)ではない。UU は作者の管理画面(ログイン)にしか無いので取らない。
- 板の件数は、期限の切れたゲストの記録が消えるので、登録の総数とは違う。
- 過去の閲覧は、手でつけていた台帳(ClaudeProject3 の docs/unityroom-metrics.md、8/29〜)から読み込んだ(`data/unityroom_seed.json`、減っている点は誤りとして落とした)。

## 決まり

- 1日1回。ページの間は1秒待つ。失敗は3回までやり直し、取れた分だけ書く。
- まとめは「公開から7日のスキ」で比べ、平均だけでなく中央値と本数を並べる(1本の当たりに引っ張られないように)。
- 手元で動かす: `python collect.py && python analyze.py`、見るときは `python -m http.server` で開く(index.html は data/summary.json を読む)。
