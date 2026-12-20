import hashlib
import os
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import details, lists, weapons
from .db import parse_id
from .search import MAX_QUERY, search
from .categories import CATEGORIES, by_slug
from .i18n import LANGS, pick_lang, t
from .images import IMAGES_DIR

APP_DIR = Path(__file__).resolve().parent

# No /docs or /redoc: FastAPI loads them from a CDN, and the site makes no third-party requests
app = FastAPI(title="Elden Ring Wiki", docs_url=None, redoc_url=None)

SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self'; style-src 'self'; script-src 'self'; "
                               "frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
    "Permissions-Policy": "interest-cohort=()",
}


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.update(SECURITY_HEADERS)
    return response
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
app.mount("/img", StaticFiles(directory=IMAGES_DIR, check_dir=False), name="img")
templates = Jinja2Templates(directory=APP_DIR / "templates")
# Changes whenever site.css changes, so browsers and SWAG's 30-day cache fetch the new one
CSS_VERSION = hashlib.sha256((APP_DIR / "static" / "site.css").read_bytes()).hexdigest()[:8]


def render(request: Request, name: str, status_code: int = 200, **context):
    lang = pick_lang(request)
    return templates.TemplateResponse(
        request, name, {"lang": lang, "t": lambda key: t(key, lang), "categories": CATEGORIES, "css_version": CSS_VERSION,
                   **context},
        status_code=status_code)


@app.exception_handler(StarletteHTTPException)
def not_found(request: Request, exc: StarletteHTTPException):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": "not found" if exc.status_code == 404 else exc.detail},
                            status_code=exc.status_code)
    return render(request, "404.html", status_code=exc.status_code)


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.get("/lang/{code}")
def set_lang(code: str, request: Request):
    if code not in LANGS:
        raise HTTPException(404)
    # Back to the page the visitor came from, but only on this site (no open redirect)
    ref = urlsplit(request.headers.get("referer", ""))
    target = "/"
    if ref.netloc == request.url.netloc and ref.path.startswith("/") and not ref.path.startswith("//"):
        target = ref.path + (f"?{ref.query}" if ref.query else "")
    response = RedirectResponse(target, status_code=303)
    response.set_cookie("lang", code, max_age=365 * 24 * 3600, samesite="lax", httponly=True)
    return response


# ---------- API ----------

def _category(slug: str):
    c = by_slug(slug)
    if c is None:
        raise HTTPException(404)
    return c


def _list(slug: str, kind: str | None, lang: str):
    c = _category(slug)
    if kind is None:
        return c, lists.kinds_of(c, lang), None
    items = lists.items_of(c, kind)
    if items is None:
        raise HTTPException(404)
    return c, None, items


@app.get("/api/search")
def api_search(q: str = ""):
    return search(q)


@app.get("/api/categories")
def api_categories():
    return lists.home_counts()


@app.get("/api/{slug}")
def api_list(slug: str, request: Request, kind: str | None = None):
    _, kinds, items = _list(slug, kind, pick_lang(request))
    return kinds if items is None else items


def _detail(slug: str, item_id: str, lang: str, affinity: str | None = None, level: str | None = None):
    c = _category(slug)
    number = parse_id(item_id)
    if number is None:
        item = None
    elif slug == "weapons":
        item = weapons.weapon_detail(number, affinity, level, lang)
    else:
        item = details.detail(slug, number, lang)
    if item is None:
        raise HTTPException(404)
    return c, item


@app.get("/api/{slug}/{item_id}")
def api_detail(slug: str, item_id: str, request: Request, affinity: str | None = None, level: str | None = None):
    return _detail(slug, item_id, pick_lang(request), affinity, level)[1]


# ---------- Pages ----------

@app.get("/")
def home(request: Request):
    return render(request, "home.html", counts=lists.home_counts())


@app.get("/robots.txt")
def robots():
    return FileResponse(APP_DIR / "static" / "robots.txt", media_type="text/plain")


@app.get("/about")
def about(request: Request):
    return render(request, "about.html", contact=os.environ.get("ERW_CONTACT_EMAIL", ""))


@app.get("/privacy")
def privacy(request: Request):
    return render(request, "privacy.html", contact=os.environ.get("ERW_CONTACT_EMAIL", ""),
                  retention=os.environ.get("ERW_LOG_RETENTION", ""))


@app.get("/search")
def search_page(request: Request, q: str = ""):
    q = q.strip()[:MAX_QUERY]
    return render(request, "search.html", q=q, groups=search(q))


@app.get("/{slug}")
def category_page(slug: str, request: Request, kind: str | None = None):
    lang = pick_lang(request)
    if kind is None and slug == "talismans":
        kind = "all"
    c, kinds, items = _list(slug, kind, lang)
    if items is None:
        return render(request, "kinds.html", category=c, kinds=kinds)
    heading = next((k["label"] for k in lists.kinds_of(c, lang) if k["key"] == kind), None)
    return render(request, "items.html", category=c, heading=heading, items=items)


@app.get("/{slug}/{item_id}")
def detail_page(slug: str, item_id: str, request: Request, affinity: str | None = None, level: str | None = None):
    c, item = _detail(slug, item_id, pick_lang(request), affinity, level)
    return render(request, "weapon.html" if slug == "weapons" else "detail.html", category=c, item=item)
