from __future__ import annotations

import csv
import io
import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import chess
import chess.pgn


@dataclass(frozen=True, slots=True)
class OpeningMatch:
    eco: str
    name: str
    ply: int  # w którym półruchu partii pozycja pasuje do otwarcia


def import_tsv(conn: sqlite3.Connection, path: Path) -> int:
    """Dopisuje otwarcia z jednego pliku TSV, zwraca liczbę wierszy."""
    rows: list[tuple[str, str, str, str, int]] = []
    with path.open(encoding="utf-8", newline="") as f:
        for rec in csv.DictReader(f, delimiter="\t"):
            game = chess.pgn.read_game(io.StringIO(rec["pgn"]))
            if game is None:
                continue
            board = game.board()
            for move in game.mainline_moves():
                board.push(move)
            rows.append((rec["eco"], rec["name"], rec["pgn"], board.epd(), len(board.move_stack)))
    with conn:
        conn.executemany(
            "INSERT INTO openings (eco, name, pgn, epd, ply) VALUES (?, ?, ?, ?, ?)", rows
        )
    return len(rows)


def import_directory(conn: sqlite3.Connection, directory: Path) -> int:
    with conn:
        conn.execute("DELETE FROM openings")
    return sum(import_tsv(conn, p) for p in sorted(directory.glob("*.tsv")))


def identify(conn: sqlite3.Connection, moves: Iterable[chess.Move]) -> OpeningMatch | None:
    """Najgłębsza pozycja partii, która występuje w bazie otwarć (uwzględnia transpozycje)."""
    board = chess.Board()
    best: OpeningMatch | None = None
    for move in moves:
        board.push(move)
        row = conn.execute(
            "SELECT eco, name FROM openings WHERE epd = ? ORDER BY ply DESC LIMIT 1",
            (board.epd(),),
        ).fetchone()
        if row is not None:
            best = OpeningMatch(row[0], row[1], len(board.move_stack))
    return best