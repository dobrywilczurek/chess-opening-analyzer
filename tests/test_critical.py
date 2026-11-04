import chess

from opening_analyzer.analysis.critical import find_critical_moves
from opening_analyzer.analysis.tree import Node


def child(parent: Node, uci: str, cp: int) -> Node:
    move = chess.Move.from_uci(uci)
    board = parent.board.copy()
    san = board.san(move)
    board.push(move)
    node = Node(board=board, move=move, san=san, score_cp=cp, parent=parent)
    parent.children.append(node)
    return node


def test_white_loses_when_eval_drops() -> None:
    root = Node(board=chess.Board())
    child(root, "e2e4", 30)
    child(root, "f2f3", -60)  # białe tracą 90 cp
    result = find_critical_moves(root, threshold_cp=50)
    assert len(result) == 1
    assert result[0].node.san == "f3"
    assert result[0].loss_cp == 90


def test_black_perspective_is_flipped() -> None:
    root = Node(board=chess.Board())
    e4 = child(root, "e2e4", 30)
    child(e4, "e7e5", 30)
    child(e4, "f7f6", 120)  # dla czarnych wzrost oceny = strata 90 cp
    result = find_critical_moves(root, threshold_cp=50)
    assert [m.node.san for m in result] == ["f6"]


def test_no_critical_when_close() -> None:
    root = Node(board=chess.Board())
    child(root, "e2e4", 30)
    child(root, "d2d4", 25)
    assert find_critical_moves(root, threshold_cp=50) == []