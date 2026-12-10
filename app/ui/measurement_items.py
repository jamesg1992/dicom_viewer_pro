"""Oggetti grafici (QGraphicsItem) per misure e annotazioni gia' inserite: estremi e
intera forma trascinabili col mouse, senza dover cancellare e ridisegnare da zero."""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPen
from PySide6.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsLineItem,
    QGraphicsRectItem,
    QGraphicsSimpleTextItem,
)

HANDLE_SIZE = 7


def _pen_for(color: str) -> QPen:
    pen = QPen(QColor(color))
    pen.setWidthF(0)
    pen.setCosmetic(True)
    return pen


class MeasurementHandleItem(QGraphicsEllipseItem):
    """Pallino su un estremo di una misura: trascinalo per ridimensionarla. Resta di
    dimensione fissa a schermo qualunque sia lo zoom (ItemIgnoresTransformations)."""

    def __init__(self, color: str, on_move: Callable[[QPointF], None]) -> None:
        super().__init__(-HANDLE_SIZE / 2, -HANDLE_SIZE / 2, HANDLE_SIZE, HANDLE_SIZE)
        self._on_move = on_move
        self.setPen(_pen_for(color))
        self.setBrush(QColor(color))
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges, True)
        self.setZValue(20)
        self.setCursor(Qt.CursorShape.CrossCursor)

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            self._on_move(self.pos())
        return super().itemChange(change, value)


class DistanceMeasurementItem(QGraphicsLineItem):
    """Segmento di misura distanza: trascina un estremo per ridimensionare, il corpo
    della linea per spostare l'intera misura."""

    def __init__(
        self, p1: QPointF, p2: QPointF, color: str,
        formatter: Callable[[QPointF, QPointF], str],
        on_change: Callable[[str, list], None] | None,
    ) -> None:
        super().__init__()
        self._formatter = formatter
        self._on_change = on_change
        self._drag_start: QPointF | None = None
        self.setPen(_pen_for(color))
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setZValue(10)
        self.setCursor(Qt.CursorShape.SizeAllCursor)
        self.label = QGraphicsSimpleTextItem()
        self.label.setBrush(QColor(color))
        self.label.setZValue(15)
        self.handle1 = MeasurementHandleItem(color, self._moved_handle1)
        self.handle2 = MeasurementHandleItem(color, self._moved_handle2)
        self.set_points(p1, p2)

    def all_items(self) -> list:
        return [self, self.label, self.handle1, self.handle2]

    def set_points(self, p1: QPointF, p2: QPointF) -> None:
        self.setLine(p1.x(), p1.y(), p2.x(), p2.y())
        self.handle1.setPos(p1)
        self.handle2.setPos(p2)
        self._update_label(p1, p2)

    def _update_label(self, p1: QPointF, p2: QPointF) -> None:
        text = self._formatter(p1, p2)
        self.label.setText(text)
        mid = (p1 + p2) / 2
        self.label.setPos(mid.x() + 6, mid.y() - 16)
        if self._on_change:
            self._on_change(text, [(p1.x(), p1.y()), (p2.x(), p2.y())])

    def _moved_handle1(self, new_pos: QPointF) -> None:
        p2 = self.line().p2()
        self.setLine(new_pos.x(), new_pos.y(), p2.x(), p2.y())
        self._update_label(new_pos, p2)

    def _moved_handle2(self, new_pos: QPointF) -> None:
        p1 = self.line().p1()
        self.setLine(p1.x(), p1.y(), new_pos.x(), new_pos.y())
        self._update_label(p1, new_pos)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start = event.scenePos()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_start is not None:
            delta = event.scenePos() - self._drag_start
            self._drag_start = event.scenePos()
            p1, p2 = self.line().p1() + delta, self.line().p2() + delta
            self.set_points(p1, p2)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_start = None
        super().mouseReleaseEvent(event)


class AreaMeasurementItem(QGraphicsRectItem):
    """Rettangolo di misura area: trascina un angolo per ridimensionare, il corpo del
    rettangolo per spostare l'intera misura."""

    def __init__(
        self, p1: QPointF, p2: QPointF, color: str,
        formatter: Callable[[QRectF], str],
        on_change: Callable[[str, list], None] | None,
    ) -> None:
        super().__init__()
        self._formatter = formatter
        self._on_change = on_change
        self._drag_start: QPointF | None = None
        self._p1 = p1
        self._p2 = p2
        self.setPen(_pen_for(color))
        self.setBrush(Qt.BrushStyle.NoBrush)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setZValue(10)
        self.setCursor(Qt.CursorShape.SizeAllCursor)
        self.label = QGraphicsSimpleTextItem()
        self.label.setBrush(QColor(color))
        self.label.setZValue(15)
        self.handle1 = MeasurementHandleItem(color, self._moved_handle1)
        self.handle2 = MeasurementHandleItem(color, self._moved_handle2)
        self.set_points(p1, p2)

    def all_items(self) -> list:
        return [self, self.label, self.handle1, self.handle2]

    def set_points(self, p1: QPointF, p2: QPointF) -> None:
        self._p1, self._p2 = p1, p2
        rect = QRectF(p1, p2).normalized()
        self.setRect(rect)
        self.handle1.setPos(p1)
        self.handle2.setPos(p2)
        text = self._formatter(rect)
        self.label.setText(text)
        self.label.setPos(rect.center().x() - 20, rect.center().y() - 8)
        if self._on_change:
            self._on_change(text, [(p1.x(), p1.y()), (p2.x(), p2.y())])

    def _moved_handle1(self, new_pos: QPointF) -> None:
        self.set_points(new_pos, self._p2)

    def _moved_handle2(self, new_pos: QPointF) -> None:
        self.set_points(self._p1, new_pos)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start = event.scenePos()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_start is not None:
            delta = event.scenePos() - self._drag_start
            self._drag_start = event.scenePos()
            self.set_points(self._p1 + delta, self._p2 + delta)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_start = None
        super().mouseReleaseEvent(event)


class AnnotationMarkerItem(QGraphicsEllipseItem):
    """Pallino di un'annotazione: trascinalo per spostarla."""

    def __init__(self, pos: QPointF, color: str, on_move: Callable[[QPointF], None]) -> None:
        super().__init__(-4, -4, 8, 8)
        self.setPos(pos)
        self.setPen(_pen_for(color))
        self.setBrush(QColor(color))
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges, True)
        self.setZValue(10)
        self.setCursor(Qt.CursorShape.SizeAllCursor)
        self._on_move = on_move

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged and self._on_move:
            self._on_move(self.pos())
        return super().itemChange(change, value)


class AnnotationLabelItem(QGraphicsSimpleTextItem):
    """Testo di un'annotazione: trascinalo per spostarlo, doppio clic per modificarlo."""

    def __init__(
        self, text: str, pos: QPointF, color: str,
        on_move: Callable[[QPointF], None] | None,
        on_edit: Callable[[], None] | None,
    ) -> None:
        super().__init__(text)
        self.setPos(pos)
        self.setBrush(QColor(color))
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges, True)
        self.setZValue(15)
        self.setCursor(Qt.CursorShape.SizeAllCursor)
        self._on_move = on_move
        self._on_edit = on_edit

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged and self._on_move:
            self._on_move(self.pos())
        return super().itemChange(change, value)

    def mouseDoubleClickEvent(self, event) -> None:
        if self._on_edit:
            self._on_edit()
        super().mouseDoubleClickEvent(event)
