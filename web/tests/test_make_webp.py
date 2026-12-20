import subprocess
import sys
from pathlib import Path

from PIL import Image

SCRIPT = Path(__file__).parent.parent / "tools" / "make_webp.py"


def run(src, dst):
    return subprocess.run([sys.executable, str(SCRIPT), str(src), str(dst)], capture_output=True, text=True, check=True).stdout


def test_make_webp_converts_and_skips(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    (src / "a").mkdir(parents=True)
    Image.new("RGBA", (4, 4), (200, 100, 50, 128)).save(src / "a" / "1.png")
    assert "converted 1" in run(src, dst)
    with Image.open(dst / "a" / "1.webp") as img:
        assert img.mode == "RGBA"
    assert "converted 0" in run(src, dst)
