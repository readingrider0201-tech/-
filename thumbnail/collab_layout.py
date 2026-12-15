"""コラボ配信中の OBS 背景（1920x1080）: 2 人の映像（各 960x540、上下中央）を置く場所の上下に文字を入れる

使い方: python3 thumbnail/collab_layout.py thumbnail/obs-screens-collab
config.json の "layout": {"title": "...", "left": "読書ライダー", "right": "三本川さん"} を使う
出力: layout.png（OBS では一番下のソースに置き、映像は 左 X=0 / 右 X=960、Y=270、境界 960x540）
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from obs_screens import W, H, POP_FONT, YELLOW, cover, centered_text, fit_font  # noqa: E402


def build(folder: Path) -> Path:
    config = json.loads((folder / "config.json").read_text(encoding="utf-8"))
    lay = config["layout"]
    bg = Image.open(folder / config["background"]).convert("RGB")
    bg = cover(bg, W, H).filter(ImageFilter.GaussianBlur(22))
    canvas = ImageEnhance.Brightness(bg).enhance(0.55).convert("RGBA")
    draw = ImageDraw.Draw(canvas)
    # 映像が入る場所（目安の枠。OBS の映像で隠れる）
    draw.rectangle((0, 270, W, 810), fill=(0, 0, 0, 255))
    tf = fit_font(draw, lay["title"], 80, 1700, POP_FONT, 0.08)
    centered_text(canvas, lay["title"], tf, 140, fill=YELLOW, stroke=round(tf.size * 0.08))
    for text, cx in ((lay["left"], W // 4), (lay["right"], W * 3 // 4)):
        nf = fit_font(draw, text, 72, 860, POP_FONT, 0.08)
        centered_text(canvas, text, nf, 945, cx=cx, stroke=round(nf.size * 0.08))
    out = folder / "layout.png"
    canvas.convert("RGB").save(out)
    return out


if __name__ == "__main__":
    print(build(Path(sys.argv[1])))
