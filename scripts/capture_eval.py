import subprocess
from pathlib import Path

import chess

from opening_analyzer.config import STOCKFISH_CLASSIC

OUT = Path(__file__).resolve().parents[1] / "tests" / "fixtures"

POSITIONS: dict[str, list[str]] = {
    "startpos": [],
    "ruy_lopez": ["e4", "e5", "Nf3", "Nc6", "Bb5"],
    "sicilian_najdorf": ["e4", "c5", "Nf3", "d6", "d4", "cxd4", "Nxd4", "Nf6", "Nc3", "a6"],
    "queens_gambit": ["d4", "d5", "c4", "e6", "Nc3", "Nf6"],
    "scandinavian": ["e4", "d5", "exd5", "Qxd5", "Nc3", "Qa5"],
}


def run_eval(fen: str, nnue: bool) -> str:
    commands = (
        f"setoption name Use NNUE value {str(nnue).lower()}\n"
        f"position fen {fen}\n"
        "eval\n"
        "quit\n"
    )
    result = subprocess.run(
        [str(STOCKFISH_CLASSIC)], input=commands, capture_output=True, text=True, timeout=30
    )
    return result.stdout


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, moves in POSITIONS.items():
        board = chess.Board()
        for san in moves:
            board.push_san(san)
        text = f"FEN: {board.fen()}\n" + run_eval(board.fen(), nnue=False)
        (OUT / f"eval_{name}.txt").write_text(text, encoding="utf-8")
        print(f"zapisano eval_{name}.txt")


if __name__ == "__main__":
    main()