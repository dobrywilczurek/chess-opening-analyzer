from __future__ import annotations

from dataclasses import dataclass

import chess

from opening_analyzer.analysis.tree import Node


@dataclass(frozen=True, slots=True)
class CriticalMove:
    node: Node
    loss_cp: int  # ile centypionów traci ruch względem najlepszego w tej pozycji


def mover_sign(parent: Node) -> int:
    return 1 if parent.board.turn == chess.WHITE else -1


def find_critical_moves(root: Node, threshold_cp: int = 50) -> list[CriticalMove]:
    """Ruchy, które tracą co najmniej `threshold_cp` względem najlepszego rodzeństwa."""
    found: list[CriticalMove] = []
    for parent in root.walk():
        scored = [c for c in parent.children if c.score_cp is not None]
        if len(scored) < 2:
            continue
        sign = mover_sign(parent)
        best = max(sign * c.score_cp for c in scored)  # type: ignore[operator]
        for child in scored:
            loss = best - sign * child.score_cp  # type: ignore[operator]
            if loss >= threshold_cp:
                found.append(CriticalMove(child, loss))
    return sorted(found, key=lambda m: m.loss_cp, reverse=True)