"""ライブ配信で視聴者の質問を画面に出すカード（1920x1080・背景透明の PNG）を作る

使い方:
    python3 thumbnail/question_cards.py thumbnail/<フォルダ名>

フォルダに questions.json を置く:
    {"label": "読書お悩み相談",
     "questions": [{"name": "〇〇さん", "text": "質問の文"}, ...]}
出力: q01.png, q02.png, ...（画面の下に白いカード。上に赤い札「読書お悩み相談 1/10」、右下に名前）
OBS では「画像スライドショー」にまとめるか、1 枚ずつ「画像」で入れてカメラの上に重ねる
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
HERE = Path(__file__).resolve().parent
POP = HERE / "fonts" / "MochiyPopOne-Regular.ttf"
RED = (228, 52, 39)
INK = (40, 30, 25)
SS = 2


def wrap(draw, text, font, max_w):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        trial = cur + ch
        if draw.textlength(trial, font=font) > max_w and cur:
            # 句読点や閉じかっこを行頭に置かない
            if ch in "、。，．）」』！？…ー":
                lines.append(trial)
                cur = ""
                continue
            lines.append(cur)
            cur = ch
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def card(label, idx, total, q):
    k = SS
    img = Image.new("RGBA", (W * k, H * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, x1 = 70 * k, (W - 70) * k
    pad = 44 * k
    max_w = x1 - x0 - pad * 2
    # 文字の大きさ: 3 行に収まるまで小さくする
    for size in range(60, 34, -2):
        font = ImageFont.truetype(str(POP), size * k)
        lines = wrap(d, q["text"], font, max_w)
        if len(lines) <= 3:
            break
    lh = round(size * 1.45) * k
    name_font = ImageFont.truetype(str(POP), 34 * k)
    body_h = lh * len(lines) + (56 * k if q.get("name") else 0)
    y1 = (H - 50) * k
    y0 = y1 - body_h - pad * 2
    # 影 → 白いカード（赤いふち）
    d.rounded_rectangle((x0 + 8 * k, y0 + 10 * k, x1 + 8 * k, y1 + 10 * k), radius=28 * k, fill=(0, 0, 0, 80))
    d.rounded_rectangle((x0, y0, x1, y1), radius=28 * k, fill=(255, 255, 255, 240), outline=RED, width=6 * k)
    # 上の赤い札
    tag = f"{label}  {idx}/{total}"
    tf = ImageFont.truetype(str(POP), 38 * k)
    l, t, r, b = d.textbbox((0, 0), tag, font=tf)
    tw, th = r - l, b - t
    tx0, ty1 = x0 + 36 * k, y0 + 22 * k
    ty0 = ty1 - th - 30 * k
    d.rounded_rectangle((tx0, ty0, tx0 + tw + 48 * k, ty1), radius=16 * k, fill=RED, outline="white", width=5 * k)
    d.text((tx0 + 24 * k - l, ty0 + 15 * k - t), tag, font=tf, fill="white")
    # 本文
    y = y0 + pad + 10 * k
    for line in lines:
        d.text((x0 + pad, y), line, font=font, fill=INK)
        y += lh
    if q.get("name"):
        name = q["name"]
        nw = d.textlength(name, font=name_font)
        d.text((x1 - pad - nw, y1 - pad - 40 * k), name, font=name_font, fill=(120, 110, 105))
    return img.resize((W, H), Image.LANCZOS)


def build(folder: Path):
    data = json.loads((folder / "questions.json").read_text(encoding="utf-8"))
    qs = data["questions"]
    for old in folder.glob("q[0-9][0-9].png"):
        old.unlink()
    outs = []
    for i, q in enumerate(qs, 1):
        out = folder / f"q{i:02d}.png"
        card(data.get("label", "質問"), i, len(qs), q).save(out)
        outs.append(out)
    return outs


if __name__ == "__main__":
    for p in build(Path(sys.argv[1])):
        print(p)
