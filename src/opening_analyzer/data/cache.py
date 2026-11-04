from __future__ import annotations

import sqlite3

import chess

from opening_analyzer.engine.models import DepthSnapshot


class AnalysisCache:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def put(self, board: chess.Board, engine: str, snaps: list[DepthSnapshot]) -> None:
        epd = board.epd()
        rows = [
            (epd, engine, s.depth, s.score_cp, " ".join(m.uci() for m in s.pv), s.nodes)
            for s in snaps
        ]
        with self._conn:
            self._conn.executemany(
                "INSERT OR REPLACE INTO analysis_cache VALUES (?, ?, ?, ?, ?, ?)", rows
            )

    def get(self, board: chess.Board, engine: str, min_depth: int = 1) -> list[DepthSnapshot]:
        cur = self._conn.execute(
            "SELECT depth, score_cp, pv_uci, nodes FROM analysis_cache "
            "WHERE epd = ? AND engine = ? AND depth >= ? ORDER BY depth",
            (board.epd(), engine, min_depth),
        )
        return [
            DepthSnapshot(
                depth=d, score_cp=cp,
                pv=tuple(chess.Move.from_uci(u) for u in pv.split()), nodes=n,
            )
            for d, cp, pv, n in cur
        ]