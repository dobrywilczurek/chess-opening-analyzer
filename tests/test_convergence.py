import chess

from opening_analyzer.analysis.convergence import (
    best_move_convergence_depth,
    score_convergence_depth,
)
from opening_analyzer.engine.models import DepthSnapshot

E4 = chess.Move.from_uci("e2e4")
D4 = chess.Move.from_uci("d2d4")


def snap(depth: int, cp: int, move: chess.Move) -> DepthSnapshot:
    return DepthSnapshot(depth=depth, score_cp=cp, pv=(move,))


def test_score_convergence() -> None:
    snaps = [snap(1, 80, E4), snap(2, 10, E4), snap(3, 32, E4), snap(4, 38, E4), snap(5, 35, E4)]
    assert score_convergence_depth(snaps, tolerance_cp=10) == 3


def test_best_move_convergence() -> None:
    snaps = [snap(1, 0, D4), snap(2, 0, E4), snap(3, 0, D4), snap(4, 0, E4), snap(5, 0, E4)]
    assert best_move_convergence_depth(snaps) == 4


def test_empty_returns_none() -> None:
    assert score_convergence_depth([]) is None
    assert best_move_convergence_depth([]) is None