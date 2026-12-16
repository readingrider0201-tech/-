# このリポジトリでの作業ルール

## YouTube（vlog）サムネイル作成

vlog のサムネイルを頼まれたら、毎回この方法で作る。

### 作り方
- スクリプトは `thumbnail/make_thumbnail.py`、フォントは `thumbnail/fonts/NotoSerifJP-Black.ttf`
- 動画ごとに `thumbnail/<店名や場所の英字名>/` フォルダを作り、次を置く
  - 素材写真 4 枚: `1`〜`4`（拡張子はそのまま）。1 = 左上 / 2 = 右上 / 3 = 左下 / 4 = 右下
  - `config.json`: `title`（真ん中の文字）と、必要なら `crops`（写真ごとの切り抜き範囲）
- 実行: `python3 thumbnail/make_thumbnail.py thumbnail/<フォルダ名>` → 同じフォルダに `thumbnail.png`（1280×720）
- 見本: `thumbnail/andante/`（旅と暮らしの本屋 アンダンテ）

### デザイン（参考サムネと同じスタイル）
- 4 分割の写真グリッド、写真は少し明るく（明るさ 1.18 倍）
- 真ん中に半透明の黒い帯、白い太字の明朝体タイトル（影つき・1 行・横幅に合わせて自動縮小）
- 写真の並べ方の基本
  - 左上: 本を持っている写真
  - 右上・左下: 店内
  - 右下: 外観
- 切り抜きのコツ
  - 天井はなるべく映さない
  - 看板や店名は真ん中の帯（各写真の帯側およそ 80px）に隠れない位置に置く
  - 外観は建物が大きく見えるように寄せる

### 修正するとき
- 修正のたびに同じ `thumbnail.png` に上書き保存する（別ファイルを増やさない）
- 修正したら作業ブランチにコミットしてプッシュし、完成画像をユーザーに送る

### 完成済みサムネイルの文字だけ変えるとき（素材写真がない場合）
- `thumbnail/<フォルダ名>/` に元画像を `source.png` として置き、`config.json` に `title` と `band`（元の帯の位置: 左, 上, 右, 下 のピクセル）を書く
- 実行: `python3 thumbnail/retitle.py thumbnail/<フォルダ名>` → `thumbnail.png`（上書き）
- 2 行にするときは `title` を `"1行目\n2行目"` にし、`band_height`（帯の高さ、例: 240）を足す
- 見本: `thumbnail/share-lounge-yodoyabashi/`（2 行）

## ライブ配信のサムネイル
- 写真 1 枚の左上に LIVE マーク（赤い輪＋再生ボタン＋「LIVE」）を入れ、明るさと色味を見本の写真に合わせる
- **明るさの見本は `thumbnail/live-2026-12/thumbnail.png`**（2026年12月にユーザーが「この明るさ」と決めたもの。後ろの白い壁の明るさがおよそ 206）
  - `reference`（色の分布を合わせる方式）は写真ごとの服や本の色に引っぱられて、色が濃くなったり白っぽくなったりしやすい
  - なので `{"brightness": 数値}` を使い、後ろの壁の明るさが 205 前後になる数値を選ぶ
  - ユーザーに「明るさは元のまま」と言われたら、`brightness` も `reference` も入れない（例: `thumbnail/live-2026-12-collab/`）
- `thumbnail/<フォルダ名>/` に `photo.jpg` と `config.json` を置く。`"size": [1280, 720]` を入れると、確定版と同じく写真を少し拡大して 1280×720 にする
- 実行: `python3 thumbnail/live_mark.py thumbnail/<フォルダ名>` → `thumbnail.png`（上書き）
- 見本: `thumbnail/live-2026-12/`（ユーザー確定版。1280×720 で、写真を少し拡大して人物と本を大きく見せている）
- 日時などを入れるときは `config.json` に `"caption": "12日（土）20時から"` を足す → LIVE マークの右に半透明の黒い帯＋白い明朝体で入る（見本: `thumbnail/live-2026-12/`）。2 行にするときは `"1行目\n2行目"`
- 文字を目立たせたいときは `"caption_style": "pop"` → 赤い札（白いふち）に、1 行目は白、2 行目は大きな黄色のポップ体（`thumbnail/fonts/MochiyPopOne-Regular.ttf`）。顔や髪にかからない幅にする。ゲストの名札も同じポップな赤い札になり、`label` の最初の空白の前（「ゲスト」）が白・小さめ、後ろ（名前）が白・大きめ（見本: `thumbnail/live-2026-12-collab/`）
- コラボ配信のときは相手の写真を `guest.jpg` として置き、`"guest": {"image": "guest.jpg", "circle": [中心x, 中心y, 半径], "label": "〇〇さん"}` を足す → 右下に白いふちの丸い写真と名前が入る。`"position": "bottom-left"` で左下（見本: `thumbnail/live-2026-12-collab/`）

## OBS の配信開始前・終了後の画面
- 背景写真をぼかして暗くし、真ん中に半透明の黒い帯＋白い明朝体（大きいタイトル＋小さい一言）。1920×1080
- `thumbnail/obs-screens/` に背景写真 `background.jpg` と `config.json`（`screens` に `start` / `end` ごとの `title` と `sub`）を置く
- 実行: `python3 thumbnail/obs_screens.py thumbnail/obs-screens` → `start.png` / `end.png`（上書き）
- コラボ配信のときは `thumbnail/obs-screens-collab/` のように別フォルダを作り、`config.json` に `"style": "pop"`（ポップ体。タイトルは白、サブは黄色）と `"guest": {"image": "guest.jpg", "circle": [中心x, 中心y, 半径], "label": "ゲスト 〇〇さん"}` を足す → 帯の左にゲストの丸い写真と名前が入る

## コラボ配信のサムネイルと画面（毎回この形で作る）
ユーザー確定版: `thumbnail/live-2026-12-collab/`（サムネ）と `thumbnail/obs-screens-collab/`（開始前・終了後）。新しいコラボのときは、この 2 つのフォルダをコピーして写真と文字だけ差し替える。
- サムネ（`python3 thumbnail/live_mark.py thumbnail/<フォルダ名>`）
  - メインは読書ライダーの写真（`photo.jpg`）。明るさは元のまま（`brightness` も `reference` も入れない）、`"size": [1280, 720]`
  - 左上に LIVE マーク、その右に `"caption": "〇月〇日（〇）〇時から\nコラボ配信"` を `"caption_style": "pop"` で（赤い札、1 行目は白、「コラボ配信」は大きな黄色）
  - ゲストは `guest.jpg`（プロフィール画面のスクショでも可。丸い写真の位置を `circle` に）を左下に丸く（`"position": "bottom-left"`）、名札は `"label": "ゲスト 〇〇さん"`（赤い札に白文字のポップ体）
- 開始前・終了後（`python3 thumbnail/obs_screens.py thumbnail/<フォルダ名>`）
  - 背景はサムネと同じ写真、`"style": "pop"`、ゲストの丸い写真と名前を左に、サブは「読書ライダー × 〇〇さん コラボ配信」
- ゲストの写真をサムネに使ってよいか、本人に確認するようユーザーにひとこと伝える
- コラボ中の OBS の画面（2026年12月16日にユーザーが変更）: 読書ライダーの Osmo の映像は**切り取らずに画面いっぱい**（1920×1080、X=0 / Y=0、境界「内側に合わせる」）。その上に相手の映像（ブラウザ「コラボ相手」）を右半分に重ねる（960×1080、X=960 / Y=0、境界「外側に合わせる」・境界にクロップ）。ソースの順は上から「コメント」→「コラボ相手」→ 映像キャプチャ。読書ライダーは Osmo の画面の左半分に座る。以前の「左右とも 960×1080 に切り取る形」は、ライダー側が細長く見えるといやがった

## ライブ配信で視聴者の質問を画面に出すカード
- `thumbnail/<フォルダ名>/questions.json` に `label`（赤い札の文字。例「読書お悩み相談」）と `questions`（`name` と `text` の一覧）を書く
- 実行: `python3 thumbnail/question_cards.py thumbnail/<フォルダ名>` → `q01.png`〜（1920×1080・背景透明。画面下に白いカード＋赤いふち、上に「読書お悩み相談 1/10」の赤い札、右下に名前。ポップ体で最大 3 行、長いと自動で小さく）
- OBS では「画像スライドショー」に全部入れて手動で切り替える（見本: `thumbnail/question-cards/`）
