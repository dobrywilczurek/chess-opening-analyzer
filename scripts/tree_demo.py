import asyncio

import chess

from opening_analyzer.analysis.critical import find_critical_moves
from opening_analyzer.analysis.tree import build_tree
from opening_analyzer.config import STOCKFISH_MAIN
from opening_analyzer.engine.session import EngineSession


async def main() -> None:
    board = chess.Board()
    for san in ["e4", "e5", "Nf3"]:
        board.push_san(san)

    async with EngineSession(STOCKFISH_MAIN, {"Threads": 2, "Hash": 256}) as sf:
        root = await build_tree(sf, board, depth=14, breadth=3, max_plies=3)

    for node in root.walk():
        if node.move is not None:
            print(f"{'  ' * node.ply}{node.san:<6} {node.score_cp:>5}")

    print("\nLinie krytyczne (strata >= 40 cp):")
    for m in find_critical_moves(root, threshold_cp=40)[:5]:
        print(f"  -{m.loss_cp} cp  {m.node.line_san()}")


if __name__ == "__main__":
    asyncio.run(main())