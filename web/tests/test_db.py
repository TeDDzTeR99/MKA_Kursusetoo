import sqlite3

import pytest

from app import db
from app.categories import CATEGORIES


def test_db_is_read_only():
    with pytest.raises(sqlite3.OperationalError):
        db.query("DELETE FROM weapons")


def test_every_category_table_has_rows():
    assert len(CATEGORIES) == 13
    for c in CATEGORIES:
        assert db.query(f"SELECT COUNT(*) AS n FROM {c.table}")[0]["n"] > 0, c.table


def test_known_row():
    assert db.query("SELECT physical_damage, max_quantity FROM ammunition WHERE id = ?", (50000000,)) == [
        {"physical_damage": 45, "max_quantity": 99}
    ]


def test_healthz(client):
    assert client.get("/healthz").status_code == 200
