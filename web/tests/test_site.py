import re
from pathlib import Path

import pytest

PAGES = ["/", "/weapons", "/weapons?kind=all", "/weapons/9060000", "/consumables/3050", "/search?q=moon",
         "/about", "/privacy", "/nope"]
THIRD_PARTY = re.compile(r'(src|href|action)="(https?:)?//', re.I)


@pytest.mark.parametrize("url", PAGES)
def test_no_third_party(client, url):
    assert not THIRD_PARTY.search(client.get(url).text)


def test_css_has_no_remote_urls():
    css = (Path(__file__).parent.parent / "app" / "static" / "site.css").read_text(encoding="utf-8")
    assert "url(http" not in css and "@import" not in css


def test_api_docs_not_served_from_cdn(client):
    # FastAPI's /docs pulls Swagger UI from a CDN, so it is turned off; the schema stays
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 200


@pytest.mark.parametrize("url", ["/", "/api/categories", "/nope", "/static/site.css"])
def test_security_headers(client, url):
    h = client.get(url).headers
    assert "default-src 'self'" in h["content-security-policy"]
    assert h["x-content-type-options"] == "nosniff"
    assert h["referrer-policy"] == "same-origin"


@pytest.mark.parametrize("url", PAGES + ["/api/categories", "/api/search?q=a"])
def test_only_lang_cookie(client, url):
    assert "set-cookie" not in client.get(url).headers


def test_about_has_notice_and_contact(client, monkeypatch):
    monkeypatch.setenv("ERW_CONTACT_EMAIL", "test@example.com")
    text = client.get("/about").text
    for needle in ("not affiliated", "FromSoftware", "test@example.com"):
        assert needle in text


def test_about_without_contact(client, monkeypatch):
    monkeypatch.delenv("ERW_CONTACT_EMAIL", raising=False)
    assert client.get("/about").status_code == 200


def test_privacy_mentions_cookie_and_logs(client):
    text = client.get("/privacy").text
    assert "lang" in text and "IP" in text


def _luminance(hex_colour):
    channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


@pytest.mark.parametrize("fg,bg", [("#e0dccf", "#121212"), ("#c9a86a", "#121212"), ("#a09a8a", "#1e1e1e"),
                                   ("#c9a86a", "#2a2418"), ("#c9a86a", "#1e1e1e")])
def test_contrast(fg, bg):
    hi, lo = sorted([_luminance(fg), _luminance(bg)], reverse=True)
    assert (hi + 0.05) / (lo + 0.05) >= 4.5


def test_robots(client):
    r = client.get("/robots.txt")
    assert r.status_code == 200 and "Allow: /" in r.text


def test_favicon(client):
    assert client.get("/static/favicon.svg").status_code == 200


@pytest.mark.parametrize("url", PAGES)
def test_every_page_one_h1(client, url):
    assert client.get(url).text.count("<h1") == 1


def test_css_url_is_versioned(client):
    # SWAG caches /static for 30 days, so a changed stylesheet needs a new URL
    assert re.search(r'href="/static/site\.css\?v=[0-9a-f]{8}"', client.get("/").text)
