import re

import pytest

from app import images, lists
from app.categories import CATEGORIES, by_slug

EN = {"accept-language": "en"}


def rows(client, url):
    return dict(map(tuple, client.get(url, headers=EN).json()["rows"]))


def test_arrow(client):
    r = rows(client, "/api/arrows-and-bolts/50000000")
    assert r["Max carried"] == "99"
    assert r["Physical Damage"] == "45"


def test_glintstone_scrap_fp(client):
    assert rows(client, "/api/consumables/3050")["FP"] == "4"


def test_erdleaf_used_to_craft(client):
    uses = rows(client, "/api/crafting-materials/20680")["Used to craft"].split(", ")
    assert len(uses) == 3
    assert all(re.fullmatch(r".+ \(×\d+\)", u) for u in uses)


def test_talisman_stat_and_weight(client):
    data = client.get("/api/talismans?kind=all").json()
    r = rows(client, data[0]["url"].replace("/talismans", "/api/talismans"))
    assert re.fullmatch(r"\d+\.\d", r["Weight"])


def test_estonian_decimal_comma(client):
    item = client.get("/api/talismans?kind=all").json()[0]
    labels = client.get(item["url"].replace("/talismans", "/api/talismans"), headers={"cookie": "lang=et"}).json()["rows"]
    assert any(re.fullmatch(r"\d+,\d", value) for _, value in labels)


@pytest.mark.parametrize("c", [c for c in CATEGORIES if c.slug != "weapons"], ids=lambda c: c.slug)
def test_every_category_details_open(client, c):
    first = lists.items_of(c, None)[0]
    r = client.get(f"/{c.slug}/{first['id']}")
    assert r.status_code == 200
    assert '<th scope="row">' in r.text


def test_unknown_id_404(client):
    assert client.get("/consumables/1").status_code == 404
    assert client.get("/consumables/abc").status_code == 404
    assert client.get("/api/consumables/1").json() == {"detail": "not found"}


def test_item_of_other_category_404(client):
    # a consumable's id under shields must not open
    assert client.get("/shields/3050").status_code == 404


def test_missing_picture_no_img(client, monkeypatch, tmp_path):
    monkeypatch.setattr(images, "IMAGES_DIR", tmp_path)
    r = client.get("/consumables/3050")
    assert r.status_code == 200 and "<img" not in r.text


def test_img_has_alt(client):
    if images.image_url("consumable", 3050) is None:
        pytest.skip("static/img not generated")
    assert 'alt="Glintstone Scrap"' in client.get("/consumables/3050").text


@pytest.mark.parametrize("url", ["/weapons/²", "/api/weapons/²", "/shields/99999999999999999999", "/weapons/" + "1" * 41])
def test_odd_numeric_ids_404(client, url):
    assert client.get(url).status_code == 404
