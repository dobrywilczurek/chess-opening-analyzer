import chess
import chess.engine
import pytest

from opening_analyzer.config import STOCKFISH_MAIN


def test_engine_path_exists() -> None:
    assert STOCKFISH_MAIN.exists(), f"Brak pliku: {STOCKFISH_MAIN}"


async def test_engine_returns_score_for_start_position() -> None:
    transport, engine = await chess.engine.popen_uci(str(STOCKFISH_MAIN))
    try:
        info = await engine.analyse(chess.Board(), chess.engine.Limit(depth=10))
        cp = info["score"].white().score(mate_score=100_000)
        assert cp is not None
        assert abs(cp) < 100  # pozycja startowa jest w przybliżeniu wyrównana
    finally:
        await engine.quit()