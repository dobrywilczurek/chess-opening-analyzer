import chess

from opening_analyzer.analysis.game_review import (
    average_loss,
    classify,
    first_deviation,
    move_loss,
    reviews_from_evals,
)


def moves(*sans: str) -> list[chess.Move]:
    b = chess.Board()
    out = []
    for s in sans:
        out.append(b.push_san(s))
    return out


def test_move_loss_perspective() -> None:
    assert move_loss(30, -20, chess.WHITE) == 50   # białe pogorszyły o 50
    assert move_loss(30, 80, chess.BLACK) == 50    # czarne: ocena rośnie dla białych
    assert move_loss(30, 60, chess.WHITE) == 0     # poprawa, strata nie jest ujemna


def test_classify_thresholds() -> None:
    assert [classify(x) for x in (10, 50, 100, 200)] == [
        "ok", "niedokładność", "błąd", "poważny błąd",
    ]


def test_reviews_and_first_deviation() -> None:
    ms = moves("e4", "e5", "Qh5", "Nc6")
    evals = [20, 30, 25, -60, -50]  # 3.Qh5 traci 85 cp
    reviews = reviews_from_evals(chess.Board(), ms, evals, [None] * 4)
    assert [r.label for r in reviews] == ["1. e4", "1... e5", "2. Qh5", "2... Nc6"]
    dev = first_deviation(reviews)
    assert dev is not None and dev.san == "Qh5" and dev.loss_cp == 85


def test_average_loss_per_color() -> None:
    ms = moves("e4", "e5", "Qh5", "Nc6")
    reviews = reviews_from_evals(chess.Board(), ms, [20, 30, 25, -60, -50], [None] * 4)
    assert average_loss(reviews, chess.WHITE) == (0 + 85) / 2
    assert average_loss(reviews, chess.BLACK) == (0 + 10) / 2