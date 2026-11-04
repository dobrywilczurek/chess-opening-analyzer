from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from types import TracebackType
from typing import Any

import chess
import chess.engine

from opening_analyzer.engine.models import DepthSnapshot

MATE_SCORE = 100_000


class EngineSession:
    """Asynchroniczny menedżer silnika UCI: `async with EngineSession(path) as sf: ...`"""

    def __init__(self, path: Path, options: dict[str, Any] | None = None) -> None:
        self._path = path
        self._options = options or {}
        self._engine: chess.engine.UciProtocol | None = None

    async def __aenter__(self) -> EngineSession:
        _, self._engine = await chess.engine.popen_uci(str(self._path))
        if self._options:
            await self._engine.configure(self._options)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._engine is not None:
            await self._engine.quit()
            self._engine = None

    @property
    def name(self) -> str:
        assert self._engine is not None
        return str(self._engine.id.get("name", "unknown"))

    async def analyse_depths(
        self,
        board: chess.Board,
        max_depth: int,
        on_snapshot: Callable[[DepthSnapshot], None] | None = None,
    ) -> list[DepthSnapshot]:
        """Po jednym snapshocie na głębokość, z OSTATNIEGO info danej głębokości."""
        assert self._engine is not None
        snapshots: list[DepthSnapshot] = []
        pending: DepthSnapshot | None = None

        def flush() -> None:
            if pending is not None:
                snapshots.append(pending)
                if on_snapshot is not None:
                    on_snapshot(pending)

        with await self._engine.analysis(board, chess.engine.Limit(depth=max_depth)) as analysis:
            async for info in analysis:
                snap = self._to_snapshot(info)
                if snap is None:
                    continue
                if pending is not None and snap.depth != pending.depth:
                    flush()
                pending = snap
        flush()
        return snapshots

    @staticmethod
    def _to_snapshot(info: chess.engine.InfoDict) -> DepthSnapshot | None:
        depth = info.get("depth")
        score = info.get("score")
        pv = info.get("pv")
        if depth is None or score is None or not pv:
            return None
        time_s = info.get("time")
        return DepthSnapshot(
            depth=depth,
            score_cp=score.white().score(mate_score=MATE_SCORE) or 0,
            pv=tuple(pv),
            seldepth=info.get("seldepth"),
            nodes=info.get("nodes"),
            time_s=float(time_s) if time_s is not None else None,
        )

    async def top_moves(
        self, board: chess.Board, depth: int, multipv: int
    ) -> list[tuple[chess.Move, int]]:
        """Zwraca `multipv` najlepszych ruchów z oceną w cp (perspektywa białych)."""
        assert self._engine is not None
        infos = await self._engine.analyse(
            board, chess.engine.Limit(depth=depth), multipv=multipv
        )
        result: list[tuple[chess.Move, int]] = []
        for info in infos:
            pv = info.get("pv")
            score = info.get("score")
            if pv and score is not None:
                cp = score.white().score(mate_score=MATE_SCORE) or 0
                result.append((pv[0], cp))
        return result