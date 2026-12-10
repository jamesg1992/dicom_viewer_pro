"""Genera assets/app_icon.ico dallo stesso disegno usato per l'icona a runtime
(app.ui.icons.app_icon), cosi' l'eseguibile e l'installer mostrano la stessa icona
della finestra."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QApplication

_SIZES = (16, 24, 32, 48, 64, 128, 256)


def _draw(size: int) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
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
    return image


def main() -> None:
    app = QApplication([])
    out_dir = os.path.join(os.path.dirname(__file__), "..", "assets")
    os.makedirs(out_dir, exist_ok=True)

    from PIL import Image

    pil_images = []
    for size in _SIZES:
        qimage = _draw(size)
        tmp_png = os.path.join(out_dir, f"_icon_{size}.png")
        qimage.save(tmp_png, "PNG")
        pil_images.append(Image.open(tmp_png).convert("RGBA"))

    ico_path = os.path.join(out_dir, "app_icon.ico")
    pil_images[-1].save(
        ico_path,
        format="ICO",
        sizes=[(s, s) for s in _SIZES],
        append_images=pil_images[:-1],
    )

    for size in _SIZES:
        os.remove(os.path.join(out_dir, f"_icon_{size}.png"))

    print(f"Icona creata: {ico_path}")


if __name__ == "__main__":
    main()
