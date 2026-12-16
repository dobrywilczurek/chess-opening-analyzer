from __future__ import annotations

import chess
import chess.svg
from PySide6.QtCore import QByteArray, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QCursor, QMouseEvent, QPainter, QPaintEvent, QFont
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QMenu, QSizePolicy, QWidget

LIGHT = QColor("#f0d9b5")
DARK = QColor("#b58863")
LAST_MOVE = QColor(205, 210, 106, 140)
SELECTED = QColor(20, 85, 30, 110)
TARGET = QColor(20, 85, 30, 90)
CHECK = QColor(220, 40, 40, 150)

PROMOTIONS = [
    ("Hetman", chess.QUEEN),
    ("Wieża", chess.ROOK),
    ("Goniec", chess.BISHOP),
    ("Skoczek", chess.KNIGHT),
]


class BoardWidget(QWidget):
    move_made = Signal(object)  # chess.Move, jeszcze NIEwykonany na planszy

    def __init__(self, board: chess.Board | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._board = board if board is not None else chess.Board()
        self._flipped = False
        self._interactive = True
        self._renderers: dict[str, QSvgRenderer] = {}
        self._drag_from: int | None = None
        self._drag_pos = QPointF()
        self._targets: set[int] = set()
        self.setMinimumSize(320, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_board(self, board: chess.Board) -> None:
        self._board = board
        self._cancel_drag()
        self.update()

    def set_flipped(self, flipped: bool) -> None:
        self._flipped = flipped
        self.update()

    @property
    def flipped(self) -> bool:
        return self._flipped

    def set_interactive(self, value: bool) -> None:
        self._interactive = value
        self._cancel_drag()

    # geometria
    def _geometry(self) -> tuple[float, float, float]:
        side = min(self.width(), self.height())
        return (self.width() - side) / 2, (self.height() - side) / 2, side / 8

    def square_at(self, pos: QPointF) -> int | None:
        ox, oy, cell = self._geometry()
        col = int((pos.x() - ox) // cell)
        row = int((pos.y() - oy) // cell)
        if not (0 <= col < 8 and 0 <= row < 8):
            return None
        file, rank = (7 - col, row) if self._flipped else (col, 7 - row)
        return chess.square(file, rank)

    def square_rect(self, square: int) -> QRectF:
        ox, oy, cell = self._geometry()
        file, rank = chess.square_file(square), chess.square_rank(square)
        col, row = (7 - file, rank) if self._flipped else (file, 7 - rank)
        return QRectF(ox + col * cell, oy + row * cell, cell, cell)

    # rysowanie
    def _renderer(self, piece: chess.Piece) -> QSvgRenderer:
        key = piece.symbol()
        if key not in self._renderers:
            svg = chess.svg.piece(piece)
            self._renderers[key] = QSvgRenderer(QByteArray(svg.encode("utf-8")))
        return self._renderers[key]

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        board = self._board

        for sq in chess.SQUARES:
            light = (chess.square_file(sq) + chess.square_rank(sq)) % 2 == 1
            p.fillRect(self.square_rect(sq), LIGHT if light else DARK)

        if board.move_stack:
            last = board.move_stack[-1]
            for sq in (last.from_square, last.to_square):
                p.fillRect(self.square_rect(sq), LAST_MOVE)
        if board.is_check():
            king = board.king(board.turn)
            if king is not None:
                p.fillRect(self.square_rect(king), CHECK)
        if self._drag_from is not None:
            p.fillRect(self.square_rect(self._drag_from), SELECTED)

        for sq in self._targets:
            rect = self.square_rect(sq)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(TARGET)
            if board.piece_at(sq) is None:
                r = rect.width() * 0.16
                p.drawEllipse(rect.center(), r, r)
            else:
                p.drawEllipse(rect.center(), rect.width() * 0.46, rect.width() * 0.46)

        self._draw_coordinates(p)

        for sq, piece in board.piece_map().items():
            if sq == self._drag_from:
                continue
            self._renderer(piece).render(p, self.square_rect(sq))

        if self._drag_from is not None:
            piece = board.piece_at(self._drag_from)
            if piece is not None:
                cell = self._geometry()[2]
                rect = QRectF(
                    self._drag_pos.x() - cell / 2, self._drag_pos.y() - cell / 2, cell, cell
                )
                self._renderer(piece).render(p, rect)
        p.end()

    def _draw_coordinates(self, p: QPainter) -> None:
        _, _, cell = self._geometry()
        font = QFont()
        font.setBold(True)
        font.setPixelSize(max(9, int(cell * 0.18)))
        p.setFont(font)
        pad = cell * 0.05

        bottom_rank = 7 if self._flipped else 0
        left_file = 7 if self._flipped else 0

        for file in range(8):  # litery
            sq = chess.square(file, bottom_rank)
            light = (file + bottom_rank) % 2 == 1
            p.setPen(DARK if light else LIGHT)  # kolor kontrastowy do pola
            rect = self.square_rect(sq).adjusted(pad, pad, -pad, -pad)
            p.drawText(
                rect,
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom,
                chess.FILE_NAMES[file],
            )

        for rank in range(8):  # cyfry
            sq = chess.square(left_file, rank)
            light = (left_file + rank) % 2 == 1
            p.setPen(DARK if light else LIGHT)
            rect = self.square_rect(sq).adjusted(pad, pad, -pad, -pad)
            p.drawText(
                rect,
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
                str(rank + 1),
            )

    # mysz
    def mousePressEvent(self, event: QMouseEvent) -> None:
        if not self._interactive or event.button() != Qt.MouseButton.LeftButton:
            return
        sq = self.square_at(event.position())
        if sq is None:
            return
        piece = self._board.piece_at(sq)
        if piece is None or piece.color != self._board.turn:
            return
        self._drag_from = sq
        self._drag_pos = event.position()
        self._targets = {m.to_square for m in self._board.legal_moves if m.from_square == sq}
        self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_from is not None:
            self._drag_pos = event.position()
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._drag_from is None:
            return
        src = self._drag_from
        dst = self.square_at(event.position())
        legal = dst is not None and dst in self._targets
        self._cancel_drag()
        if legal and dst is not None:
            move = self._build_move(src, dst)
            if move is not None:
                self.move_made.emit(move)

    def _cancel_drag(self) -> None:
        self._drag_from = None
        self._targets = set()
        self.update()

    def _build_move(self, src: int, dst: int) -> chess.Move | None:
        piece = self._board.piece_at(src)
        is_promotion = (
            piece is not None
            and piece.piece_type == chess.PAWN
            and chess.square_rank(dst) in (0, 7)
        )
        if not is_promotion:
            return chess.Move(src, dst)
        menu = QMenu(self)
        actions = {menu.addAction(name): ptype for name, ptype in PROMOTIONS}
        chosen = menu.exec(QCursor.pos())
        return chess.Move(src, dst, promotion=actions[chosen]) if chosen in actions else None