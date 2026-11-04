from __future__ import annotations

import random
import sqlite3

import chess


def sample_positions(
    conn: sqlite3.Connection, n: int, *, min_ply: int = 4, max_ply: int = 16, seed: int = 42
) -> list[tuple[str, str, chess.Board]]:
    """Zwraca (eco, nazwa, pozycja) dla n losowych otwarć; unikalne pozycje."""
    rows = conn.execute(
        "SELECT eco, name, epd FROM openings WHERE ply BETWEEN ? AND ?", (min_ply, max_ply)
    ).fetchall()
    seen: set[str] = set()
    unique = []
    for eco, name, epd in rows:
        if epd not in seen:
            seen.add(epd)
            unique.append((eco, name, epd))
    random.Random(seed).shuffle(unique)
    out = []
    for eco, name, epd in unique[:n]:
        board = chess.Board()
        board.set_epd(epd)
        out.append((eco, name, board))
    return out