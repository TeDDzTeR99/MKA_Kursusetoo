"""Converts the item pictures (<src>/<kind>/<id>.png) to WebP (<dst>/<kind>/<id>.webp) for the web site.

Usage: python make_webp.py <src dir> <dst dir>. Pictures that are already up to date are skipped.
"""
import sys
from pathlib import Path

from PIL import Image


def main(src: Path, dst: Path) -> None:
    converted = skipped = before = after = 0
    for png in sorted(src.glob("*/*.png")):
        out = dst / png.parent.name / (png.stem + ".webp")
        if out.exists() and out.stat().st_mtime >= png.stat().st_mtime:
            skipped += 1
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(png) as img:
            img.save(out, "WEBP", quality=85, method=4)   # keeps the alpha channel; method 6 is several times slower
        converted += 1
        before += png.stat().st_size
        after += out.stat().st_size
    print(f"converted {converted}, skipped {skipped}, {before / 1e6:.1f} MB -> {after / 1e6:.1f} MB")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
