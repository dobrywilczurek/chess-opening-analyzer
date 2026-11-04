from __future__ import annotations

import chess
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from opening_analyzer.analysis.critical import find_critical_moves
from opening_analyzer.analysis.tree import Node
from opening_analyzer.ui.analysis_panel import format_score

CRITICAL_BG = QColor("#ffc9c9")


def move_label(node: Node) -> str:
    """'3. Nf3' lub '3... Nc6'; numer liczony z pozycji przed ruchem (działa też dla FEN)."""
    parent = node.parent
    if parent is None or node.san is None:
        return ""
    number = parent.board.fullmove_number
    return f"{number}. {node.san}" if parent.board.turn == chess.WHITE else f"{number}... {node.san}"


class TreePanel(QWidget):
    build_requested = Signal(int, int, int)  # głębokość, ruchów na węzeł, półruchów
    cancel_requested = Signal()
    position_selected = Signal(object)  # chess.Board

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._root: Node | None = None
        self._items: dict[int, QTreeWidgetItem] = {}
        self._count = 0
        self._expected = 0
        self._building = False

        self.depth = self._spin(8, 30, 14, "głębokość ")
        self.breadth = self._spin(2, 5, 3, "ruchów ")
        self.plies = self._spin(1, 6, 3, "półruchów ")
        self.threshold = self._spin(10, 300, 50, "próg ", " cp")
        self.threshold.setSingleStep(10)
        self.threshold.valueChanged.connect(self._mark_critical)

        self.build_btn = QPushButton("Buduj drzewo")
        self.build_btn.clicked.connect(self._on_build_clicked)
        self.status = QLabel("")
        self.status.setWordWrap(True)

        self.tree = QTreeWidget()
        self.tree.setColumnCount(3)
        self.tree.setHeaderLabels(["Ruch", "Ocena", "Strata"])
        self.tree.itemClicked.connect(self._on_item_clicked)

        row1 = QHBoxLayout()
        for w in (self.depth, self.breadth, self.plies):
            row1.addWidget(w)
        row2 = QHBoxLayout()
        row2.addWidget(self.threshold)
        row2.addWidget(self.build_btn)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(row1)
        layout.addLayout(row2)
        layout.addWidget(self.tree, stretch=1)
        layout.addWidget(self.status)

    @staticmethod
    def _spin(lo: int, hi: int, value: int, prefix: str, suffix: str = "") -> QSpinBox:
        box = QSpinBox()
        box.setRange(lo, hi)
        box.setValue(value)
        box.setPrefix(prefix)
        box.setSuffix(suffix)
        return box

    # --- API dla okna głównego -------------------------------------------
    def begin(self, root: Node, breadth: int, plies: int) -> None:
        self.tree.clear()
        self._items.clear()
        self._root = root
        self._count = 0
        self._expected = sum(breadth**k for k in range(1, plies + 1))
        self._building = True
        self.build_btn.setText("Anuluj")
        self.status.setText(f"Budowanie: 0 / {self._expected} węzłów")

    def add_node(self, node: Node) -> None:
        parent_item = self._items.get(id(node.parent))
        item = QTreeWidgetItem(parent_item) if parent_item is not None else QTreeWidgetItem(self.tree)
        item.setText(0, move_label(node))
        item.setText(1, format_score(node.score_cp) if node.score_cp is not None else "-")
        item.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        item.setTextAlignment(2, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        item.setData(0, Qt.ItemDataRole.UserRole, node)
        self._items[id(node)] = item
        if parent_item is not None:
            parent_item.setExpanded(True)
        self._count += 1
        self.status.setText(f"Budowanie: {self._count} / {self._expected} węzłów")

    def finish(self) -> None:
        self._building = False
        self.build_btn.setText("Buduj drzewo")
        self.tree.expandAll()
        for col in range(3):
            self.tree.resizeColumnToContents(col)
        self._mark_critical()

    def set_status(self, text: str) -> None:
        self.status.setText(text)

    # --- wewnętrzne -------------------------------------------------------
    def _mark_critical(self) -> None:
        if self._root is None or self._building:
            return
        for item in self._items.values():
            item.setText(2, "")
            for col in range(3):
                item.setBackground(col, QBrush())
        critical = find_critical_moves(self._root, self.threshold.value())
        for cm in critical:
            item = self._items.get(id(cm.node))
            if item is None:
                continue
            item.setText(2, f"-{cm.loss_cp}")
            for col in range(3):
                item.setBackground(col, QBrush(CRITICAL_BG))
        self.status.setText(
            f"Gotowe: {self._count} węzłów, linii krytycznych: {len(critical)} "
            f"(strata ≥ {self.threshold.value()} cp)"
        )

    def _on_build_clicked(self) -> None:
        if self._building:
            self.cancel_requested.emit()
        else:
            self.build_requested.emit(self.depth.value(), self.breadth.value(), self.plies.value())

    def _on_item_clicked(self, item: QTreeWidgetItem, _col: int) -> None:
        node = item.data(0, Qt.ItemDataRole.UserRole)
        if node is not None:
            self.position_selected.emit(node.board.copy())