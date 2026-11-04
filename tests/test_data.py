import io
from pathlib import Path

import chess
import pytest

from opening_analyzer.data.cache import AnalysisCache
from opening_analyzer.data.db import connect
from opening_analyzer.data.games import iter_games, parse_fen, store_game
from opening_analyzer.data.openings import identify, import_tsv
from opening_analyzer.engine.models import DepthSnapshot

TSV = (
    "eco\tname\tpgn\n"
    "C20\tKing's Pawn Game\t1. e4 e5\n"
    "C60\tRuy Lopez\t1. e4 e5 2. Nf3 Nc6 3. Bb5\n"
)


@pytest.fixture
def conn(tmp_path: Path):
    c = connect()
    f = tmp_path / "x.tsv"
    f.write_text(TSV, encoding="utf-8")
    assert import_tsv(c, f) == 2
    return c


def moves(*sans: str) -> list[chess.Move]:
    b = chess.Board()
    out = []
    for s in sans:
        m = b.push_san(s)
        out.append(m)
    return out


def test_identify_deepest_match(conn) -> None:
    m = identify(conn, moves("e4", "e5", "Nf3", "Nc6", "Bb5", "a6"))
    assert m is not None and m.name == "Ruy Lopez" and m.ply == 5


def test_identify_transposition(conn) -> None:
    m = identify(conn, moves("Nf3", "Nc6", "e4", "e5", "Bb5"))
    assert m is not None and m.name == "Ruy Lopez"


def test_identify_unknown(conn) -> None:
    assert identify(conn, moves("a3", "a6")) is None


def test_parse_fen() -> None:
    assert parse_fen(chess.STARTING_FEN).turn == chess.WHITE
    with pytest.raises(ValueError):
        parse_fen("to nie jest fen")


def test_store_game_assigns_opening(conn) -> None:
    pgn = '[White "A"]\n[Black "B"]\n[Result "1-0"]\n\n1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 1-0\n'
    game = next(iter_games(io.StringIO(pgn)))
    gid = store_game(conn, game)
    row = conn.execute("SELECT opening, plies FROM games WHERE id = ?", (gid,)).fetchone()
    assert row == ("Ruy Lopez", 6)


def test_cache_roundtrip() -> None:
    cache = AnalysisCache(connect())
    board = chess.Board()
    snaps = [
        DepthSnapshot(depth=d, score_cp=20 + d, pv=(chess.Move.from_uci("e2e4"),), nodes=100 * d)
        for d in (1, 2, 3)
    ]
    cache.put(board, "Stockfish 17.1", snaps)
    assert cache.get(board, "Stockfish 17.1") == snaps
    assert cache.get(board, "Stockfish 17.1", min_depth=3) == snaps[2:]
    assert cache.get(board, "inny silnik") == []