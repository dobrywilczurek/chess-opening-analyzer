from __future__ import annotations

import pyqtgraph as pg
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from opening_analyzer.evaluation.decompose import Decomposition

LABELS = {
    "material": "Materiał",
    "activity": "Aktywność",
    "king_safety": "Bezp. króla",
    "structure": "Struktura",
    "other": "Inne (Winnable)",
}
COLORS = {True: "#2da44e", False: "#cf222e"}  # plus dla białych / plus dla czarnych


class DecompositionPanel(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.title = QLabel("Dekompozycja oceny (Stockfish 15.1, klasyczna)")
        self.info = QLabel("")
        self.info.setWordWrap(True)

        self.plot = pg.PlotWidget()
        self.plot.setBackground("w")
        self.plot.setMinimumHeight(170)
        self.plot.setLabel("bottom", "cp (dodatnie = korzyść białych)")
        self.plot.showGrid(x=True, y=False, alpha=0.3)
        self.plot.addLine(x=0, pen=pg.mkPen("#666", width=1))
        self.plot.invertY(True)
        self.plot.setMouseEnabled(False, False)
        self._bars: pg.BarGraphItem | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        for w in (self.title, self.plot, self.info):
            layout.addWidget(w)

    def clear(self, text: str = "") -> None:
        if self._bars is not None:
            self.plot.removeItem(self._bars)
            self._bars = None
        self.info.setText(text)

    def show_decomposition(self, dec: Decomposition, reference_cp: int | None) -> None:
        self.clear()
        names = list(dec.groups)
        values = [dec.groups[n] for n in names]
        self._bars = pg.BarGraphItem(
            x0=[0] * len(values),
            x1=values,
            y=list(range(len(values))),
            height=0.6,
            brushes=[COLORS[v >= 0] for v in values],
        )
        self.plot.addItem(self._bars)
        axis = self.plot.getAxis("left")
        axis.setTicks([[(i, LABELS[n]) for i, n in enumerate(names)]])

        text = f"Suma składowych: {dec.explained_cp:+.0f} cp"
        if dec.classical_cp is not None:
            text += f", ocena klasyczna 15.1: {dec.classical_cp:+.0f} cp"
        if reference_cp is not None:
            text += (
                f"\nOcena Stockfisha 17.1: {reference_cp:+d} cp, "
                f"niewyjaśnione: {dec.unexplained_vs(reference_cp):+.0f} cp"
            )
        self.info.setText(text)