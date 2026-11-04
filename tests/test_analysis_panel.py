import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import chess
import pytest
from PySide6.QtWidgets import QApplication

from opening_analyzer.engine.models import DepthSnapshot
from opening_analyzer.ui.analysis_panel import AnalysisPanel, format_score


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_format_score() -> None:
    assert format_score(34) == "+0.34"
    assert format_score(-120) == "-1.20"
    assert format_score(0) == "+0.00"
    assert format_score(99_990) == "mat dla białych"
    assert format_score(-99_990) == "mat dla czarnych"


def test_panel_collects_snapshots_and_resets(app) -> None:
    panel = AnalysisPanel()
    board = chess.Board()
    move = chess.Move.from_uci("e2e4")
    for d in (1, 2, 3):
        panel.add_snapshot(DepthSnapshot(depth=d, score_cp=10 * d, pv=(move,)), board)
    assert panel._depths == [1, 2, 3]
    assert panel.score_label.text() == "+0.30"
    assert panel.pv_label.text() == "1. e4"
    panel.reset()
    assert panel._depths == []