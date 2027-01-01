"""Mizan's icon, a white banknote on green (the phone app's own), drawn anew at every size a computer asks for.

    python tools/make_icons.py     ->  app/assets/app.ico, app/assets/app.png, mac/icon.png, docs/icon.png
"""
import io
import struct
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
GREEN, WHITE = (31, 93, 72, 255), (255, 255, 255, 255)
SIZES = (16, 20, 24, 32, 40, 48, 64, 72, 96, 128, 144, 256)


def draw(size: int, margin: float = 0.0) -> Image.Image:
    """The tile with round corners; at 24 pixels and below the note is larger and its two dots are left out."""
    over = 8 if size < 300 else 4
    s = size * over
    image = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    edge = s * margin
    tile = s - 2 * edge
    d.rounded_rectangle((edge, edge, s - edge - 1, s - edge - 1), tile * .225, GREEN)
    small = size <= 24

    def snap(value: float) -> float:          # the note's edges fall on whole pixels, so small sizes stay sharp
        return round(value / over) * over if size <= 64 else value
    half_w, half_h, line = (tile * .37, tile * .27, tile * .085) if small else (tile * .335, tile * .225, tile * .052)
    cx = cy = s / 2
    line = max(over, snap(line))
    box = [snap(cx - half_w), snap(cy - half_h), snap(cx + half_w) - 1, snap(cy + half_h) - 1]
    d.rounded_rectangle(box, tile * .11, WHITE)
    d.rounded_rectangle([box[0] + line, box[1] + line, box[2] - line, box[3] - line], max(tile * .11 - line, 1), GREEN)
    mid_x, mid_y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    r, ring = (tile * .1, 0) if small else (tile * .108, tile * .044)
    d.ellipse((mid_x - r, mid_y - r, mid_x + r, mid_y + r), WHITE)
    if ring:
        d.ellipse((mid_x - r + ring, mid_y - r + ring, mid_x + r - ring, mid_y + r - ring), GREEN)
        for side in (-1, 1):
            x, dot = mid_x + side * tile * .2, tile * .026
            d.ellipse((x - dot, mid_y - dot, x + dot, mid_y + dot), WHITE)
    return image.resize((size, size), Image.LANCZOS)


def frame(image: Image.Image) -> bytes:
    if image.width == 256:
        out = io.BytesIO()
        image.save(out, "PNG")
        return out.getvalue()
    w = image.width
    pixels = image.transpose(Image.FLIP_TOP_BOTTOM).tobytes("raw", "BGRA")
    mask = bytes(((w + 31) // 32) * 4 * w)
    return struct.pack("<IiiHHIIiiII", 40, w, w * 2, 1, 32, 0, len(pixels) + len(mask), 0, 0, 0, 0) + pixels + mask


def ico(path: Path) -> None:
    frames = [(size, frame(draw(size))) for size in SIZES]
    at, head, body = 6 + 16 * len(frames), struct.pack("<HHH", 0, 1, len(frames)), b""
    for size, data in frames:
        head += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), at + len(body))
        body += data
    path.write_bytes(head + body)


if __name__ == "__main__":
    for folder in ("app/assets", "mac", "docs"):
        (ROOT / folder).mkdir(parents=True, exist_ok=True)
    ico(ROOT / "app/assets/app.ico")
    draw(512).save(ROOT / "app/assets/app.png")
    draw(512).save(ROOT / "docs/icon.png")
    draw(1024, 100 / 1024).save(ROOT / "mac/icon.png")          # Apple's own grid: an 824 tile in 1024
