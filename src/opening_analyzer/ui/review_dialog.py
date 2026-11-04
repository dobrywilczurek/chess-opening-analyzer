from __future__ import annotations

import asyncio
from collections.abc import Callable

import chess
import chess.pgn
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from opening_analyzer.analysis.game_review import (
    MoveReview,
    average_loss,
    first_deviation,
    review_game,
)
from opening_analyzer.data.cache import AnalysisCache
from opening_analyzer.data.games import iter_pgn_file
from opening_analyzer.engine.session import EngineSession

VERDICT_COLORS = {
    "niedokładność": QColor("#fff3bf"),
    "błąd": QColor("#ffd8a8"),
    "poważny błąd": QColor("#ffc9c9"),
}
HEADERS = ["Ruch", "Przed", "Po", "Strata", "Werdykt", "Najlepszy"]


class ReviewDialog(QDialog):
    def __init__(
        self,
        session_getter: Callable[[], EngineSession | None],
        cache: AnalysisCache | None,
        on_position: Callable[[chess.Board], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Analiza debiutu z partii PGN")
        self.resize(720, 560)
        self._session_getter = session_getter
        self._cache = cache
        self._on_position = on_position
        self._games: list[chess.pgn.Game] = []
        self._reviews: list[MoveReview] = []
        self._start = chess.Board()
        self._task: asyncio.Future[None] | None = None

        open_btn = QPushButton("Wczytaj PGN...")
        open_btn.clicked.connect(self._open_file)
        self.depth = QSpinBox()
        self.depth.setRange(8, 30)
        self.depth.setValue(18)
        self.depth.setPrefix("głębokość ")
        self.plies = QSpinBox()
        self.plies.setRange(4, 60)
        self.plies.setValue(20)
        self.plies.setPrefix("półruchów ")
        self.run_btn = QPushButton("Analizuj")
        self.run_btn.clicked.connect(self._start_review)
        top = QHBoxLayout()
        for w in (open_btn, self.depth, self.plies, self.run_btn):
            top.addWidget(w)

        self.game_list = QListWidget()
        self.game_list.setMaximumHeight(110)
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.table = QTableWidget(0, len(HEADERS))
        self.table.setHorizontalHeaderLabels(HEADERS)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.cellClicked.connect(self._row_clicked)
        self.summary = QLabel("")
        self.summary.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.game_list)
        layout.addWidget(self.progress)
        layout.addWidget(self.table, stretch=1)
        layout.addWidget(self.summary)

    def _open_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Wybierz plik PGN", "", "PGN (*.pgn);;Wszystkie (*)")
        if not path:
            return
        from pathlib import Path

        self._games = []
        self.game_list.clear()
        for game in iter_pgn_file(Path(path)):
            self._games.append(game)
            h = game.headers
            self.game_list.addItem(
                f"{h.get('White', '?')} - {h.get('Black', '?')}  {h.get('Result', '*')}  {h.get('Date', '')}"
            )
            if len(self._games) >= 500:  # ochrona przed ogromnymi plikami
                break
        if self._games:
            self.game_list.setCurrentRow(0)

    def _start_review(self) -> None:
        row = self.game_list.currentRow()
        session = self._session_getter()
        if row < 0 or session is None:
            self.summary.setText("Wczytaj PGN, wybierz partię i poczekaj aż silnik się uruchomi.")
            return
        self.run_btn.setEnabled(False)
        self.progress.setVisible(True)
        self.progress.setValue(0)
        self._task = asyncio.ensure_future(self._run(session, self._games[row]))

    async def _run(self, session: EngineSession, game: chess.pgn.Game) -> None:
        def on_progress(done: int, total: int) -> None:
            self.progress.setMaximum(total)
            self.progress.setValue(done)

        try:
            self._reviews = await review_game(
                session, self._cache, game,
                depth=self.depth.value(), max_plies=self.plies.value(), on_progress=on_progress,
            )
            self._start = game.board()
            self._fill_table()
        except Exception as exc:  # błąd silnika nie może zawiesić okna
            self.summary.setText(f"Błąd analizy: {exc}")
        finally:
            self.run_btn.setEnabled(True)
            self.progress.setVisible(False)

    def _fill_table(self) -> None:
        self.table.setRowCount(len(self._reviews))
        for r, rev in enumerate(self._reviews):
            cells = [
                rev.label, f"{rev.eval_before:+d}", f"{rev.eval_after:+d}",
                str(rev.loss_cp), rev.verdict, rev.best_san or "-",
            ]
            color = VERDICT_COLORS.get(rev.verdict)
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if c in (1, 2, 3):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if color is not None:
                    item.setBackground(color)
                self.table.setItem(r, c, item)
        self.table.resizeColumnsToContents()

        dev = first_deviation(self._reviews)
        text = (
            f"Średnia strata na ruch: białe {average_loss(self._reviews, chess.WHITE):.0f} cp, "
            f"czarne {average_loss(self._reviews, chess.BLACK):.0f} cp.\n"
        )
        if dev is None:
            text += "Debiut bez niedokładności (próg 50 cp)."
        else:
            best = f", silnik proponował {dev.best_san}" if dev.best_san else ""
            text += f"Pierwsza niedokładność: {dev.label} (strata {dev.loss_cp} cp{best})."
        self.summary.setText(text)

    def _row_clicked(self, row: int, _col: int) -> None:
        board = self._start.copy()
        # pozycja PO klikniętym ruchu
        moves = list(self._start_game_moves())[: row + 1]
        for m in moves:
            board.push(m)
        self._on_position(board)

    def _start_game_moves(self) -> list[chess.Move]:
        board = self._start.copy()
        out: list[chess.Move] = []
        for rev in self._reviews:
            move = board.parse_san(rev.san)
            out.append(move)
            board.push(move)
        return out