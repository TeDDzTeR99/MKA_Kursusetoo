import html

from app.search import search


def groups(q):
    return {g["category"]: [i["name"] for i in g["items"]] for g in search(q)}


def test_finds_moonveil():
    assert "Moonveil" in groups("moonv")["weapons"]


def test_across_categories():
    assert len(groups("glintstone")) >= 2


def test_wildcards_literal():
    assert search("%") == []
    assert search("_") == []


def test_quotes_and_unicode(client):
    for q in ("'\"", "ä", "\\"):
        r = client.get("/api/search", params={"q": q})
        assert r.status_code == 200 and isinstance(r.json(), list)


def test_empty():
    assert search("") == [] and search("   ") == []


def test_long_query(client):
    assert client.get("/api/search", params={"q": "a" * 5000}).status_code == 200
    assert client.get("/search", params={"q": "a" * 5000}).status_code == 200


def test_capped_per_category():
    assert all(len(g["items"]) <= 50 for g in search("a"))


def test_search_page_form(client):
    r = client.get("/search", params={"q": "moonveil"})
    assert r.status_code == 200
    assert 'value="moonveil"' in r.text
    assert "/weapons/9060000" in r.text


def test_search_page_escapes(client):
    r = client.get("/search", params={"q": '"><script>x</script>'})
    assert "<script>x</script>" not in r.text
    assert html.escape('"><script>', quote=True) in r.text or "&#34;&gt;&lt;script&gt;" in r.text
