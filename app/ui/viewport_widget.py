"""Un riquadro di visualizzazione: immagine + filmstrip + slider, attivabile con un click
(per i layout multi-immagine, lo studio/serie selezionato si carica nel riquadro attivo)."""
from __future__ import annotations

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSlider, QVBoxLayout, QWidget

from app.core import rtstruct
from app.core.settings import AppSettings
from app.core.workers import BackgroundJobs
from app.models.measurement import Measurement
from app.models.series import DicomSeries
from app.ui.filmstrip_widget import FilmstripWidget
from app.ui.viewer_widget import ImageViewer, Tool


class ViewportWidget(QFrame):
    activated = Signal(object)  # se stesso
    window_changed = Signal(float, float)
    series_changed = Signal(object)  # DicomSeries, quando questo riquadro diventa attivo o cambia serie
    context_menu_requested = Signal(object)  # QPoint globale, per il menu con tasto destro
    measurements_changed = Signal()

    def __init__(self, jobs: BackgroundJobs, settings: AppSettings, parent=None) -> None:
        super().__init__(parent)
        self._jobs = jobs
        self._settings = settings
        self._series: DicomSeries | None = None
        self._frame_index = 0
        self._pending_request_id = -1
        self._pending_reset_view = True
        self._active = False
        self._compact = False
        self._rt_rois: list[rtstruct.RTStructROI] = []

        self.viewer = ImageViewer()
        self.viewer.window_changed.connect(self.window_changed)
        self.viewer.context_menu_requested.connect(self.context_menu_requested)
        self.viewer.measurements_changed.connect(self.measurements_changed)
        self.viewer.set_measurement_decimals(settings.measurement_decimals)
        self.viewer.set_smooth_zoom(settings.smooth_zoom)
        self.viewer.set_invert(settings.invert_default)
        self.viewer.viewport().installEventFilter(self)

        self.filmstrip = FilmstripWidget(jobs, settings)
        self.filmstrip.frame_selected.connect(self._on_frame_chosen)
        self.filmstrip.setVisible(False)

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setEnabled(False)
        self.slider.valueChanged.connect(self._on_slider_changed)

        self.frame_label = QLabel("")
        self.frame_label.setMinimumWidth(72)
        self.frame_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.controls = QWidget()
        controls_layout = QVBoxLayout(self.controls)
        controls_layout.setContentsMargins(0, 2, 0, 0)
        controls_layout.setSpacing(3)
        controls_layout.addWidget(self.filmstrip)
        slider_row = QHBoxLayout()
        slider_row.setContentsMargins(4, 0, 4, 0)
        slider_row.setSpacing(6)
        slider_row.addWidget(self.slider, 1)
        slider_row.addWidget(self.frame_label)
        controls_layout.addLayout(slider_row)
        self.controls.setVisible(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(0)
        layout.addWidget(self.viewer, 1)
        layout.addWidget(self.controls)

        jobs.frame_ready.connect(self._on_frame_ready)
        self._apply_active_style()

    # ---------------------------------------------------------- activation
    def eventFilter(self, obj, event) -> bool:
        if event.type() == QEvent.Type.MouseButtonPress:
            self.activated.emit(self)
        return False

    def set_active(self, active: bool) -> None:
        self._active = active
        self._apply_active_style()

    def _apply_active_style(self) -> None:
        color = "#4da3ff" if self._active else "#2d3038"
        self.setStyleSheet(f"ViewportWidget {{ border: 2px solid {color}; border-radius: 4px; }}")

    # --------------------------------------------------------------- state
    @property
    def current_series(self) -> DicomSeries | None:
        return self._series

    @property
    def current_frame_index(self) -> int:
        return self._frame_index

    def set_tool(self, tool: Tool) -> None:
        self.viewer.set_tool(tool)

    def set_compact(self, compact: bool) -> None:
        # nei layout multi-riquadro la filmstrip occuperebbe troppo spazio utile:
        # resta disponibile solo a tutto schermo (1 immagine).
        self._compact = compact
        self._apply_filmstrip_visibility()

    def measurements(self) -> list[Measurement]:
        return self.viewer.measurements()

    def remove_measurement(self, measurement_id: str) -> None:
        self.viewer.remove_measurement(measurement_id)

    def apply_settings(self) -> None:
        self.viewer.set_measurement_decimals(self._settings.measurement_decimals)
        self.viewer.set_smooth_zoom(self._settings.smooth_zoom)

    def set_rt_rois(self, rois: list[rtstruct.RTStructROI]) -> None:
        """ROI visibili da sovrapporre (gia' filtrate per visibilita' da MainWindow)."""
        self._rt_rois = rois
        self._update_rt_overlay()

    def _update_rt_overlay(self) -> None:
        if self._series is None or not self._rt_rois:
            self.viewer.set_rt_contours([])
            return
        instance, _ = self._series.instance_and_frame_for(self._frame_index)
        sop_uid = instance.sop_instance_uid
        contours: list[tuple[str, list[list[tuple[float, float]]], str]] = []
        if sop_uid and instance.image_position_patient and instance.image_orientation_patient and instance.pixel_spacing:
            for roi in self._rt_rois:
                point_polys = roi.contours_by_sop.get(sop_uid)
                if not point_polys:
                    continue
                pixel_polys = []
                for poly in point_polys:
                    pixel_poly = rtstruct.patient_points_to_pixel(
                        poly, instance.image_position_patient, instance.image_orientation_patient, instance.pixel_spacing
                    )
                    if pixel_poly:
                        pixel_polys.append(pixel_poly)
                if pixel_polys:
                    contours.append((roi.color, pixel_polys, roi.name))
        self.viewer.set_rt_contours(contours)

    def _apply_filmstrip_visibility(self) -> None:
        n = self._series.frame_count if self._series is not None else 0
        show = (not self._compact) and (1 < n <= 40)
        self.filmstrip.setVisible(show)

    # ------------------------------------------------------------- loading
    def load_series(self, series: DicomSeries) -> None:
        self._series = series
        self._frame_index = 0
        n = series.frame_count
        self.controls.setVisible(True)
        self._apply_filmstrip_visibility()
        if self.filmstrip.isVisible():
            self.filmstrip.set_series(series)
            self.filmstrip.set_current_index(0)
        self.slider.setEnabled(n > 1)
        self.slider.blockSignals(True)
        self.slider.setMinimum(0)
        self.slider.setMaximum(max(0, n - 1))
        self.slider.setValue(0)
        self.slider.blockSignals(False)
        self._update_frame_label()
        self._load_current_frame(reset_view=True)
        self.series_changed.emit(series)

    def _on_slider_changed(self, value: int) -> None:
        if self._series is None:
            return
        self._frame_index = value
        if self.filmstrip.isVisible():
            self.filmstrip.set_current_index(value)
        self._update_frame_label()
        self._load_current_frame(reset_view=self._settings.refit_on_every_frame)

    def _on_frame_chosen(self, index: int) -> None:
        if self._series is None:
            return
        self._frame_index = index
        self.slider.blockSignals(True)
        self.slider.setValue(index)
        self.slider.blockSignals(False)
        self._update_frame_label()
        self._load_current_frame(reset_view=self._settings.refit_on_every_frame)

    def _update_frame_label(self) -> None:
        if self._series is None:
            return
        n = self._series.frame_count
        self.frame_label.setText(f"{self._frame_index + 1} / {n}")

    def _load_current_frame(self, reset_view: bool) -> None:
        if self._series is None:
            return
        instance, frame_index = self._series.instance_and_frame_for(self._frame_index)
        self._pending_reset_view = reset_view
        self._pending_request_id = self._jobs.request_frame(instance, frame_index, None, None)

    def _on_frame_ready(self, request_id: int, float_array, wc, ww) -> None:
        if request_id != self._pending_request_id or self._series is None:
            return
        instance, _ = self._series.instance_and_frame_for(self._frame_index)
        pixel_spacing = instance.pixel_spacing
        self.viewer.set_data(float_array, wc, ww, pixel_spacing, reset_view=self._pending_reset_view)
        self._update_rt_overlay()
        if self._settings.show_overlay:
            overlay = f"{instance.display_name}   {instance.modality}  {instance.study_date}"
            self.viewer.set_overlay_text(overlay)
        else:
            self.viewer.set_overlay_text("")
