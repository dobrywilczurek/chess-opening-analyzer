import asyncio

import chess

from opening_analyzer.analysis.convergence import (
    best_move_convergence_depth,
    score_convergence_depth,
)
from opening_analyzer.config import STOCKFISH_MAIN
from opening_analyzer.engine.session import EngineSession


async def main() -> None:
    board = chess.Board()
    for san in ["e4", "e5", "Nf3", "Nc6", "Bb5"]:
        board.push_san(san)

    async with EngineSession(STOCKFISH_MAIN, {"Threads": 2, "Hash": 256}) as sf:
        snaps = await sf.analyse_depths(board, max_depth=22)

    for s in snaps:
        move = board.san(s.best_move) if s.best_move else "-"
        print(f"{s.depth:>3} {s.score_cp:>6} {move}")
    print("Zbieżność oceny (±10 cp):", score_convergence_depth(snaps, 10))
    print("Zbieżność pierwszego ruchu:", best_move_convergence_depth(snaps))


if __name__ == "__main__":
    asyncio.run(main())