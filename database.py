"""SQLite: trạng thái của người dùng và bộ nhớ đệm thông tin TMDB."""
import sqlite3
from contextlib import contextmanager

import pandas as pd

from config import DB_FILE

TMDB_COLUMNS = ["tmdb_id", "title_vi", "overview_vi", "overview_en", "poster_path",
                "release_year", "runtime", "vote_average", "vote_count", "fetched_at"]


@contextmanager
def connect(path=None):
    path = path or DB_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=30)
    try:
        with con:  # tự commit hoặc rollback
            con.execute("""CREATE TABLE IF NOT EXISTS user_state (
                movie_id INTEGER PRIMARY KEY,
                favorite INTEGER NOT NULL DEFAULT 0,
                watched INTEGER NOT NULL DEFAULT 0,
                stars INTEGER CHECK (stars BETWEEN 1 AND 5),
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
            con.execute("""CREATE TABLE IF NOT EXISTS tmdb (
                tmdb_id INTEGER PRIMARY KEY, title_vi TEXT, overview_vi TEXT, overview_en TEXT,
                poster_path TEXT, release_year INTEGER, runtime INTEGER, vote_average REAL,
                vote_count INTEGER, fetched_at TEXT)""")
            yield con
    finally:
        con.close()


def get_states():
    """{movie_id: {"favorite": bool, "watched": bool, "stars": int hoặc None}}"""
    with connect() as con:
        rows = con.execute("SELECT movie_id, favorite, watched, stars FROM user_state").fetchall()
    return {m: {"favorite": bool(f), "watched": bool(w), "stars": s} for m, f, w, s in rows}


def set_state(movie_id, field, value):
    if field not in ("favorite", "watched", "stars"):
        raise ValueError(field)
    with connect() as con:
        con.execute("INSERT OR IGNORE INTO user_state (movie_id) VALUES (?)", (movie_id,))
        con.execute(f"UPDATE user_state SET {field} = ?, updated_at = CURRENT_TIMESTAMP "
                    "WHERE movie_id = ?", (value, movie_id))
        if field == "stars" and value:  # đã chấm sao thì đã xem
            con.execute("UPDATE user_state SET watched = 1 WHERE movie_id = ?", (movie_id,))


def save_tmdb(record):
    with connect() as con:
        con.execute(f"INSERT OR REPLACE INTO tmdb ({', '.join(TMDB_COLUMNS)}) "
                    f"VALUES ({', '.join('?' * len(TMDB_COLUMNS))})",
                    [record.get(c) for c in TMDB_COLUMNS])


def load_tmdb():
    with connect() as con:
        return pd.read_sql_query("SELECT * FROM tmdb", con)
