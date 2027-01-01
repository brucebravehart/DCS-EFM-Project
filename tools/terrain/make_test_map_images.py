"""Draw the placeholder pictures of the test map add-on."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2] / "TestMap" / "Su57TestIsland"


def island(w, h, text=None):
    s = 2
    im = Image.new("RGB", (w * s, h * s), (24, 62, 92))
    d = ImageDraw.Draw(im)
    cx, cy, r = w * s / 2, h * s / 2, min(w, h) * s * 0.3
    for k, col in ((1.12, (52, 116, 140)), (1.0, (196, 180, 134)), (0.9, (86, 112, 66))):
        d.ellipse((cx - r * k * 1.3, cy - r * k, cx + r * k * 1.3, cy + r * k), fill=col)
    d.rectangle((cx - r * 0.8, cy - r * 0.05, cx + r * 0.8, cy + r * 0.05), fill=(70, 72, 74))
    if text:
        d.text((w * s * 0.04, h * s * 0.05), text, fill="white", font=ImageFont.load_default(h * s // 18))
    return im.resize((w, h), Image.LANCZOS)


(ROOT / "Theme" / "ME").mkdir(parents=True, exist_ok=True)
island(1024, 728, "Su-57 Test Island (load test)").save(ROOT / "map.png")
for name, n in (("icon", 86), ("icon_active", 86), ("icon_select", 86), ("icon_buy", 86),
                ("icon-38x38", 38), ("icon 76x76", 76)):
    island(n, n).convert("RGBA").save(ROOT / "Theme" / (name + ".png"))
island(256, 128).convert("RGBA").save(ROOT / "Theme" / "ME" / "MainMenulogo.png")
island(1280, 720).save(ROOT / "Theme" / "ME" / "base-menu-window.png")
