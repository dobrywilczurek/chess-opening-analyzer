import chess

from opening_analyzer.analysis.stability import build_report
from opening_analyzer.engine.models import DepthSnapshot

E4 = chess.Move.from_uci("e2e4")


def series(scores: list[int]) -> list[DepthSnapshot]:
    return [DepthSnapshot(depth=i + 1, score_cp=s, pv=(E4,)) for i, s in enumerate(scores)]


def test_deviation_from_reference() -> None:
    data = [series([50, 30, 20, 20]), series([0, 10, 10, 10])]
    rep = build_report(data, ref_depth=4)
    assert rep.n_positions == 2
    assert rep.depths == [1, 2, 3]
    assert rep.mean_abs_dev == [(30 + 10) / 2, (10 + 0) / 2, (0 + 0) / 2]


def test_too_shallow_series_are_dropped() -> None:
    rep = build_report([series([1, 2, 3]), series([1, 2, 3, 4])], ref_depth=4)
    assert rep.n_positions == 1