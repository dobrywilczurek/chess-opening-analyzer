from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import chess
import chess.pgn

from opening_analyzer.data.cache import AnalysisCache
from opening_analyzer.engine.session import EngineSession

INACCURACY_CP = 50
MISTAKE_CP = 100
BLUNDER_CP = 200


def classify(loss_cp: int) -> str:
    if loss_cp >= BLUNDER_CP:
        return "poważny błąd"
    if loss_cp >= MISTAKE_CP:
        return "błąd"
    if loss_cp >= INACCURACY_CP:
        return "niedokładność"
    return "ok"


@dataclass(frozen=True, slots=True)
class MoveReview:
    ply: int  # numer półruchu, od 1
    san: str
    color: chess.Color
    eval_before: int  # cp, perspektywa białych
    eval_after: int
    best_san: str | None  # najlepszy ruch silnika w pozycji przed ruchem
    loss_cp: int  # >= 0, z perspektywy gracza wykonującego ruch

    @property
    def verdict(self) -> str:
        return classify(self.loss_cp)

    @property
    def label(self) -> str:
        number = (self.ply + 1) // 2
        return f"{number}. {self.san}" if self.color == chess.WHITE else f"{number}... {self.san}"


def move_loss(eval_before: int, eval_after: int, color: chess.Color) -> int:
    """Strata ruchu w cp z perspektywy wykonującego ruch (nigdy ujemna)."""
    sign = 1 if color == chess.WHITE else -1
    return max(0, sign * (eval_before - eval_after))


def reviews_from_evals(
    start: chess.Board, moves: list[chess.Move], evals: list[int], best: list[str | None]
) -> list[MoveReview]:
    """Składa oceny pozycji (len = len(moves) + 1) w listę ocen ruchów."""
    assert len(evals) == len(moves) + 1
    board = start.copy()
    out: list[MoveReview] = []
    for i, move in enumerate(moves):
        color = board.turn
        san = board.san(move)
        out.append(
            MoveReview(
                ply=i + 1,
                san=san,
                color=color,
                eval_before=evals[i],
                eval_after=evals[i + 1],
                best_san=best[i],
                loss_cp=move_loss(evals[i], evals[i + 1], color),
            )
        )
        board.push(move)
    return out


async def review_game(
    session: EngineSession,
    cache: AnalysisCache | None,
    game: chess.pgn.Game,
    *,
    depth: int = 18,
    max_plies: int = 20,
    on_progress: Callable[[int, int], None] | None = None,
) -> list[MoveReview]:
    """Ocenia pierwsze `max_plies` półruchów partii. Zakłada, że silnik jest już uruchomiony."""
    start = game.board()
    moves = list(game.mainline_moves())[:max_plies]
    boards = [start.copy()]
    for move in moves:
        nxt = boards[-1].copy()
        nxt.push(move)
        boards.append(nxt)

    evals: list[int] = []
    best: list[str | None] = []
    for i, board in enumerate(boards):
        cached = cache.get(board, session.name, min_depth=depth) if cache else []
        if cached:
            snap = cached[0]
        else:
            snaps = await session.analyse_depths(board, depth) if not board.is_game_over() else []
            snap = snaps[-1] if snaps else None
            if snap is not None and cache is not None:
                cache.put(board, session.name, [snap])
        if snap is None:  # pozycja końcowa (mat/pat): ocena wynika z wyniku
            evals.append(_terminal_cp(board))
            best.append(None)
        else:
            evals.append(snap.score_cp)
            best.append(board.san(snap.pv[0]) if snap.pv and not board.is_game_over() else None)
        if on_progress is not None:
            on_progress(i + 1, len(boards))
    return reviews_from_evals(start, moves, evals, best)


def _terminal_cp(board: chess.Board) -> int:
    if board.is_checkmate():
        return -100_000 if board.turn == chess.WHITE else 100_000
    return 0

def first_deviation(reviews: list[MoveReview], threshold_cp: int = INACCURACY_CP) -> MoveReview | None:
    """Pierwszy ruch, który traci co najmniej `threshold_cp`."""
    return next((r for r in reviews if r.loss_cp >= threshold_cp), None)


def average_loss(reviews: list[MoveReview], color: chess.Color) -> float:
    losses = [r.loss_cp for r in reviews if r.color == color]
    return sum(losses) / len(losses) if losses else 0.0