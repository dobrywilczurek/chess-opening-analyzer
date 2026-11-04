from __future__ import annotations

from collections.abc import Sequence

from opening_analyzer.engine.models import DepthSnapshot


def score_convergence_depth(snaps: Sequence[DepthSnapshot], tolerance_cp: int = 10) -> int | None:
    """Najmniejsza głębokość d, od której wszystkie oceny leżą w ±tolerance_cp od oceny końcowej."""
    if not snaps:
        return None
    final = snaps[-1].score_cp
    result = snaps[-1].depth
    for snap in reversed(snaps):
        if abs(snap.score_cp - final) > tolerance_cp:
            break
        result = snap.depth
    return result


def best_move_convergence_depth(snaps: Sequence[DepthSnapshot]) -> int | None:
    """Najmniejsza głębokość d, od której pierwszy ruch linii głównej już się nie zmienia."""
    if not snaps:
        return None
    final = snaps[-1].best_move
    result = snaps[-1].depth
    for snap in reversed(snaps):
        if snap.best_move != final:
            break
        result = snap.depth
    return result