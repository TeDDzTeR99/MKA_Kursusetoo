import json
import os
import xml.etree.ElementTree as ET
from pathlib import Path

from starlette.requests import Request

from .db import WEB_DIR

LANGS = ("en", "et")
RESX_DIR = Path(os.environ.get("ERW_RESX", WEB_DIR.parent / "MKA_KursuseToo" / "Properties"))


def _load(path: Path) -> dict[str, str]:
    root = ET.parse(path).getroot()
    return {d.get("name"): (d.findtext("value") or "") for d in root.iter("data") if d.get("name")}


# The desktop app's own labels, so both stay worded the same
_LABELS = {"en": _load(RESX_DIR / "Resources.resx"), "et": _load(RESX_DIR / "Resources.et.resx")}
# Labels only the web site needs, kept out of the desktop app's .resx files
for _lang, _extra in json.loads((Path(__file__).parent / "labels_extra.json").read_text(encoding="utf-8")).items():
    _LABELS[_lang].update(_extra)


def t(key: str, lang: str) -> str:
    return _LABELS.get(lang, {}).get(key) or _LABELS["en"].get(key) or key


def field(name: str, lang: str) -> str:
    return t("Field_" + name, lang)


def pick_lang(request: Request) -> str:
    cookie = request.cookies.get("lang")
    if cookie in LANGS:
        return cookie
    for part in request.headers.get("accept-language", "").split(","):
        code = part.split(";")[0].strip().lower()[:2]
        if code in LANGS:
            return code
    return "en"
