"""Icone vettoriali disegnate a runtime (nessun asset esterno da distribuire)."""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

_ICON_COLORS = {"dark": "#dfe3ea", "light": "#363a42"}
_current_color = _ICON_COLORS["dark"]


def set_icon_color(theme: str) -> None:
    """Sceglie il colore delle icone in base al tema, cosi' restino visibili
    sia su toolbar scure che chiare (un colore fisso spariva nel tema chiaro)."""
    global _current_color
    _current_color = _ICON_COLORS.get(theme, _ICON_COLORS["dark"])


def _build(draw: Callable[[QPainter, float], None], size: int = 24) -> QIcon:
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    draw(painter, float(size))
    painter.end()
    return QIcon(pix)


def _pen(color: str | None = None, width: float = 1.6) -> QPen:
    pen = QPen(QColor(color or _current_color))
    pen.setWidthF(width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return pen


def app_icon() -> QIcon:
    """Icona dell'app (finestra/barra delle applicazioni): a differenza delle icone
    della toolbar, usa colori fissi (non quelli del tema), cosi' resta riconoscibile
    sia in una barra delle applicazioni chiara che scura."""
    icon = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        pix = QPixmap(size, size)
        pix.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        s = float(size)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#2b6cb0"))
        painter.drawRoundedRect(QRectF(s * 0.04, s * 0.04, s * 0.92, s * 0.92), s * 0.2, s * 0.2)
        pen = QPen(QColor("#f2f7ff"))
        pen.setWidthF(max(1.4, s * 0.045))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(QRectF(s * 0.22, s * 0.16, s * 0.56, s * 0.68), s * 0.06, s * 0.06)
        c = QPointF(s * 0.5, s * 0.5)
        painter.drawEllipse(c, s * 0.14, s * 0.14)
        painter.drawLine(QPointF(c.x(), s * 0.26), QPointF(c.x(), s * 0.36))
        painter.drawLine(QPointF(c.x(), s * 0.64), QPointF(c.x(), s * 0.74))
        painter.end()
        icon.addPixmap(pix)
    return icon


def color_swatch_icon(hex_color: str, size: int = 24) -> QIcon:
    def draw(p: QPainter, s: float) -> None:
        p.setPen(_pen(width=1.2))
        p.setBrush(QColor(hex_color))
        p.drawRoundedRect(QRectF(s * 0.18, s * 0.18, s * 0.64, s * 0.64), 4, 4)

    return _build(draw, size)


def open_file_icon() -> QIcon:
    def draw(p: QPainter, s: float) -> None:
        p.setPen(_pen())
        m = s * 0.2
        path = QPainterPath()
        path.moveTo(m, s * 0.12)
        path.lineTo(s - m - s * 0.18, s * 0.12)
        path.lineTo(s - m, s * 0.32)
        path.lineTo(s - m, s * 0.88)
        path.lineTo(m, s * 0.88)
        path.closeSubpath()
        p.drawPath(path)
        p.drawLine(QPointF(s * 0.32, s * 0.5), QPointF(s * 0.68, s * 0.5))
        p.drawLine(QPointF(s * 0.32, s * 0.65), QPointF(s * 0.68, s * 0.65))

    return _build(draw)


def open_folder_icon() -> QIcon:
    def draw(p: QPainter, s: float) -> None:
        p.setPen(_pen())
        path = QPainterPath()
        path.moveTo(s * 0.12, s * 0.3)
        path.lineTo(s * 0.4, s * 0.3)
        path.lineTo(s * 0.48, s * 0.4)
        path.lineTo(s * 0.88, s * 0.4)
        path.lineTo(s * 0.82, s * 0.82)
        path.lineTo(s * 0.18, s * 0.82)
        path.closeSubpath()
        p.drawPath(path)

    return _build(draw)


def open_archive_icon() -> QIcon:
    def draw(p: QPainter, s: float) -> None:
        p.setPen(_pen())
        p.drawRoundedRect(QRectF(s * 0.2, s * 0.14, s * 0.6, s * 0.72), 2, 2)
        p.drawLine(QPointF(s * 0.5, s * 0.14), QPointF(s * 0.5, s * 0.86))
        for i in range(3):
            y = s * (0.26 + i * 0.16)
            side = -1 if i % 2 == 0 else 1
            p.drawLine(QPointF(s * 0.5, y), QPointF(s * 0.5 + side * s * 0.08, y))

    return _build(draw)


def network_icon() -> QIcon:
    def draw(p: QPainter, s: float) -> None:
        p.setPen(_pen())
        p.drawEllipse(QRectF(s * 0.14, s * 0.14, s * 0.72, s * 0.72))
        p.drawLine(QPointF(s * 0.14, s * 0.5), QPointF(s * 0.86, s * 0.5))
        p.drawArc(QRectF(s * 0.32, s * 0.14, s * 0.36, s * 0.72), 0, 360 * 16)
        p.drawLine(QPointF(s * 0.5, s * 0.14), QPointF(s * 0.5, s * 0.86))

    return _build(draw)


def navigate_icon() -> QIcon:
    def draw(p: QPainter, s: float) -> None:
        p.setPen(_pen())
        c = s / 2
        arm = s * 0.32
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            tip = QPointF(c + dx * arm, c + dy * arm)
            p.drawLine(QPointF(c, c), tip)
            perp = QPointF(-dy, dx)
            head = s * 0.09
            p.drawLine(tip, QPointF(tip.x() - dx * head + perp.x() * head, tip.y() - dy * head + perp.y() * head))
            p.drawLine(tip, QPointF(tip.x() - dx * head - perp.x() * head, tip.y() - dy * head - perp.y() * head))

    return _build(draw)


def distance_icon() -> QIcon:
    def draw(p: QPainter, s: float) -> None:
        p.setPen(_pen())
        a = QPointF(s * 0.18, s * 0.82)
        b = QPointF(s * 0.82, s * 0.18)
        p.drawLine(a, b)
        for pt in (a, b):
            p.drawEllipse(pt, s * 0.045, s * 0.045)

    return _build(draw)


def area_icon() -> QIcon:
    def draw(p: QPainter, s: float) -> None:
        p.setPen(_pen())
        p.drawRect(QRectF(s * 0.18, s * 0.26, s * 0.64, s * 0.5))
        for x, y in ((0.18, 0.26), (0.82, 0.26), (0.18, 0.76), (0.82, 0.76)):
            p.drawEllipse(QPointF(s * x, s * y), s * 0.035, s * 0.035)

    return _build(draw)


def annotation_icon() -> QIcon:
    def draw(p: QPainter, s: float) -> None:
        p.setPen(_pen())
        path = QPainterPath()
        path.addRoundedRect(QRectF(s * 0.14, s * 0.16, s * 0.72, s * 0.5), 3, 3)
        p.drawPath(path)
        tail = QPainterPath()
        tail.moveTo(s * 0.3, s * 0.66)
        tail.lineTo(s * 0.3, s * 0.84)
        tail.lineTo(s * 0.46, s * 0.66)
        p.drawPath(tail)
        for i in range(3):
            y = s * (0.3 + i * 0.12)
            p.drawLine(QPointF(s * 0.26, y), QPointF(s * 0.74, y))

    return _build(draw)


def clear_icon() -> QIcon:
    def draw(p: QPainter, s: float) -> None:
        p.setPen(_pen())
        p.drawLine(QPointF(s * 0.22, s * 0.22), QPointF(s * 0.78, s * 0.78))
        p.drawLine(QPointF(s * 0.78, s * 0.22), QPointF(s * 0.22, s * 0.78))

    return _build(draw)


def export_icon() -> QIcon:
    def draw(p: QPainter, s: float) -> None:
        p.setPen(_pen())
        p.drawRect(QRectF(s * 0.2, s * 0.62, s * 0.6, s * 0.22))
        p.drawLine(QPointF(s * 0.5, s * 0.14), QPointF(s * 0.5, s * 0.58))
        p.drawLine(QPointF(s * 0.32, s * 0.38), QPointF(s * 0.5, s * 0.58))
        p.drawLine(QPointF(s * 0.68, s * 0.38), QPointF(s * 0.5, s * 0.58))

    return _build(draw)


def settings_icon() -> QIcon:
    def draw(p: QPainter, s: float) -> None:
        p.setPen(_pen())
        c = s / 2
        p.drawEllipse(QPointF(c, c), s * 0.16, s * 0.16)
        import math

        for i in range(8):
            ang = i * math.pi / 4
            inner = QPointF(c + math.cos(ang) * s * 0.26, c + math.sin(ang) * s * 0.26)
            outer = QPointF(c + math.cos(ang) * s * 0.38, c + math.sin(ang) * s * 0.38)
            p.drawLine(inner, outer)

    return _build(draw)


def help_icon() -> QIcon:
    def draw(p: QPainter, s: float) -> None:
        p.setPen(_pen())
        c = s / 2
        p.drawEllipse(QPointF(c, c), s * 0.38, s * 0.38)
        font = p.font()
        font.setPixelSize(int(s * 0.46))
        font.setBold(True)
        p.setFont(font)
        p.drawText(QRectF(0, 0, s, s * 0.94), Qt.AlignmentFlag.AlignCenter, "?")

    return _build(draw)


def _grid_icon(cols: int, rows: int) -> QIcon:
    def draw(p: QPainter, s: float) -> None:
        p.setPen(_pen(width=1.4))
        margin = s * 0.14
        gap = s * 0.08
        w = (s - 2 * margin - gap * (cols - 1)) / cols
        h = (s - 2 * margin - gap * (rows - 1)) / rows
        for r in range(rows):
            for c in range(cols):
                x = margin + c * (w + gap)
                y = margin + r * (h + gap)
                p.drawRoundedRect(QRectF(x, y, w, h), 1, 1)

    return _build(draw)


def layout_1x1_icon() -> QIcon:
    return _grid_icon(1, 1)


def layout_1x2_icon() -> QIcon:
    return _grid_icon(2, 1)


def layout_2x2_icon() -> QIcon:
    return _grid_icon(2, 2)


def bulk_export_icon() -> QIcon:
    def draw(p: QPainter, s: float) -> None:
        p.setPen(_pen())
        for i, dx in enumerate((-0.14, 0.14)):
            p.drawRect(QRectF(s * (0.3 + dx) - s * 0.12, s * 0.16, s * 0.24, s * 0.3))
        p.drawRect(QRectF(s * 0.2, s * 0.62, s * 0.6, s * 0.22))
        p.drawLine(QPointF(s * 0.5, s * 0.5), QPointF(s * 0.5, s * 0.58))
        p.drawLine(QPointF(s * 0.38, s * 0.5), QPointF(s * 0.5, s * 0.58))
        p.drawLine(QPointF(s * 0.62, s * 0.5), QPointF(s * 0.5, s * 0.58))

    return _build(draw)


def exit_icon() -> QIcon:
    def draw(p: QPainter, s: float) -> None:
        p.setPen(_pen())
        p.drawRect(QRectF(s * 0.2, s * 0.18, s * 0.32, s * 0.64))
        p.drawLine(QPointF(s * 0.42, s * 0.5), QPointF(s * 0.84, s * 0.5))
        p.drawLine(QPointF(s * 0.68, s * 0.34), QPointF(s * 0.84, s * 0.5))
        p.drawLine(QPointF(s * 0.68, s * 0.66), QPointF(s * 0.84, s * 0.5))

    return _build(draw)
