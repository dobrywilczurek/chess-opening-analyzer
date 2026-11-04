from __future__ import annotations

from dataclasses import dataclass

import chess


@dataclass(frozen=True, slots=True)
class DepthSnapshot:
    """Stan analizy silnika na jednej głębokości (ocena z perspektywy białych)."""

    depth: int
    score_cp: int
    pv: tuple[chess.Move, ...]
    seldepth: int | None = None
    nodes: int | None = None
    time_s: float | None = None

    @property
    def best_move(self) -> chess.Move | None:
        return self.pv[0] if self.pv else None