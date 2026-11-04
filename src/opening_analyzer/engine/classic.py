from __future__ import annotations

import asyncio
from pathlib import Path

import chess

from opening_analyzer.evaluation.classic_parser import ClassicEval, parse_eval_output


class ClassicEvaluator:
    """Uruchamia Stockfisha <= 15.1 na jedno zapytanie `eval` (klasyczna ewaluacja bez NNUE)."""

    def __init__(self, path: Path, timeout_s: float = 10.0) -> None:
        self._path = path
        self._timeout = timeout_s

    async def evaluate(self, board: chess.Board) -> ClassicEval:
        commands = (
            "setoption name Use NNUE value false\n"
            f"position fen {board.fen()}\n"
            "eval\n"
            "quit\n"
        )
        proc = await asyncio.create_subprocess_exec(
            str(self._path),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        try:
            out, _ = await asyncio.wait_for(
                proc.communicate(commands.encode("utf-8")), timeout=self._timeout
            )
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            raise RuntimeError("Stockfish 15.1 nie odpowiedział na czas") from None
        text = out.decode("utf-8", errors="replace")
        if "Contributing terms" not in text:
            raise RuntimeError(
                "Brak tabeli klasycznej. Sprawdź, czy STOCKFISH_CLASSIC wskazuje na wersję <= 15.1."
            )
        return parse_eval_output(text)