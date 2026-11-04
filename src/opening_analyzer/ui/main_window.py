from __future__ import annotations

import asyncio
import contextlib
import sqlite3

import chess
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from opening_analyzer.analysis.convergence import (
    best_move_convergence_depth,
    score_convergence_depth,
)
from opening_analyzer.config import DB_PATH, STOCKFISH_MAIN
from opening_analyzer.data.db import connect
from opening_analyzer.data.games import parse_fen
from opening_analyzer.data.openings import identify
from opening_analyzer.engine.models import DepthSnapshot
from opening_analyzer.engine.session import EngineSession
from opening_analyzer.ui.analysis_panel import AnalysisPanel
from opening_analyzer.ui.board_widget import BoardWidget

from opening_analyzer.config import STOCKFISH_CLASSIC
from opening_analyzer.engine.classic import ClassicEvaluator
from opening_analyzer.evaluation.decompose import decompose
from opening_analyzer.ui.decomposition_panel import DecompositionPanel

from opening_analyzer.data.cache import AnalysisCache
from opening_analyzer.ui.review_dialog import ReviewDialog

from PySide6.QtWidgets import QTabWidget
from opening_analyzer.analysis.tree import Node, build_tree
from opening_analyzer.ui.tree_panel import TreePanel


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Opening Analyzer")
        self.resize(1200, 700)

        self._board = chess.Board()
        self._conn: sqlite3.Connection | None = connect(DB_PATH) if DB_PATH.exists() else None

        # silnik i analiza
        self._session: EngineSession | None = None
        self._task: asyncio.Future[None] | None = None
        self._generation = 0  # numer żądania; pozwala ignorować nieaktualne wyniki
        self._tree_task: asyncio.Future[None] | None = None

        self._classic = ClassicEvaluator(STOCKFISH_CLASSIC)
        self._decomp_generation = 0
        self._last_score_cp: int | None = None  # ostatnia ocena 17.1 dla bieżącej pozycji

        self.board_widget = BoardWidget(self._board)
        self.board_widget.move_made.connect(self._on_move)

        self.status = QLabel()
        self.opening = QLabel("Otwarcie: -")
        self.moves = QListWidget()
        self.fen_edit = QLineEdit()
        self.fen_edit.setPlaceholderText("Wklej FEN i naciśnij Enter")
        self.fen_edit.returnPressed.connect(self._load_fen)

        undo = QPushButton("Cofnij")
        undo.clicked.connect(self._undo)
        reset = QPushButton("Nowa partia")
        reset.clicked.connect(self._reset)
        flip = QPushButton("Obróć")
        review = QPushButton("Analiza PGN...")
        review.clicked.connect(self._open_review)
        flip.clicked.connect(lambda: self.board_widget.set_flipped(not self.board_widget.flipped))
        buttons = QHBoxLayout()
        for b in (undo, reset, flip, review):
            buttons.addWidget(b)

        left = QVBoxLayout()
        left.addWidget(self.status)
        left.addWidget(self.opening)
        left.addWidget(self.moves, stretch=1)
        left.addLayout(buttons)
        left.addWidget(self.fen_edit)
        left_box = QWidget()
        left_box.setLayout(left)
        left_box.setMinimumWidth(240)

        # panel silnika
        self.live = QCheckBox("Analiza na żywo")
        self.live.setChecked(True)
        self.live.toggled.connect(lambda _: self._restart_analysis())
        self.depth = QSpinBox()
        self.depth.setRange(8, 40)
        self.depth.setValue(24)
        self.depth.setPrefix("głębokość ")
        self.depth.editingFinished.connect(self._restart_analysis)
        self.panel = AnalysisPanel()

        self.decomp_panel = DecompositionPanel()

        engine_row = QHBoxLayout()
        engine_row.addWidget(self.live)
        engine_row.addWidget(self.depth)
        right = QVBoxLayout()
        right.addLayout(engine_row)
        self.tree_panel = TreePanel()
        self.tree_panel.build_requested.connect(self._start_tree)
        self.tree_panel.cancel_requested.connect(self._cancel_tree)
        self.tree_panel.position_selected.connect(self._set_board)

        analysis_tab = QWidget()
        analysis_layout = QVBoxLayout(analysis_tab)
        analysis_layout.setContentsMargins(0, 0, 0, 0)
        analysis_layout.addWidget(self.panel, stretch=2)
        analysis_layout.addWidget(self.decomp_panel, stretch=1)

        tabs = QTabWidget()
        tabs.addTab(analysis_tab, "Analiza")
        tabs.addTab(self.tree_panel, "Drzewo wariantów")
        right.addWidget(tabs, stretch=1)
        right_box = QWidget()
        right_box.setLayout(right)
        right_box.setMinimumWidth(340)

        root = QHBoxLayout()
        root.addWidget(self.board_widget, stretch=3)
        root.addWidget(left_box, stretch=1)
        root.addWidget(right_box, stretch=2)
        central = QWidget()
        central.setLayout(root)
        self.setCentralWidget(central)
        self._refresh()

    # --- cykl życia silnika ---------------------------------------------
    async def start_engine(self) -> None:
        session = EngineSession(STOCKFISH_MAIN, {"Threads": 2, "Hash": 256})
        await session.__aenter__()
        self._session = session
        self.setWindowTitle(f"Opening Analyzer, {session.name}")
        self._restart_analysis()

    async def shutdown(self) -> None:
        self._generation += 1
        await self._stop_analysis()
        if self._session is not None:
            await self._session.__aexit__(None, None, None)
            self._session = None

    # --- analiza ---------------------------------------------------------
    def _restart_analysis(self) -> None:
        if self._session is None:
            return
        asyncio.ensure_future(self._analyse_current())

    async def _stop_analysis(self) -> None:
        task, self._task = self._task, None
        if task is not None and not task.done():
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task

    async def _analyse_current(self) -> None:
        self._generation += 1
        gen = self._generation
        await self._stop_analysis()
        if gen != self._generation:  # w międzyczasie przyszło nowsze żądanie
            return
        board = self._board.copy()
        if not self.live.isChecked():
            self.panel.reset("Analiza wyłączona")
            return
        if board.is_game_over():
            self.panel.reset("Koniec partii")
            return
        self.panel.reset("Uruchamianie...")
        self._decomp_result = None
        self._last_score_cp = None
        self._decomp_generation += 1
        asyncio.ensure_future(self._decompose_current(board, self._decomp_generation))

        def on_snapshot(snap: DepthSnapshot) -> None:
            if gen == self._generation:
                self._last_score_cp = snap.score_cp
                self.panel.add_snapshot(snap, board)

        self._task = asyncio.ensure_future(self._run(board, gen, on_snapshot))

    async def _decompose_current(self, board: chess.Board, gen: int) -> None:
        self.decomp_panel.clear("Liczenie...")
        try:
            ev = await self._classic.evaluate(board)
        except (RuntimeError, OSError) as exc:
            if gen == self._decomp_generation:
                self.decomp_panel.clear(f"Brak dekompozycji: {exc}")
            return
        if gen != self._decomp_generation:
            return
        self._decomp_result = decompose(ev, board)
        self.decomp_panel.show_decomposition(self._decomp_result, self._last_score_cp)

    async def _run(self, board: chess.Board, gen: int, on_snapshot) -> None:  # type: ignore[no-untyped-def]
        assert self._session is not None
        snaps = await self._session.analyse_depths(board, self.depth.value(), on_snapshot)
        if gen == self._generation:
            self.panel.show_convergence(
                score_convergence_depth(snaps, 10), best_move_convergence_depth(snaps)
            )
            result = getattr(self, "_decomp_result", None)
            if result is not None:
                self.decomp_panel.show_decomposition(result, self._last_score_cp)

    def _start_tree(self, depth: int, breadth: int, plies: int) -> None:
        if self._session is None:
            self.tree_panel.set_status("Silnik jeszcze się nie uruchomił")
            return
        self._tree_task = asyncio.ensure_future(self._run_tree(depth, breadth, plies))

    def _cancel_tree(self) -> None:
        if self._tree_task is not None and not self._tree_task.done():
            self._tree_task.cancel()

    async def _run_tree(self, depth: int, breadth: int, plies: int) -> None:
        assert self._session is not None
        # jeden silnik obsługuje jedną analizę naraz, więc wyłączamy analizę na żywo
        self.live.setChecked(False)
        await self._stop_analysis()
        root = Node(board=self._board.copy())
        self.tree_panel.begin(root, breadth, plies)
        try:
            await build_tree(
                self._session, root.board, depth=depth, breadth=breadth,
                max_plies=plies, on_node=self.tree_panel.add_node, root=root,
            )
        except asyncio.CancelledError:
            pass  # anulowanie: zostaje częściowe drzewo
        except Exception as exc:
            self.tree_panel.set_status(f"Błąd budowy drzewa: {exc}")
        finally:
            self.tree_panel.finish()

    # --- zdarzenia -------------------------------------------------------
    def _on_move(self, move: chess.Move) -> None:
        self._board.push(move)
        self._refresh()

    def _undo(self) -> None:
        if self._board.move_stack:
            self._board.pop()
            self._refresh()

    def _reset(self) -> None:
        self._set_board(chess.Board())

    def _load_fen(self) -> None:
        try:
            board = parse_fen(self.fen_edit.text())
        except ValueError as exc:
            QMessageBox.warning(self, "Błędny FEN", str(exc))
            return
        self._set_board(board)

    def _set_board(self, board: chess.Board) -> None:
        self._board = board
        self.board_widget.set_board(board)
        self._refresh()

    def _open_review(self) -> None:
        cache = AnalysisCache(self._conn) if self._conn is not None else None
        dialog = ReviewDialog(
            session_getter=lambda: self._session,
            cache=cache,
            on_position=self._set_board,
            parent=self,
        )
        dialog.setModal(False)
        dialog.show()
        self._review_dialog = dialog  # żeby nie został zebrany przez GC

    # --- odświeżanie widoku ---------------------------------------------
    def _refresh(self) -> None:
        self.board_widget.update()
        self._refresh_moves()
        self._refresh_status()
        self._refresh_opening()
        self._restart_analysis()

    def _refresh_moves(self) -> None:
        tmp = self._board.root()
        lines: list[str] = []
        for i, move in enumerate(self._board.move_stack):
            san = tmp.san(move)
            number = tmp.fullmove_number
            if tmp.turn == chess.WHITE:
                lines.append(f"{number}. {san}")
            elif i == 0:
                lines.append(f"{number}... {san}")
            else:
                lines[-1] += f"  {san}"
            tmp.push(move)
        self.moves.clear()
        self.moves.addItems(lines)
        self.moves.scrollToBottom()

    def _refresh_status(self) -> None:
        b = self._board
        if b.is_checkmate():
            text = "Mat. " + ("Czarne" if b.turn == chess.WHITE else "Białe") + " wygrywają"
        elif b.is_game_over():
            text = f"Koniec partii ({b.result()})"
        else:
            text = "Ruch: " + ("białe" if b.turn == chess.WHITE else "czarne")
            if b.is_check():
                text += " (szach)"
        self.status.setText(text)

    def _refresh_opening(self) -> None:
        if self._conn is None or self._board.root().fen() != chess.STARTING_FEN:
            self.opening.setText("Otwarcie: -")
            return
        match = identify(self._conn, self._board.move_stack)
        self.opening.setText(
            f"Otwarcie: {match.eco} {match.name}" if match else "Otwarcie: poza bazą"
        )