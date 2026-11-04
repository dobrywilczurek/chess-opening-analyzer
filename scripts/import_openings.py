from opening_analyzer.config import DB_PATH, OPENINGS_DIR
from opening_analyzer.data.db import connect
from opening_analyzer.data.openings import identify, import_directory

import chess

conn = connect(DB_PATH)
print("Zaimportowano otwarć:", import_directory(conn, OPENINGS_DIR))

board = chess.Board()
moves = [board.push_san(s) for s in ["Nf3", "d5", "g3", "Nf6", "Bg2"]]
print(identify(conn, moves))