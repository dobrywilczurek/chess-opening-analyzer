import asyncio
import sys

from opening_analyzer.analysis.benchmark_set import sample_positions
from opening_analyzer.config import DB_PATH, STOCKFISH_MAIN
from opening_analyzer.data.cache import AnalysisCache
from opening_analyzer.data.db import connect
from opening_analyzer.engine.session import EngineSession

N = int(sys.argv[1]) if len(sys.argv) > 1 else 100
DEPTH = 24


async def main() -> None:
    conn = connect(DB_PATH)
    cache = AnalysisCache(conn)
    positions = sample_positions(conn, N)
    async with EngineSession(STOCKFISH_MAIN, {"Threads": 2, "Hash": 256}) as sf:
        for i, (eco, name, board) in enumerate(positions, 1):
            if cache.get(board, sf.name, min_depth=DEPTH):
                print(f"[{i}/{N}] {eco} {name}: w cache")
                continue
            snaps = await sf.analyse_depths(board, DEPTH)
            cache.put(board, sf.name, snaps)
            print(f"[{i}/{N}] {eco} {name}: {len(snaps)} głębokości")


if __name__ == "__main__":
    asyncio.run(main())