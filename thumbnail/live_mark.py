"""ライブ配信用サムネイル：写真の左上に LIVE マークを入れ、明るさを見本に合わせる

使い方:
    python3 thumbnail/live_mark.py thumbnail/<フォルダ名>

フォルダに次を置く。
    photo.jpg（png/webp も可）: 元の写真
    config.json : {"brightness": 185}   # 仕上がりの平均の明るさ（0〜255）。省略すると明るさはそのまま
                  {"reference": "reference.jpg"}  # 見本写真と同じ明るさ・色味にする（brightness より優先）
                  {"caption": "12日（土）20時から"}  # LIVE マークの右に入れる文字（省略可。"\n" で 2 行）
                  {"caption_style": "pop"}  # 文字をポップに（赤い札＋白と黄色の丸ゴシック）。省略すると黒い帯＋明朝体
                  {"size": [1280, 720]}  # 写真を拡大・切り抜きしてこの大きさにする（省略すると写真の大きさのまま）
                  {"guest": {"image": "guest.jpg", "circle": [157, 512, 104], "label": "三本川さん"}}
                      # コラボ相手の丸い写真を右下に入れる（"position": "bottom-left" で左下）。circle は元画像の中の丸（中心x, 中心y, 半径）
出力: フォルダ内の thumbnail.png（作り直すたびに上書きする）
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RED = (228, 52, 39)
JP_FONT = Path(__file__).resolve().parent / "fonts" / "NotoSerifJP-Black.ttf"
POP_FONT = Path(__file__).resolve().parent / "fonts" / "MochiyPopOne-Regular.ttf"
YELLOW = (255, 226, 40)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SS = 4  # なめらかに描くための拡大倍率


def match_brightness(img: Image.Image, target: float) -> Image.Image:
    """白飛びしにくいガンマ補正で、平均の明るさを target に合わせる"""
    a = np.asarray(img).astype(float) / 255
    lum = lambda x: (x @ [0.299, 0.587, 0.114]).mean() * 255
    lo, hi = 0.2, 1.0
    for _ in range(30):
        g = (lo + hi) / 2
        if lum(a ** g) > target:
            lo = g
        else:
            hi = g
    return Image.fromarray((a ** g * 255).round().astype(np.uint8))


def match_colors(img: Image.Image, ref: Image.Image) -> Image.Image:
    """色ごとの明るさの分布を見本写真に合わせる（明るさと色味を両方そろえる）"""
    a = np.asarray(img)
    r = np.asarray(ref.convert("RGB"))
    out = np.empty_like(a)
    for c in range(3):
        src_cdf = np.cumsum(np.bincount(a[..., c].ravel(), minlength=256)) / a[..., c].size
        ref_cdf = np.cumsum(np.bincount(r[..., c].ravel(), minlength=256)) / r[..., c].size
        lut = np.interp(src_cdf, ref_cdf, np.arange(256))
        out[..., c] = lut[a[..., c]].round().astype(np.uint8)
    return Image.fromarray(out)


def draw_live_mark(img: Image.Image) -> Image.Image:
    """見本サムネ（横幅 1080 px 基準）と同じ位置・大きさで LIVE マークを描く"""
    s = img.width / 1080
    layer = Image.new("RGBA", (img.width * SS, img.height * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    k = s * SS
    cx, cy = 113 * k, 107 * k
    ring_r, ring_w, circle_r = 96 * k, 4 * k, 62 * k
    d.ellipse((cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r), outline=RED, width=round(ring_w))
    d.ellipse((cx - circle_r, cy - circle_r, cx + circle_r, cy + circle_r), fill=RED)
    d.polygon([(95 * k, 80 * k), (95 * k, 134 * k), (141 * k, 107 * k)], fill="white")
    box = (41 * k, 150 * k, 185 * k, 210 * k)
    d.rectangle(box, fill=RED)
    font = ImageFont.truetype(FONT, round(46 * k))
    l, t, r, b = d.textbbox((0, 0), "LIVE", font=font)
    tx = (box[0] + box[2]) / 2 - (l + r) / 2
    ty = (box[1] + box[3]) / 2 - (t + b) / 2
    d.text((tx, ty), "LIVE", font=font, fill="white")
    layer = layer.resize(img.size, Image.LANCZOS)
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def draw_caption(img: Image.Image, text: str) -> Image.Image:
    """LIVE マークの右に、半透明の黒い角丸の帯＋白い明朝体で文字を入れる"""
    s = img.width / 1080
    k = s * SS
    layer = Image.new("RGBA", (img.width * SS, img.height * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    font = ImageFont.truetype(str(JP_FONT), round(40 * k))
    spacing = 10 * k
    l, t, r, b = d.multiline_textbbox((0, 0), text, font=font, spacing=spacing)
    pad_x, pad_y = 18 * k, 13 * k
    x0, cy = 232 * k, 107 * k
    box = (x0, cy - (b - t) / 2 - pad_y, x0 + (r - l) + pad_x * 2, cy + (b - t) / 2 + pad_y)
    d.rounded_rectangle(box, radius=12 * k, fill=(0, 0, 0, 165))
    d.multiline_text((x0 + pad_x - l, cy - (t + b) / 2), text, font=font, fill="white", spacing=spacing)
    layer = layer.resize(img.size, Image.LANCZOS)
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def draw_caption_pop(img: Image.Image, text: str) -> Image.Image:
    """ポップな文字：赤い角丸の札（白いふち）に、1 行目は白、2 行目は大きな黄色（黒いふち）"""
    s = img.width / 1080
    k = s * SS
    lines = text.split("\n")
    layer = Image.new("RGBA", (img.width * SS, img.height * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    styles = [(round(33 * k), "white"), (round(56 * k), YELLOW)]
    items = []
    for i, line in enumerate(lines):
        size, color = styles[min(i, 1)] if len(lines) > 1 else (round(46 * k), "white")
        font = ImageFont.truetype(str(POP_FONT), size)
        stroke = round(size * 0.1)
        l, t, r, b = d.textbbox((0, 0), line, font=font, stroke_width=stroke)
        items.append((line, font, color, stroke, l, t, r - l, b - t))
    gap = 6 * k
    pad_x, pad_y = 22 * k, 16 * k
    w = max(it[6] for it in items) + pad_x * 2
    h = sum(it[7] for it in items) + gap * (len(items) - 1) + pad_y * 2
    x0, cy = 238 * k, 112 * k
    y0 = cy - h / 2
    # 影 → 白いふち → 赤い札
    d.rounded_rectangle((x0 + 6 * k, y0 + 8 * k, x0 + w + 6 * k, y0 + h + 8 * k), radius=20 * k, fill=(0, 0, 0, 90))
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=20 * k, fill=RED, outline="white", width=round(6 * k))
    y = y0 + pad_y
    for line, font, color, stroke, l, t, tw, th in items:
        x = x0 + (w - tw) / 2
        d.text((x - l, y - t), line, font=font, fill=color, stroke_width=stroke, stroke_fill=(60, 20, 10))
        y += th + gap
    layer = layer.resize(img.size, Image.LANCZOS)
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def cover(img: Image.Image, w: int, h: int) -> Image.Image:
    """中央基準で拡大・切り抜きして w x h を埋める"""
    sc = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * sc), round(img.height * sc)), Image.LANCZOS)
    l, t = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((l, t, l + w, t + h))


def draw_guest_label_pop(out: Image.Image, label: str, cx: float, top: float, margin: int) -> Image.Image:
    """ポップな名札：赤い札（白いふち）に「ゲスト」は白・小さめ、名前は白・大きめ（最初の空白で分ける）"""
    s = out.width / 1080
    k = s * SS
    head, _, name = label.partition(" ")
    if not name:
        head, name = "", label
    layer = Image.new("RGBA", (out.width * SS, out.height * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    parts = [(head, round(26 * k), "white"), (name, round(40 * k), "white")] if head else [(name, round(40 * k), "white")]
    boxes = []
    for text, size, color in parts:
        font = ImageFont.truetype(str(POP_FONT), size)
        st = round(size * 0.1)
        l, t, r, b = d.textbbox((0, 0), text, font=font, stroke_width=st)
        boxes.append((text, font, color, st, l, t, r - l, b - t))
    gap = 12 * k
    px, py = 18 * k, 12 * k
    w = sum(bx[6] for bx in boxes) + gap * (len(boxes) - 1) + px * 2
    h = max(bx[7] for bx in boxes) + py * 2
    x0 = min(max(cx * SS - w / 2, margin * SS), out.width * SS - margin * SS - w)
    y0 = top * SS
    d.rounded_rectangle((x0 + 5 * k, y0 + 6 * k, x0 + w + 5 * k, y0 + h + 6 * k), radius=16 * k, fill=(0, 0, 0, 90))
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=16 * k, fill=RED, outline="white", width=round(5 * k))
    xx = x0 + px
    base = y0 + h - py  # 文字の下をそろえる
    for text, font, color, st, l, t, tw, th in boxes:
        d.text((xx - l, base - th - t), text, font=font, fill=color, stroke_width=st, stroke_fill=(60, 20, 10))
        xx += tw + gap
    layer = layer.resize(out.size, Image.LANCZOS)
    return Image.alpha_composite(out, layer)


def draw_guest(img: Image.Image, folder: Path, g: dict, pop: bool = False) -> Image.Image:
    """コラボ相手の丸い写真（白いふち）と名前を右下（または左下）に入れる"""
    s = img.width / 1080
    cx, cy, r = g["circle"]
    src = Image.open(folder / g["image"]).convert("RGB").crop((cx - r, cy - r, cx + r, cy + r))
    d_px = round(185 * s)
    ring = round(7 * s)
    face = src.resize((d_px * SS, d_px * SS), Image.LANCZOS)
    mask = Image.new("L", face.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, face.width - 1, face.height - 1), fill=255)
    full = d_px + ring * 2
    disc = Image.new("RGBA", (full * SS, full * SS), (0, 0, 0, 0))
    ImageDraw.Draw(disc).ellipse((0, 0, full * SS - 1, full * SS - 1), fill="white")
    disc.paste(face, (ring * SS, ring * SS), mask)
    disc = disc.resize((full, full), Image.LANCZOS)
    margin = round(20 * s)
    label_h = round(40 * s) if g.get("label") else 0
    left = g.get("position") == "bottom-left"
    x = margin if left else img.width - full - margin
    y = img.height - full - margin - label_h
    out = img.convert("RGBA")
    out.alpha_composite(disc, (x, y))
    if g.get("label") and pop:
        out = draw_guest_label_pop(out, g["label"], x + full / 2, y + full - round(26 * s), margin)
    elif g.get("label"):
        layer = Image.new("RGBA", out.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        font = ImageFont.truetype(str(JP_FONT), round(36 * s))
        l, t, r_, b = d.textbbox((0, 0), g["label"], font=font)
        tw, th = r_ - l, b - t
        px, py = round(16 * s), round(8 * s)
        bx = x + full / 2 - tw / 2 - px
        bx = min(max(bx, margin), img.width - margin - tw - px * 2)  # 画面の端からはみ出さない
        by = y + full - round(26 * s)
        d.rounded_rectangle((bx, by, bx + tw + px * 2, by + th + py * 2), radius=round(10 * s), fill=(0, 0, 0, 175))
        d.text((bx + px - l, by + py - t), g["label"], font=font, fill="white")
        out.alpha_composite(layer)
    return out.convert("RGB")


def build(folder: Path) -> Path:
    config = json.loads((folder / "config.json").read_text(encoding="utf-8"))
    photo = next(p for p in sorted(folder.glob("photo.*")) if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"})
    img = Image.open(photo).convert("RGB")
    if "reference" in config:
        img = match_colors(img, Image.open(folder / config["reference"]))
    elif "brightness" in config:
        img = match_brightness(img, config["brightness"])
    if config.get("size"):
        img = cover(img, *config["size"])
    out = folder / "thumbnail.png"
    img = draw_live_mark(img)
    if config.get("caption"):
        pop = config.get("caption_style") == "pop"
        img = (draw_caption_pop if pop else draw_caption)(img, config["caption"])
    if config.get("guest"):
        img = draw_guest(img, folder, config["guest"], pop=config.get("caption_style") == "pop")
    img.save(out, optimize=True)
    return out


if __name__ == "__main__":
    print(build(Path(sys.argv[1])))
