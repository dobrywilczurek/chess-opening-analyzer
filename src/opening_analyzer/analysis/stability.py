from __future__ import annotations

import sqlite3
from dataclasses import dataclass

import numpy as np

from opening_analyzer.analysis.convergence import (
    best_move_convergence_depth,
    score_convergence_depth,
)
from opening_analyzer.engine.models import DepthSnapshot


@dataclass(frozen=True, slots=True)
class StabilityReport:
    depths: list[int]
    mean_abs_dev: list[float]      # średnie |ocena(d) - ocena(ref)| w cp
    median_abs_dev: list[float]
    p90_abs_dev: list[float]
    score_conv: list[int]          # głębokość zbieżności oceny, per pozycja
    move_conv: list[int]           # głębokość stabilizacji ruchu, per pozycja
    n_positions: int


def load_series(conn: sqlite3.Connection, engine: str, min_depth: int) -> list[list[DepthSnapshot]]:
    """Wszystkie pozycje z cache, które mają serię sięgającą co najmniej `min_depth`."""
    import chess

    epds = [r[0] for r in conn.execute(
        "SELECT DISTINCT epd FROM analysis_cache WHERE engine = ? AND depth >= ?", (engine, min_depth)
    )]
    series = []
    for epd in epds:
        rows = conn.execute(
            "SELECT depth, score_cp, pv_uci, nodes FROM analysis_cache "
            "WHERE epd = ? AND engine = ? ORDER BY depth", (epd, engine),
        ).fetchall()
        series.append([
            DepthSnapshot(depth=d, score_cp=cp,
                          pv=tuple(chess.Move.from_uci(u) for u in pv.split()), nodes=n)
            for d, cp, pv, n in rows
        ])
    return series


def build_report(series: list[list[DepthSnapshot]], ref_depth: int, tolerance_cp: int = 10) -> StabilityReport:
    series = [s for s in series if s and s[-1].depth >= ref_depth]
    depths = list(range(1, ref_depth))
    dev = np.full((len(series), len(depths)), np.nan)
    for i, snaps in enumerate(series):
        by_depth = {s.depth: s.score_cp for s in snaps}
        ref = by_depth[ref_depth]
        for j, d in enumerate(depths):
            if d in by_depth:
                dev[i, j] = abs(by_depth[d] - ref)
    trimmed = [[s for s in snaps if s.depth <= ref_depth] for snaps in series]
    return StabilityReport(
        depths=depths,
        mean_abs_dev=np.nanmean(dev, axis=0).tolist(),
        median_abs_dev=np.nanmedian(dev, axis=0).tolist(),
        p90_abs_dev=np.nanpercentile(dev, 90, axis=0).tolist(),
        score_conv=[score_convergence_depth(t, tolerance_cp) or ref_depth for t in trimmed],
        move_conv=[best_move_convergence_depth(t) or ref_depth for t in trimmed],
        n_positions=len(series),
    )