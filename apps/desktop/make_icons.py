"""Draw the QuantEvo mark: a Q ring whose tail is a rising line. Run with Pillow installed."""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).parent
INK, WHITE, TEAL = (24, 24, 27, 255), (250, 250, 250, 255), (45, 212, 191, 255)


def mark(size: int) -> Image.Image:
    s = 1024
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((32, 32, s - 32, s - 32), radius=230, fill=INK)
    d.ellipse((214, 214, 790, 790), outline=WHITE, width=76)
    points = [(372, 612), (492, 492), (572, 560), (826, 300)]
    d.line(points, fill=INK, width=150, joint="curve")
    d.line(points, fill=TEAL, width=76, joint="curve")
    for x, y in (points[0], points[-1]):
        d.ellipse((x - 38, y - 38, x + 38, y + 38), fill=TEAL)
    return img.resize((size, size), Image.LANCZOS)


icons = ROOT / "web" / "public" / "icons"
for name, size in (("icon-192.png", 192), ("icon-512.png", 512), ("apple-touch-icon.png", 180)):
    mark(size).save(icons / name)
mark(256).save(ROOT / "launcher" / "quantevo.ico", sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
mark(256).save(ROOT / "web" / "app" / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
print("icons written")
