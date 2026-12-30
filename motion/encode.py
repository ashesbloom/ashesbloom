"""Frames to a looping WebP and a still. Flat dots compress best with one small palette and no loss."""
import sys
from pathlib import Path
from PIL import Image

frames, name, fps = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3])
assets = Path(__file__).resolve().parent.parent / "assets"
shots = [Image.open(f).convert("RGBA") for f in sorted(frames.glob("*.png"))]
w, h = shots[0].size
sheet = Image.new("RGB", (w, h * 8))
for k in range(8):
    sheet.paste(shots[len(shots) * k // 8].convert("RGB"), (0, h * k))
palette = sheet.quantize(48)
flat = []
for shot in shots:
    im = shot.convert("RGB").quantize(palette=palette, dither=0).convert("RGBA")
    im.putalpha(shot.getchannel("A"))
    flat.append(im)
flat[fps].save(assets / f"{name}.png", optimize=True)
flat[0].save(assets / f"{name}.webp", save_all=True, append_images=flat[1:], duration=round(1000 / fps), loop=0,
             lossless=True, quality=60, method=4, minimize_size=True)
print(name, len(flat), "frames", round((assets / f"{name}.webp").stat().st_size / 1e6, 2), "MB")
