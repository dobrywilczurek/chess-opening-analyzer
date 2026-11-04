from __future__ import annotations

import chess
import pyqtgraph as pg
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from opening_analyzer.engine.models import DepthSnapshot
from opening_analyzer.engine.session import MATE_SCORE

PLOT_CLAMP_CP = 1000  # mat nie może rozciągać osi wykresu


def format_score(cp: int) -> str:
    """Ocena z perspektywy białych: '+0.34', '-1.20', 'mat dla białych'."""
    if abs(cp) >= MATE_SCORE - 1000:
        return "mat dla białych" if cp > 0 else "mat dla czarnych"
    return f"{cp / 100:+.2f}"


class AnalysisPanel(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.score_label = QLabel("-")
        font = QFont()
        font.setPointSize(22)
        font.setBold(True)
        self.score_label.setFont(font)

        self.info_label = QLabel("Silnik nie pracuje")
        self.pv_label = QLabel("")
        self.pv_label.setWordWrap(True)
        self.conv_label = QLabel("")
        self.conv_label.setWordWrap(True)

        self.plot = pg.PlotWidget()
        self.plot.setBackground("w")
        self.plot.setLabel("left", "ocena (cp, białe)")
        self.plot.setLabel("bottom", "głębokość")
        self.plot.showGrid(x=True, y=True, alpha=0.3)
        self.plot.addLine(y=0, pen=pg.mkPen("#999", width=1))
        self.plot.setMinimumHeight(180)
        self._curve = self.plot.plot(
            [], [], pen=pg.mkPen("#1f6feb", width=2), symbol="o", symbolSize=5,
            symbolBrush="#1f6feb",
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        for w in (self.score_label, self.info_label, self.pv_label, self.plot, self.conv_label):
            layout.addWidget(w)
        self._depths: list[int] = []
        self._scores: list[int] = []

    def reset(self, text: str = "Silnik nie pracuje") -> None:
        self._depths.clear()
        self._scores.clear()
        self._curve.setData([], [])
        self.score_label.setText("-")
        self.info_label.setText(text)
        self.pv_label.setText("")
        self.conv_label.setText("")

    def add_snapshot(self, snap: DepthSnapshot, board: chess.Board) -> None:
        """`board` to pozycja, którą silnik analizuje (potrzebna do zapisu SAN)."""
        self._depths.append(snap.depth)
        self._scores.append(max(-PLOT_CLAMP_CP, min(PLOT_CLAMP_CP, snap.score_cp)))
        self._curve.setData(self._depths, self._scores)

        self.score_label.setText(format_score(snap.score_cp))
        nodes = f", {snap.nodes / 1e6:.1f} Mw" if snap.nodes else ""
        self.info_label.setText(f"głębokość {snap.depth}{nodes}")
        self.pv_label.setText(board.variation_san(list(snap.pv[:8])))

    def show_convergence(self, score_depth: int | None, move_depth: int | None) -> None:
        self.info_label.setText(self.info_label.text() + "  (zakończono)")
        self.conv_label.setText(
            f"Zbieżność oceny (±10 cp): od głębokości {score_depth}\n"
            f"Stabilny pierwszy ruch: od głębokości {move_depth}"
        )