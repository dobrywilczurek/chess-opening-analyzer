from __future__ import annotations

from dataclasses import dataclass

import chess

from opening_analyzer.evaluation.classic_parser import ClassicEval

GROUPS: dict[str, tuple[str, ...]] = {
    "material": ("Material", "Imbalance"),
    "activity": ("Mobility", "Space", "Knights", "Bishops", "Rooks", "Queens"),
    "king_safety": ("King safety", "Threats"),
    "structure": ("Pawns", "Passed"),
    "other": ("Winnable",),
}

# Stałe z Stockfisha 15.1 (wartości MG figur i granice fazy gry)
_PIECE_MG = {chess.KNIGHT: 781, chess.BISHOP: 825, chess.ROOK: 1276, chess.QUEEN: 2538}
_MIDGAME_LIMIT = 15258
_ENDGAME_LIMIT = 3915
PHASE_MAX = 128


def game_phase(board: chess.Board) -> int:
    """128 = pełne middlegame, 0 = czysty endgame (jak w Stockfishu, wg materiału figur)."""
    npm = sum(
        value * len(board.pieces(piece_type, color))
        for piece_type, value in _PIECE_MG.items()
        for color in (chess.WHITE, chess.BLACK)
    )
    npm = max(_ENDGAME_LIMIT, min(npm, _MIDGAME_LIMIT))
    return (npm - _ENDGAME_LIMIT) * PHASE_MAX // (_MIDGAME_LIMIT - _ENDGAME_LIMIT)


def blend_cp(mg: float, eg: float, phase: int) -> float:
    return 100.0 * (mg * phase + eg * (PHASE_MAX - phase)) / PHASE_MAX


@dataclass(frozen=True, slots=True)
class Decomposition:
    phase: int
    groups: dict[str, float]  # centypiony, perspektywa białych
    terms: dict[str, float]  # to samo, ale przez składowa
    classical_cp: float | None  # ocena klasyczna wyrzucona przez silnik

    @property
    def explained_cp(self) -> float:
        return sum(self.groups.values())

    @property
    def residual_cp(self) -> float | None:
        """Różnica między oceną klasyczną silnika a sumą składowych (zaokrąglenia, skala)."""
        if self.classical_cp is None:
            return None
        return self.classical_cp - self.explained_cp

    def unexplained_vs(self, reference_cp: float) -> float:
        """Ile z oceny referencyjnej (np. Stockfish 17.1) NIE wynika ze składowych."""
        return reference_cp - self.explained_cp


def decompose(ev: ClassicEval, board: chess.Board) -> Decomposition:
    phase = game_phase(board)
    terms: dict[str, float] = {}
    for name, score in ev.terms.items():
        if name == "Total" or score.total_mg is None or score.total_eg is None:
            continue
        terms[name] = blend_cp(score.total_mg, score.total_eg, phase)

    groups = {g: sum(terms.get(t, 0.0) for t in names) for g, names in GROUPS.items()}
    classical_cp = ev.classical * 100.0 if ev.classical is not None else None
    return Decomposition(phase=phase, groups=groups, terms=terms, classical_cp=classical_cp)