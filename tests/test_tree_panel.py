import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import chess
import pytest
from PySide6.QtWidgets import QApplication

from opening_analyzer.analysis.tree import Node
from opening_analyzer.ui.tree_panel import TreePanel, move_label


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def child(parent: Node, uci: str, cp: int) -> Node:
    move = chess.Move.from_uci(uci)
    board = parent.board.copy()
    san = board.san(move)
    board.push(move)
    node = Node(board=board, move=move, san=san, score_cp=cp, parent=parent)
    parent.children.append(node)
    return node


def test_labels() -> None:
    root = Node(board=chess.Board())
    e4 = child(root, "e2e4", 30)
    e5 = child(e4, "e7e5", 30)
    assert move_label(e4) == "1. e4"
    assert move_label(e5) == "1... e5"


def test_critical_marking_and_threshold(app) -> None:
    panel = TreePanel()
    root = Node(board=chess.Board())
    panel.begin(root, 2, 1)
    good = child(root, "e2e4", 30)
    bad = child(root, "f2f3", -60)
    panel.add_node(good)
    panel.add_node(bad)
    panel.finish()
    assert panel._items[id(bad)].text(2) == "-90"
    assert panel._items[id(good)].text(2) == ""
    panel.threshold.setValue(100)  # strata 90 < 100
    assert panel._items[id(bad)].text(2) == ""