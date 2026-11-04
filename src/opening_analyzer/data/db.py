from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS openings (
    id INTEGER PRIMARY KEY,
    eco TEXT NOT NULL,
    name TEXT NOT NULL,
    pgn TEXT NOT NULL,
    epd TEXT NOT NULL,
    ply INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_openings_epd ON openings(epd);

CREATE TABLE IF NOT EXISTS games (
    id INTEGER PRIMARY KEY,
    white TEXT, black TEXT, result TEXT,
    eco TEXT, opening TEXT,
    plies INTEGER NOT NULL,
    pgn TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS analysis_cache (
    epd TEXT NOT NULL,
    engine TEXT NOT NULL,
    depth INTEGER NOT NULL,
    score_cp INTEGER NOT NULL,
    pv_uci TEXT NOT NULL,
    nodes INTEGER,
    PRIMARY KEY (epd, engine, depth)
);
"""


def connect(path: Path | str = ":memory:") -> sqlite3.Connection:
    if isinstance(path, Path):
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.executescript(SCHEMA)
    return conn