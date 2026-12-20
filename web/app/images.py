import os
from pathlib import Path

from .db import WEB_DIR

IMAGES_DIR = Path(os.environ.get("ERW_IMAGES", WEB_DIR / "app" / "static" / "img"))


def image_url(image_kind: str, item_id: int) -> str | None:
    # None when the picture is missing, so pages leave the <img> out instead of showing a broken one
    if (IMAGES_DIR / image_kind / f"{item_id}.webp").is_file():
        return f"/img/{image_kind}/{item_id}.webp"
    return None
