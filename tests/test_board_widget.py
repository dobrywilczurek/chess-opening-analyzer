import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import chess
import pytest
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QApplication

from opening_analyzer.ui.board_widget import BoardWidget


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_square_mapping(app) -> None:
    w = BoardWidget()
    w.resize(400, 400)
    assert w.square_at(QPointF(25, 375)) == chess.A1
    assert w.square_at(QPointF(375, 25)) == chess.H8
    assert w.square_at(QPointF(-5, 10)) is None


def test_square_mapping_flipped(app) -> None:
    w = BoardWidget()
    w.resize(400, 400)
    w.set_flipped(True)
    assert w.square_at(QPointF(375, 25)) == chess.A1


def test_rect_and_square_are_inverse(app) -> None:
    w = BoardWidget()
    w.resize(500, 400)  # nieprostokątne okno, plansza wyśrodkowana
    for flipped in (False, True):
        w.set_flipped(flipped)
        for sq in chess.SQUARES:
            assert w.square_at(w.square_rect(sq).center()) == sq