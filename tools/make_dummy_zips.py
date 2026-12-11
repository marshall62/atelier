"""Generate dummy model zips (placeholder images) into ./zips for development.

usage: python tools/make_dummy_zips.py [outdir]
"""
import io
import random
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

# name -> (poses, photos per pose)
SPECS = {
    "Sara01": (5, 6), "Sara02": (4, 8), "Jane01": (6, 5),
    "Lisa": (3, 10), "Wendy": (7, 4),
}
W, H = 800, 1200  # portrait, stand-in for the real high-res shots


def jpeg(img: Image.Image, q=70) -> bytes:
    b = io.BytesIO()
    img.save(b, "JPEG", quality=q)
    return b.getvalue()


def photo(label: str, hue: int, angle: int) -> Image.Image:
    img = Image.new("RGB", (W, H), (hue % 200 + 30, 60 + hue % 90, 110 + hue % 120))
    d = ImageDraw.Draw(img)
    cx = W // 2 + angle * 6 - 100
    d.ellipse([cx - 60, 200, cx + 60, 320], fill=(235, 205, 180))        # head
    d.rectangle([cx - 70, 330, cx + 70, 700], fill=(235, 205, 180))      # torso
    d.line([cx - 70, 340, cx - 200, 600], fill=(235, 205, 180), width=40)
    d.line([cx + 70, 340, cx + 200, 560], fill=(235, 205, 180), width=40)
    d.line([cx - 30, 700, cx - 60, 1100], fill=(235, 205, 180), width=50)
    d.line([cx + 30, 700, cx + 90, 1100], fill=(235, 205, 180), width=50)
    d.text((30, 30), label, fill="white")
    return img


def build(out: Path, name: str, poses: int, shots: int) -> None:
    rnd = random.Random(name)
    model = name.rstrip("0123456789")
    with zipfile.ZipFile(out / f"{name}.zip", "w", zipfile.ZIP_STORED) as zf:
        firsts = []
        for p in range(1, poses + 1):
            folder = f"{model}{p:03d}"
            hue = rnd.randrange(256)
            for s in range(1, shots + 1):
                im = photo(f"{folder}_{s}", hue, s)
                if s == 1:
                    firsts.append((folder, im))
                zf.writestr(f"{folder}/{folder}_{s}.jpg", jpeg(im))
        per_sheet = 6
        for i in range(0, len(firsts), per_sheet):
            chunk = firsts[i:i + per_sheet]
            sheet = Image.new("RGB", (3 * 200, 2 * 300), "black")
            for j, (folder, im) in enumerate(chunk):
                t = im.resize((200, 300))
                ImageDraw.Draw(t).text((6, 280), folder, fill="white")
                sheet.paste(t, ((j % 3) * 200, (j // 3) * 300))
            zf.writestr(f"contact{i // per_sheet + 1}.jpg", jpeg(sheet, 80))


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "zips")
    out.mkdir(parents=True, exist_ok=True)
    for n, (p, s) in SPECS.items():
        build(out, n, p, s)
        print("wrote", out / f"{n}.zip")
