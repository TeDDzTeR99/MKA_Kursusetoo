from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse

from .i18n import LANGS

app = FastAPI(title="Elden Ring Wiki")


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
