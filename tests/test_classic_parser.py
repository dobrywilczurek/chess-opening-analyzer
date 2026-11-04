from pathlib import Path

import pytest

from opening_analyzer.evaluation.classic_parser import parse_eval_output

FIXTURES = Path(__file__).parent / "fixtures"
EXPECTED_TERMS = {"Material", "Imbalance", "Pawns", "Mobility", "King safety", "Space", "Total"}


def load(name: str) -> str:
    return (FIXTURES / f"eval_{name}.txt").read_text(encoding="utf-8")


def test_startpos_is_symmetric() -> None:
    result = parse_eval_output(load("startpos"))
    assert result.classical == pytest.approx(0.0)
    assert result.terms["Mobility"].total_mg == pytest.approx(0.0)


@pytest.mark.parametrize(
    "name", ["startpos", "ruy_lopez", "sicilian_najdorf", "queens_gambit", "scandinavian"]
)
def test_all_fixtures_have_expected_terms(name: str) -> None:
    result = parse_eval_output(load(name))
    assert EXPECTED_TERMS <= set(result.terms)
    assert result.classical is not None


def test_header_rows_are_ignored() -> None:
    result = parse_eval_output(load("ruy_lopez"))
    assert "Term" not in result.terms