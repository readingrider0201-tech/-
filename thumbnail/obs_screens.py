"""OBS 用のライブ配信「開始前」「終了後」画面（1920x1080）を作る

使い方:
    python3 thumbnail/obs_screens.py thumbnail/obs-screens

フォルダに背景写真と config.json を置く。
    {"background": "background.jpg",
     "screens": {"start": {"title": "まもなく配信開始", "sub": "読書ライダー ライブ配信"},
                 "end":   {"title": "ご視聴ありがとうございました", "sub": "..."}}}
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


def cover(img, w, h):
    s = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    l, t = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((l, t, l + w, t + h))


def fit_font(draw, text, max_size, max_w):
    size = max_size
    while size > 20:
        font = ImageFont.truetype(str(FONT), size)
        l, _, r, _ = draw.textbbox((0, 0), text, font=font)
        if r - l <= max_w:
            return font
        size -= 2
    return ImageFont.truetype(str(FONT), size)


def centered_text(canvas, text, font, cy):
    draw = ImageDraw.Draw(canvas)
    l, t, r, b = draw.textbbox((0, 0), text, font=font)
    x, y = (W - (r - l)) // 2 - l, cy - (b - t) // 2 - t
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((x + 4, y + 5), text, font=font, fill=(0, 0, 0, 200))
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(canvas).text((x, y), text, font=font, fill="white")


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
        centered_text(canvas, s["title"], fit_font(draw, s["title"], 150, 1720), top + 145)
        if s.get("sub"):
            centered_text(canvas, s["sub"], fit_font(draw, s["sub"], 60, 1500), top + 280)
        out = folder / f"{key}.png"
        canvas.convert("RGB").save(out)
        outs.append(out)
    return outs


if __name__ == "__main__":
    for p in build(Path(sys.argv[1])):
        print(p)
