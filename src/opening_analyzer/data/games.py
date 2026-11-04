from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from pathlib import Path
from typing import TextIO

import chess
import chess.pgn

from opening_analyzer.data.openings import identify


def iter_games(handle: TextIO) -> Iterator[chess.pgn.Game]:
    while (game := chess.pgn.read_game(handle)) is not None:
        yield game


def iter_pgn_file(path: Path) -> Iterator[chess.pgn.Game]:
    with path.open(encoding="utf-8", errors="replace") as f:
        yield from iter_games(f)


def parse_fen(fen: str) -> chess.Board:
    """Wczytuje FEN i zgłasza ValueError, gdy pozycja jest niepoprawna."""
    board = chess.Board(fen.strip())  # ValueError przy złym formacie
    status = board.status()
    if status != chess.STATUS_VALID:
        raise ValueError(f"Niepoprawna pozycja: {status!r}")
    return board


def store_game(conn: sqlite3.Connection, game: chess.pgn.Game) -> int:
    moves = list(game.mainline_moves())
    match = identify(conn, moves)
    h = game.headers
    with conn:
        cur = conn.execute(
            "INSERT INTO games (white, black, result, eco, opening, plies, pgn) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                h.get("White", "?"), h.get("Black", "?"), h.get("Result", "*"),
                match.eco if match else None, match.name if match else None,
                len(moves), str(game),
            ),
        )
    assert cur.lastrowid is not None
    return cur.lastrowid