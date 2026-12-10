"""Visualizzatore immagine: pan (sinistro), zoom (rotella), windowing (destro), misure/annotazioni."""
from __future__ import annotations

import math
from enum import Enum

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPolygonF, QWheelEvent
from PySide6.QtWidgets import (
    QGraphicsLineItem,
    QGraphicsPixmapItem,
    QGraphicsPolygonItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsSimpleTextItem,
    QGraphicsView,
    QInputDialog,
    QLabel,
)

from app.core import image_processing
from app.core.i18n import tr
from app.models.measurement import Measurement
from app.ui.measurement_items import (
    AnnotationLabelItem,
    AnnotationMarkerItem,
    AreaMeasurementItem,
    DistanceMeasurementItem,
    MeasurementHandleItem,
)

_DRAGGABLE_ITEM_TYPES = (
    MeasurementHandleItem, DistanceMeasurementItem, AreaMeasurementItem,
    AnnotationMarkerItem, AnnotationLabelItem,
)


class Tool(Enum):
    NAVIGATE = "navigate"
    DISTANCE = "distance"
    AREA = "area"
    ANNOTATION = "annotation"


DEFAULT_MEASUREMENT_COLOR = "#ffdd00"


def _pen_for(color: str) -> QPen:
    pen = QPen(QColor(color))
    pen.setWidthF(0)
    pen.setCosmetic(True)
    return pen


class ImageViewer(QGraphicsView):
    window_changed = Signal(float, float)  # window_center, window_width
    measurement_made = Signal(str)  # testo descrittivo, per uso futuro (status bar ecc.)
    measurements_changed = Signal()  # una misura/annotazione e' stata aggiunta o rimossa
    context_menu_requested = Signal(object)  # QPoint in coordinate globali

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.setBackgroundBrush(QColor(20, 20, 20))
        self.setMouseTracking(True)

        self._pixmap_item: QGraphicsPixmapItem | None = None
        self._array: np.ndarray | None = None
        self._pixel_spacing: tuple[float, float] | None = None
        self._wc = 0.0
        self._ww = 1.0
        self._tool = Tool.NAVIGATE
        self._measurement_decimals = 1
        self._invert = False
        self._current_color = DEFAULT_MEASUREMENT_COLOR
        self._active_filter = None  # FilterPlugin | None
        self._active_filter_params: dict = {}

        self._measurements: list[Measurement] = []
        self._measurement_items: dict[str, list] = {}
        self._rt_items: list = []

        self._panning = False
        self._windowing = False
        self._last_pos: QPointF | None = None
        self._right_press_pos: QPointF | None = None
        self._measure_start: QPointF | None = None
        self._measure_item = None
        self._measure_text_item = None

        self.overlay_label = QLabel(self)
        self.overlay_label.setStyleSheet(
            "background: rgba(10, 10, 12, 160); color: #f0f2f5; padding: 4px 8px;"
            "border-radius: 4px; font-size: 11px;"
        )
        self.overlay_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.overlay_label.move(8, 8)
        self.overlay_label.hide()

        self.placeholder_label = QLabel(
            tr("Nessuna immagine") + "\n" + tr("Seleziona una serie dall'elenco a sinistra"), self
        )
        self.placeholder_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.placeholder_label.setStyleSheet("color: #5a6170; font-size: 12px;")
        self.placeholder_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.placeholder_label.show()

    # ------------------------------------------------------------------ data
    def set_tool(self, tool: Tool) -> None:
        self._tool = tool

    def set_measurement_decimals(self, decimals: int) -> None:
        self._measurement_decimals = decimals

    def set_smooth_zoom(self, enabled: bool) -> None:
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, enabled)

    def set_invert(self, enabled: bool) -> None:
        self._invert = enabled
        if self._array is not None:
            self._redraw(reset_view=False)

    def is_inverted(self) -> bool:
        return self._invert

    def set_active_filter(self, plugin, params: dict) -> None:
        self._active_filter = plugin
        self._active_filter_params = dict(params)
        if self._array is not None:
            self._redraw(reset_view=False)

    def clear_active_filter(self) -> None:
        self._active_filter = None
        self._active_filter_params = {}
        if self._array is not None:
            self._redraw(reset_view=False)

    def active_filter(self):
        return self._active_filter

    def active_filter_params(self) -> dict:
        return dict(self._active_filter_params)

    def fit_to_window(self) -> None:
        if self._array is not None:
            self._redraw(reset_view=True)

    def set_current_color(self, color: str) -> None:
        self._current_color = color

    def current_color(self) -> str:
        return self._current_color

    def set_overlay_text(self, text: str) -> None:
        if text:
            self.overlay_label.setText(text)
            self.overlay_label.adjustSize()
            self.overlay_label.show()
        else:
            self.overlay_label.hide()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.overlay_label.move(8, 8)
        self.placeholder_label.setGeometry(self.rect())

    def set_data(self, array: np.ndarray, window_center: float, window_width: float,
                 pixel_spacing: tuple[float, float] | None, reset_view: bool = True) -> None:
        self._array = array
        self._pixel_spacing = pixel_spacing
        self._wc, self._ww = window_center, window_width
        self.placeholder_label.hide()
        self._redraw(reset_view=reset_view)

    def set_window(self, window_center: float, window_width: float) -> None:
        self._wc, self._ww = window_center, max(window_width, 1.0)
        self._redraw(reset_view=False)
        self.window_changed.emit(self._wc, self._ww)

    def current_window(self) -> tuple[float, float]:
        return self._wc, self._ww

    def current_display_array(self) -> np.ndarray | None:
        if self._array is None:
            return None
        u8 = image_processing.apply_window(self._array, self._wc, self._ww)
        return 255 - u8 if self._invert else u8

    def render_flat_image(self, target_width: int | None = None) -> QImage:
        """Rende scena+misure/annotazioni in un'immagine piatta (per l'esportazione, cosi'
        le misure disegnate restano visibili nel file salvato). Di default alla risoluzione
        nativa dei pixel DICOM; se target_width e' indicato (es. per il PDF del referto,
        dove l'immagine viene allargata su tutta la pagina) la scena viene ridisegnata a
        quella risoluzione piu' alta invece di ingrandire dopo un'immagine piccola, cosi'
        misure e testo restano nitidi invece di apparire sgranati."""
        if self._pixmap_item is None:
            return QImage()
        # i pallini di trascinamento sono un aiuto per modificare la misura, non devono
        # comparire nell'immagine esportata: li nascondo solo per la durata del render.
        handles = [
            item for items in self._measurement_items.values() for item in items
            if isinstance(item, MeasurementHandleItem)
        ]
        for handle in handles:
            handle.setVisible(False)
        try:
            rect = self.scene().sceneRect()
            if target_width and rect.width() > 0 and target_width > rect.width():
                scale = target_width / rect.width()
                width = max(1, round(rect.width() * scale))
                height = max(1, round(rect.height() * scale))
            else:
                width = max(1, int(rect.width()))
                height = max(1, int(rect.height()))
            image = QImage(width, height, QImage.Format.Format_RGB32)
            image.fill(Qt.GlobalColor.black)
            painter = QPainter(image)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            self.scene().render(painter, QRectF(image.rect()), rect)
            painter.end()
        finally:
            for handle in handles:
                handle.setVisible(True)
        return image

    # ------------------------------------------------------------ measurements
    def measurements(self) -> list[Measurement]:
        return list(self._measurements)

    def clear_measurements(self) -> None:
        for items in self._measurement_items.values():
            for item in items:
                self.scene().removeItem(item)
        self._measurement_items.clear()
        self._measurements.clear()
        self.measurements_changed.emit()

    def remove_measurement(self, measurement_id: str) -> None:
        items = self._measurement_items.pop(measurement_id, None)
        if items:
            for item in items:
                self.scene().removeItem(item)
        self._measurements = [m for m in self._measurements if m.id != measurement_id]
        self.measurements_changed.emit()

    # ------------------------------------------------------------ strutture RT
    def set_rt_contours(self, contours: list[tuple[str, list[list[tuple[float, float]]], str]]) -> None:
        """Disegna i contorni delle strutture RT (ROI) per la slice corrente.
        contours: lista di (colore_hex, lista_di_poligoni, nome_roi); ogni poligono e'
        una lista di punti (x, y) gia' in coordinate pixel dell'immagine."""
        for item in self._rt_items:
            self.scene().removeItem(item)
        self._rt_items = []
        for color, polygons, name in contours:
            pen = QPen(QColor(color))
            pen.setWidthF(0)
            pen.setCosmetic(True)
            for points in polygons:
                if len(points) < 2:
                    continue
                polygon = QPolygonF([QPointF(x, y) for x, y in points])
                item = QGraphicsPolygonItem(polygon)
                item.setPen(pen)
                item.setBrush(Qt.BrushStyle.NoBrush)
                item.setToolTip(name)
                item.setZValue(5)
                self.scene().addItem(item)
                self._rt_items.append(item)

    # ---------------------------------------------------------------- render
    def _redraw(self, reset_view: bool) -> None:
        if self._array is None:
            return
        u8 = image_processing.apply_window(self._array, self._wc, self._ww)
        if self._invert:
            u8 = 255 - u8
        if self._active_filter is not None:
            try:
                filtered = self._active_filter.apply_fn(u8, **self._active_filter_params)
                u8 = np.clip(np.asarray(filtered), 0, 255).astype(np.uint8)
            except Exception:
                pass  # un plugin difettoso non deve bloccare la visualizzazione
        qimg = image_processing.to_qimage(u8)
        from PySide6.QtGui import QPixmap

        pix = QPixmap.fromImage(qimg)
        if self._pixmap_item is None:
            self._pixmap_item = self.scene().addPixmap(pix)
        else:
            self._pixmap_item.setPixmap(pix)
        self.scene().setSceneRect(QRectF(0, 0, pix.width(), pix.height()))
        if reset_view:
            self.resetTransform()
            self.fitInView(self.scene().sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    # ------------------------------------------------------------------ zoom
    def wheelEvent(self, event: QWheelEvent) -> None:
        if self._array is None:
            return
        factor = 1.25 if event.angleDelta().y() > 0 else 0.8
        self.scale(factor, factor)

    # --------------------------------------------------------------- mouse
    def mousePressEvent(self, event) -> None:
        if self._array is None:
            return super().mousePressEvent(event)
        if event.button() == Qt.MouseButton.LeftButton:
            item = self.itemAt(event.position().toPoint())
            if isinstance(item, _DRAGGABLE_ITEM_TYPES):
                # clic su una misura/annotazione gia' inserita: lascia che sia l'oggetto
                # sotto il cursore a gestire il trascinamento (sposta/ridimensiona),
                # qualunque sia lo strumento attivo - altrimenti con "Annotazione" o
                # "Distanza"/"Area" ancora selezionati il clic ne crea una nuova invece
                # di spostare quella esistente.
                super().mousePressEvent(event)
                return
            if self._tool == Tool.NAVIGATE:
                self._panning = True
                self._last_pos = event.position()
            elif self._tool == Tool.ANNOTATION:
                self._place_annotation(event.position())
            else:
                self._start_measurement(event.position())
            return
        if event.button() == Qt.MouseButton.RightButton:
            self._windowing = True
            self._last_pos = event.position()
            self._right_press_pos = event.position()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._panning and self._last_pos is not None:
            delta = event.position() - self._last_pos
            self._last_pos = event.position()
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - int(delta.x()))
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - int(delta.y()))
            return
        if self._windowing and self._last_pos is not None:
            delta = event.position() - self._last_pos
            self._last_pos = event.position()
            new_ww = max(self._ww + delta.x() * 2.0, 1.0)
            new_wc = self._wc - delta.y() * 2.0
            self.set_window(new_wc, new_ww)
            return
        if self._measure_start is not None:
            self._update_measurement(event.position())
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            was_panning = self._panning
            self._panning = False
            if self._measure_start is not None:
                self._finish_measurement()
                return
            if not was_panning:
                # non stavamo facendo pan: l'evento puo' essere per un oggetto che si
                # stava trascinando (misura/annotazione), lascialo terminare il drag
                super().mouseReleaseEvent(event)
            return
        if event.button() == Qt.MouseButton.RightButton:
            self._windowing = False
            # un click destro senza trascinamento apre il menu contestuale invece
            # di modificare la finestra (centro/ampiezza): il trascinamento resta
            # il modo per regolare luminosita'/contrasto.
            if self._right_press_pos is not None:
                moved = (event.position() - self._right_press_pos).manhattanLength()
                if moved < 4:
                    self.context_menu_requested.emit(event.globalPosition().toPoint())
            self._right_press_pos = None
            return
        super().mouseReleaseEvent(event)

    # ------------------------------------------------------------ callback di modifica
    def _on_measurement_changed(self, measurement_id: str, text: str, points: list) -> None:
        for m in self._measurements:
            if m.id == measurement_id:
                m.text = text
                m.points = points
                break
        self.measurements_changed.emit()

    def _on_annotation_marker_moved(self, measurement_id: str, pos: QPointF) -> None:
        for m in self._measurements:
            if m.id == measurement_id:
                m.points = [(pos.x(), pos.y())]
                break

    def _on_annotation_label_moved(self, measurement_id: str, pos: QPointF) -> None:
        for m in self._measurements:
            if m.id == measurement_id:
                m.label_pos = (pos.x(), pos.y())
                break

    def _edit_annotation_text(self, measurement_id: str) -> None:
        current_text = ""
        for m in self._measurements:
            if m.id == measurement_id:
                current_text = m.text
                break
        new_text, ok = QInputDialog.getText(
            self, tr("Modifica annotazione"), tr("Testo dell'annotazione:"), text=current_text
        )
        if not ok or not new_text.strip():
            return
        new_text = new_text.strip()
        for m in self._measurements:
            if m.id == measurement_id:
                m.text = new_text
                break
        for item in self._measurement_items.get(measurement_id, []):
            if isinstance(item, AnnotationLabelItem):
                item.setText(new_text)
                break
        self.measurements_changed.emit()

    # ------------------------------------------------------------ annotazioni
    def _place_annotation(self, view_pos: QPointF) -> None:
        text, ok = QInputDialog.getText(self, tr("Annotazione"), tr("Testo dell'annotazione:"))
        if not ok or not text.strip():
            return
        scene_pos = self.mapToScene(view_pos.toPoint())
        measurement = Measurement(
            kind="annotation",
            color=self._current_color,
            text=text.strip(),
            points=[(scene_pos.x(), scene_pos.y())],
        )
        self._measurements.append(measurement)
        label_pos = QPointF(scene_pos.x() + 8, scene_pos.y() - 10)
        measurement.label_pos = (label_pos.x(), label_pos.y())
        measurement_id = measurement.id
        marker = AnnotationMarkerItem(
            scene_pos, measurement.color,
            lambda pos: self._on_annotation_marker_moved(measurement_id, pos),
        )
        label = AnnotationLabelItem(
            measurement.text, label_pos, measurement.color,
            lambda pos: self._on_annotation_label_moved(measurement_id, pos),
            lambda: self._edit_annotation_text(measurement_id),
        )
        self.scene().addItem(marker)
        self.scene().addItem(label)
        self._measurement_items[measurement.id] = [marker, label]
        self.measurements_changed.emit()

    # ------------------------------------------------------------ measurements
    def _start_measurement(self, view_pos: QPointF) -> None:
        self._measure_start = self.mapToScene(view_pos.toPoint())
        pen = _pen_for(self._current_color)
        if self._tool == Tool.DISTANCE:
            self._measure_item = QGraphicsLineItem()
            self._measure_item.setPen(pen)
        else:
            self._measure_item = QGraphicsRectItem()
            self._measure_item.setPen(pen)
        self.scene().addItem(self._measure_item)
        self._measure_text_item = QGraphicsSimpleTextItem()
        self._measure_text_item.setBrush(QColor(self._current_color))
        self.scene().addItem(self._measure_text_item)

    def _update_measurement(self, view_pos: QPointF) -> None:
        if self._measure_start is None or self._measure_item is None:
            return
        current = self.mapToScene(view_pos.toPoint())
        if self._tool == Tool.DISTANCE:
            self._measure_item.setLine(self._measure_start.x(), self._measure_start.y(), current.x(), current.y())
            label = self._format_distance(self._measure_start, current)
            mid = (self._measure_start + current) / 2
        else:
            rect = QRectF(self._measure_start, current).normalized()
            self._measure_item.setRect(rect)
            label = self._format_area(rect)
            mid = rect.center()
        self._measure_text_item.setText(label)
        self._measure_text_item.setPos(mid)

    def _finish_measurement(self) -> None:
        text = self._measure_text_item.text() if self._measure_text_item else ""
        is_distance = self._tool == Tool.DISTANCE
        final_p1 = final_p2 = None
        if self._measure_item is not None and text:
            if is_distance:
                line = self._measure_item.line()
                final_p1, final_p2 = line.p1(), line.p2()
            else:
                rect = self._measure_item.rect()
                final_p1, final_p2 = rect.topLeft(), rect.bottomRight()
        # rimuove gli oggetti temporanei usati solo per l'anteprima durante il trascinamento
        if self._measure_item is not None:
            self.scene().removeItem(self._measure_item)
        if self._measure_text_item is not None:
            self.scene().removeItem(self._measure_text_item)
        if final_p1 is not None:
            kind = "distance" if is_distance else "area"
            measurement = Measurement(kind=kind, color=self._current_color)
            self._measurements.append(measurement)
            measurement_id = measurement.id
            on_change = lambda t, pts: self._on_measurement_changed(measurement_id, t, pts)
            if is_distance:
                item = DistanceMeasurementItem(final_p1, final_p2, self._current_color, self._format_distance, on_change)
            else:
                item = AreaMeasurementItem(final_p1, final_p2, self._current_color, self._format_area, on_change)
            for it in item.all_items():
                self.scene().addItem(it)
            self._measurement_items[measurement.id] = item.all_items()
            text = measurement.text
            self.measurements_changed.emit()
        self.measurement_made.emit(text)
        self._measure_start = None
        self._measure_item = None
        self._measure_text_item = None

    def _px_to_mm(self) -> tuple[float, float]:
        if self._pixel_spacing:
            return self._pixel_spacing[1], self._pixel_spacing[0]
        return 1.0, 1.0

    def _format_distance(self, p1: QPointF, p2: QPointF) -> str:
        sx, sy = self._px_to_mm()
        dx = (p2.x() - p1.x()) * sx
        dy = (p2.y() - p1.y()) * sy
        length = math.hypot(dx, dy)
        unit = "mm" if self._pixel_spacing else "px"
        return f"{length:.{self._measurement_decimals}f} {unit}"

    def _format_area(self, rect: QRectF) -> str:
        sx, sy = self._px_to_mm()
        w = rect.width() * sx
        h = rect.height() * sy
        area = abs(w * h)
        unit = "mm²" if self._pixel_spacing else "px²"
        return f"{area:.{self._measurement_decimals}f} {unit}"
