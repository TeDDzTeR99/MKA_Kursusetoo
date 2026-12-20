import html


def test_home_lists_13_categories(client):
    cats = client.get("/api/categories").json()
    assert len(cats) == 13
    assert cats[0]["slug"] == "weapons"
    assert all(c["count"] > 0 for c in cats)


def test_weapon_kinds_start_with_all(client):
    kinds = client.get("/api/weapons").json()
    assert kinds[0]["label"] == "All Weapons"
    assert kinds[0]["count"] == 234
    assert len(kinds) > 10


def test_shield_kinds(client):
    kinds = client.get("/api/shields").json()
    assert len(kinds) == 5


def test_kind_items_in_game_order(client):
    items = client.get("/api/upgrade-materials?kind=smithing_stone").json()
    names = [i["name"] for i in items]
    assert names.index("Smithing Stone [1]") < names.index("Smithing Stone [2]")


def test_all_kind_lists_every_item(client):
    assert len(client.get("/api/weapons?kind=all").json()) == 234


def test_weapon_type_kind(client):
    kinds = client.get("/api/weapons").json()
    items = client.get(kinds[1]["url"].replace("/weapons", "/api/weapons")).json()
    assert len(items) == kinds[1]["count"]


def test_talismans_no_groups(client):
    assert client.get("/api/talismans").json() == []
    r = client.get("/talismans")
    assert r.status_code == 200
    assert client.get("/api/talismans?kind=all").json()[0]["name"] in html.unescape(r.text)


def test_unknown_slug_404(client):
    r = client.get("/foo")
    assert r.status_code == 404 and "<html lang" in r.text
    r = client.get("/api/foo")
    assert r.status_code == 404 and r.json() == {"detail": "not found"}


def test_unknown_kind_404(client):
    assert client.get("/api/shields?kind=nope").status_code == 404
    assert client.get("/shields?kind=nope").status_code == 404
    assert client.get("/api/weapons?kind=abc").status_code == 404


def test_layout_landmarks(client):
    html = client.get("/", headers={"accept-language": "en"}).text
    for needle in ('<html lang="en"', 'href="#main"', '<main id="main"', "<label", "FromSoftware"):
        assert needle in html, needle


def test_home_in_estonian(client):
    html = client.get("/", headers={"cookie": "lang=et"}).text
    assert '<html lang="et"' in html
