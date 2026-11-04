from pathlib import Path

ENGINES_ROOT = Path(r"D:\Chess_opening_evaluation")

# Główny silnik do głębokiej analizy (17.1)
STOCKFISH_MAIN = Path(
    r"D:\Chess_opening_evaluation\stockfish-windows-x86-64-avx2\stockfish\stockfish-windows-x86-64-avx2.exe"
)

# Stockfish 15.1 do klasycznej dekompozycji
STOCKFISH_CLASSIC = Path(
    r"D:\Chess_opening_evaluation\stockfish 15.1\stockfish_15.1_win_x64_avx2\stockfish_15.1_win_x64_avx2\stockfish-windows-2022-x86-64-avx2.exe"
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "analyzer.db"
OPENINGS_DIR = DATA_DIR / "openings"