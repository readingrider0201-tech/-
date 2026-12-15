"""OBS 用のライブ配信「開始前」「終了後」画面（1920x1080）を作る

使い方:
    python3 thumbnail/obs_screens.py thumbnail/obs-screens

フォルダに背景写真と config.json を置く。
    {"background": "background.jpg",
     "screens": {"start": {"title": "まもなく配信開始", "sub": "読書ライダー ライブ配信"},
                 "end":   {"title": "ご視聴ありがとうございました", "sub": "..."}}}
追加の設定（省略可）:
    "style": "pop"  → ポップな書体（Mochiy Pop One）。タイトルは白、サブは黄色、どちらも黒っぽいふち
    "guest": {"image": "guest.jpg", "circle": [中心x, 中心y, 半径], "label": "ゲスト 三本川さん"}
             → コラボ相手の丸い写真（白いふち）を帯の左に入れ、文字はその右側の真ん中にそろえる
出力: screens のキーごとに <キー>.png（例: start.png, end.png）。作り直すたびに上書きする
デザイン: 背景写真をぼかして暗くし、真ん中に半透明の黒い帯＋白い明朝体（サムネと同じ雰囲気）
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

W, H = 1920, 1080
HERE = Path(__file__).resolve().parent
FONT = HERE / "fonts" / "NotoSerifJP-Black.ttf"
POP_FONT = HERE / "fonts" / "MochiyPopOne-Regular.ttf"
YELLOW = (255, 226, 40)
STROKE = (60, 20, 10)


def cover(img, w, h):
    s = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    l, t = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((l, t, l + w, t + h))


def fit_font(draw, text, max_size, max_w, font_path=FONT, stroke_ratio=0.0):
    size = max_size
    while size > 20:
        font = ImageFont.truetype(str(font_path), size)
        l, _, r, _ = draw.textbbox((0, 0), text, font=font, stroke_width=round(size * stroke_ratio))
        if r - l <= max_w:
            return font
        size -= 2
    return ImageFont.truetype(str(font_path), size)


def centered_text(canvas, text, font, cy, cx=W // 2, fill="white", stroke=0):
    draw = ImageDraw.Draw(canvas)
    l, t, r, b = draw.textbbox((0, 0), text, font=font, stroke_width=stroke)
    x, y = cx - (r - l) // 2 - l, cy - (b - t) // 2 - t
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((x + 4, y + 5), text, font=font, fill=(0, 0, 0, 200), stroke_width=stroke, stroke_fill=(0, 0, 0, 200))
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(canvas).text((x, y), text, font=font, fill=fill, stroke_width=stroke, stroke_fill=STROKE)


def guest_disc(folder: Path, g: dict, d_px: int, ring: int) -> Image.Image:
    """丸く切り抜いた写真に白いふちをつける"""
    ss = 4
    cx, cy, r = g["circle"]
    src = Image.open(folder / g["image"]).convert("RGB").crop((cx - r, cy - r, cx + r, cy + r))
    face = src.resize((d_px * ss, d_px * ss), Image.LANCZOS)
    mask = Image.new("L", face.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, face.width - 1, face.height - 1), fill=255)
    full = d_px + ring * 2
    disc = Image.new("RGBA", (full * ss, full * ss), (0, 0, 0, 0))
    ImageDraw.Draw(disc).ellipse((0, 0, full * ss - 1, full * ss - 1), fill="white")
    disc.paste(face, (ring * ss, ring * ss), mask)
    return disc.resize((full, full), Image.LANCZOS)


def build(folder: Path):
    config = json.loads((folder / "config.json").read_text(encoding="utf-8"))
    bg = Image.open(folder / config["background"]).convert("RGB")
    bg = cover(bg, W, H).filter(ImageFilter.GaussianBlur(22))
    bg = ImageEnhance.Brightness(bg).enhance(0.8).convert("RGBA")

    outs = []
    for key, s in config["screens"].items():
        canvas = bg.copy()
        band_h = 360
        top = (H - band_h) // 2
        band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(band).rectangle((0, top, W, top + band_h), fill=(0, 0, 0, 150))
        canvas.alpha_composite(band)
        draw = ImageDraw.Draw(canvas)
        pop = config.get("style") == "pop"
        font_path = POP_FONT if pop else FONT
        ratio = 0.08 if pop else 0.0
        cx, max_w = W // 2, 1720
        g = config.get("guest")
        if g:
            disc = guest_disc(folder, g, 330, 12)
            dx, dy = 110, (H - disc.height) // 2 - (30 if g.get("label") else 0)
            canvas.alpha_composite(disc, (dx, dy))
            if g.get("label"):
                lf = fit_font(draw, g["label"], 46, disc.width + 80, font_path, ratio)
                centered_text(canvas, g["label"], lf, dy + disc.height + 40, cx=dx + disc.width // 2,
                              stroke=round(lf.size * ratio))
            left = dx + disc.width + 60
            cx, max_w = (left + W - 60) // 2, W - 60 - left - 40
        tf = fit_font(draw, s["title"], 150, max_w, font_path, ratio)
        centered_text(canvas, s["title"], tf, top + 145, cx=cx, stroke=round(tf.size * ratio))
        if s.get("sub"):
            sf = fit_font(draw, s["sub"], 60, max_w - 220, font_path, ratio)
            centered_text(canvas, s["sub"], sf, top + 280, cx=cx, fill=YELLOW if pop else "white",
                          stroke=round(sf.size * ratio))
        out = folder / f"{key}.png"
        canvas.convert("RGB").save(out)
        outs.append(out)
    return outs


if __name__ == "__main__":
    for p in build(Path(sys.argv[1])):
        print(p)
