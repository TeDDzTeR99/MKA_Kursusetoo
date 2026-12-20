from starlette.requests import Request

from app.i18n import pick_lang, t


def _request(headers: dict) -> Request:
    return Request({"type": "http", "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()]})


def test_label_en():
    assert t("CategoryWeapons", "en") == "Weapons"


def test_label_et():
    et = t("CategoryWeapons", "et")
    assert et and et != "Weapons"


def test_missing_key_falls_back():
    assert t("NoSuchKey", "et") == "NoSuchKey"


def test_pick_lang_cookie_wins():
    assert pick_lang(_request({"cookie": "lang=et", "accept-language": "en"})) == "et"


def test_pick_lang_accept_language():
    assert pick_lang(_request({"accept-language": "et-EE,et;q=0.9,en;q=0.8"})) == "et"


def test_pick_lang_garbage():
    assert pick_lang(_request({"cookie": "lang=xx<script>", "accept-language": ";;;"})) == "en"


def test_lang_route_sets_only_lang_cookie(client):
    r = client.get("/lang/et", follow_redirects=False)
    assert r.status_code == 303
    cookies = r.headers.get_list("set-cookie")
    assert len(cookies) == 1 and cookies[0].startswith("lang=et")


def test_lang_route_rejects_unknown(client):
    assert client.get("/lang/fr", follow_redirects=False).status_code == 404


def test_lang_redirect_not_open(client):
    r = client.get("/lang/et", headers={"referer": "https://evil.example/x"}, follow_redirects=False)
    assert r.headers["location"] == "/"


def test_lang_redirect_back_same_host(client):
    r = client.get("/lang/et", headers={"referer": "http://testserver/weapons?kind=1"}, follow_redirects=False)
    assert r.headers["location"] == "/weapons?kind=1"


def test_lang_redirect_not_protocol_relative(client):
    r = client.get("/lang/et", headers={"referer": "http://testserver//evil.example/x"}, follow_redirects=False)
    assert r.headers["location"] == "/"
