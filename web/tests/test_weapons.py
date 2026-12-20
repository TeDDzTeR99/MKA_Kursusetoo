import re

from app import db

EN = {"accept-language": "en"}
MOONVEIL = 9060000


def api(client, query=""):
    r = client.get(f"/api/weapons/{MOONVEIL}{query}", headers=EN)
    assert r.status_code == 200
    return r.json()


def phys(data):
    return int(dict(map(tuple, data["rows"]))["Physical Damage"])


def test_moonveil_opens(client):
    data = api(client)
    assert data["name"] == "Moonveil"
    assert data["level"] == 0
    assert "Standard" in data["affinities"]
    assert data["levels"][0] == 0 and data["levels"][-1] == 10   # somber weapon


def test_level_changes_damage(client):
    assert phys(api(client, "?level=10")) > phys(api(client, "?level=0"))


def test_matches_database(client):
    expected = db.query("""SELECT wd.physical_damage FROM weapon_damage wd JOIN affinities a ON a.id = wd.affinity_id
                           WHERE wd.weapon_id = ? AND a.name = 'Standard' AND wd.upgrade_level = 5""", (MOONVEIL,))
    assert phys(api(client, "?affinity=Standard&level=5")) == expected[0]["physical_damage"]


def test_scaling_shows_number_and_grade_with_tooltip(client):
    data = api(client)
    value = dict(map(tuple, data["rows"]))["Intelligence Scaling"]
    assert re.fullmatch(r"\d+ \([SABCDE]\)", value), value
    assert any(tip.startswith(value[-2]) for tip in data["tips"].values())


def test_bad_params_fall_back(client):
    data = api(client, "?affinity=xyz&level=99")
    assert data["affinity"] == "Standard" and data["level"] == 0
    assert client.get(f"/weapons/{MOONVEIL}?level=abc").status_code == 200


def test_affinity_switch(client):
    weapon = db.query("""SELECT ws.weapon_id AS id FROM weapon_scaling ws JOIN affinities a ON a.id = ws.affinity_id
                         WHERE a.name = 'Heavy' LIMIT 1""")[0]["id"]
    data = client.get(f"/api/weapons/{weapon}?affinity=Heavy&level=3", headers=EN).json()
    assert data["affinity"] == "Heavy" and data["level"] == 3


def test_form_is_accessible(client):
    html = client.get(f"/weapons/{MOONVEIL}").text
    assert '<form method="get"' in html
    for name in ("affinity", "level"):
        assert f'<label for="{name}"' in html and f'id="{name}"' in html


def test_every_weapon_opens(client):
    ids = [r["id"] for r in db.query("SELECT id FROM weapons")]
    assert len(ids) == 234
    for item_id in ids:
        assert client.get(f"/weapons/{item_id}").status_code == 200, item_id


def test_unknown_weapon_404(client):
    assert client.get("/weapons/1").status_code == 404


def test_odd_levels_fall_back(client):
    for level in ("²", "9" * 27):
        data = client.get(f"/api/weapons/{MOONVEIL}?level={level}").json()
        assert data["level"] == 0
