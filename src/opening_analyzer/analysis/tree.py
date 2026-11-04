from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass, field

import chess

from opening_analyzer.engine.session import EngineSession


@dataclass(slots=True)
class Node:
    board: chess.Board
    move: chess.Move | None = None  # ruch prowadzący do tej pozycji
    san: str | None = None
    score_cp: int | None = None  # ocena TEJ pozycji, perspektywa białych
    parent: Node | None = field(default=None, repr=False)
    children: list[Node] = field(default_factory=list)

    @property
    def ply(self) -> int:
        return len(self.board.move_stack)

    def line_san(self) -> str:
        """Zapis wariantu od korzenia do tego węzła."""
        moves: list[chess.Move] = []
        node: Node | None = self
        while node is not None and node.move is not None:
            moves.append(node.move)
            node = node.parent
        moves.reverse()
        root = node.board if node is not None else chess.Board()
        return root.variation_san(moves) if moves else ""

    def walk(self) -> Iterator[Node]:
        yield self
        for child in self.children:
            yield from child.walk()


async def build_tree(
    session: EngineSession,
    root_board: chess.Board,
    *,
    depth: int = 16,
    breadth: int = 3,
    max_plies: int = 4,
    on_node: Callable[[Node], None] | None = None,
    root: Node | None = None,
) -> Node:
    """Buduje drzewo wariantów: w każdym węźle `breadth` najlepszych ruchów (MultiPV)."""
    root = Node(board=root_board.copy())
    frontier = [root]
    for _ in range(max_plies):
        next_frontier: list[Node] = []
        for node in frontier:
            if node.board.is_game_over():
                continue
            for move, cp in await session.top_moves(node.board, depth, breadth):
                board = node.board.copy()
                san = board.san(move)
                board.push(move)
                child = Node(board=board, move=move, san=san, score_cp=cp, parent=node)
                node.children.append(child)
                next_frontier.append(child)
                if on_node is not None:
                    on_node(child)
        frontier = next_frontier
    return root