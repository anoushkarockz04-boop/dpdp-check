"""SQLite storage. Standard library only, so deployment is a file copy."""

import json
import os
import sqlite3
from contextlib import contextmanager

DB_PATH = os.environ.get(
    "DPDP_DB", os.path.join(os.path.dirname(__file__), "..", "data", "dpdp.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref TEXT UNIQUE NOT NULL,
    org_name TEXT,
    your_name TEXT,
    email TEXT,
    sector TEXT,
    answers TEXT,
    version TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def _connect():
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def cursor():
    conn = _connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init():
    with cursor() as conn:
        conn.executescript(SCHEMA)


def rows(sql, params=()):
    with cursor() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def row(sql, params=()):
    r = rows(sql, params)
    return r[0] if r else None


def run(sql, params=()):
    with cursor() as conn:
        return conn.execute(sql, params).lastrowid


def loads(value, default=None):
    if not value:
        return default if default is not None else {}
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return default if default is not None else {}
