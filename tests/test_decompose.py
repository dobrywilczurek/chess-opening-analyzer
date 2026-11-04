from pathlib import Path

import chess
import pytest

from opening_analyzer.evaluation.classic_parser import parse_eval_output
from opening_analyzer.evaluation.decompose import GROUPS, decompose, game_phase

FIXTURES = Path(__file__).parent / "fixtures"
NAMES = ["startpos", "ruy_lopez", "sicilian_najdorf", "queens_gambit", "scandinavian"]


def load(name: str) -> tuple[chess.Board, str]:
    text = (FIXTURES / f"eval_{name}.txt").read_text(encoding="utf-8")
    fen = text.splitlines()[0].removeprefix("FEN: ")
    return chess.Board(fen), text


def test_phase_extremes() -> None:
    assert game_phase(chess.Board()) == 128
    assert game_phase(chess.Board("8/8/4k3/8/8/4K3/4P3/8 w - - 0 1")) == 0


def test_startpos_all_groups_zero() -> None:
    board, text = load("startpos")
    dec = decompose(parse_eval_output(text), board)
    assert all(v == pytest.approx(0.0) for v in dec.groups.values())


@pytest.mark.parametrize("name", NAMES)
def test_sum_of_groups_matches_classical_eval(name: str) -> None:
    board, text = load(name)
    dec = decompose(parse_eval_output(text), board)
    assert dec.residual_cp is not None
    assert abs(dec.residual_cp) < 10  # cp; zaokrąglenia tabeli do 0.01


def test_all_terms_are_assigned_to_a_group() -> None:
    board, text = load("ruy_lopez")
    dec = decompose(parse_eval_output(text), board)
    assigned = {t for names in GROUPS.values() for t in names}
    assert set(dec.terms) <= assigned