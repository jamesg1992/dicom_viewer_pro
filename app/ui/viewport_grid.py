"""Griglia di riquadri di visualizzazione (layout 1x1 / 1x2 / 2x2 ...)."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QGridLayout, QWidget

from app.core.settings import AppSettings
from app.core.workers import BackgroundJobs
from app.ui.viewer_widget import DEFAULT_MEASUREMENT_COLOR, Tool
from app.ui.viewport_widget import ViewportWidget


class ViewportGridWidget(QWidget):
    active_changed = Signal(object)  # ViewportWidget appena diventato attivo
    measurements_changed = Signal()

    def __init__(self, jobs: BackgroundJobs, settings: AppSettings, parent=None) -> None:
        super().__init__(parent)
        self._jobs = jobs
        self._settings = settings
        self._viewports: list[ViewportWidget] = []
        self._active: ViewportWidget | None = None
        self._measurement_color = DEFAULT_MEASUREMENT_COLOR

        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(4)

        self.set_layout_grid(1, 1)

    def set_layout_grid(self, rows: int, cols: int) -> None:
        for vp in self._viewports:
            self._grid.removeWidget(vp)
            vp.setParent(None)
            vp.deleteLater()
        self._viewports = []

        compact = rows * cols > 1
        for i in range(rows * cols):
            vp = ViewportWidget(self._jobs, self._settings)
            vp.activated.connect(self._on_viewport_activated)
            vp.measurements_changed.connect(self.measurements_changed)
            vp.set_compact(compact)
            vp.viewer.set_current_color(self._measurement_color)
            r, c = divmod(i, cols)
            self._grid.addWidget(vp, r, c)
            self._viewports.append(vp)

        self._active = self._viewports[0]
        self._active.set_active(True)
        self.active_changed.emit(self._active)

    def active(self) -> ViewportWidget | None:
        return self._active

    def all_viewports(self) -> list[ViewportWidget]:
        return list(self._viewports)

    def set_tool(self, tool: Tool) -> None:
        for vp in self._viewports:
            vp.set_tool(tool)

    def apply_settings(self) -> None:
        for vp in self._viewports:
            vp.apply_settings()

    def set_measurement_color(self, color: str) -> None:
        self._measurement_color = color
        for vp in self._viewports:
            vp.viewer.set_current_color(color)

    def measurement_color(self) -> str:
        return self._measurement_color

    def _on_viewport_activated(self, vp: ViewportWidget) -> None:
        if vp is self._active:
            return
        if self._active is not None:
            self._active.set_active(False)
        self._active = vp
        vp.set_active(True)
        self.active_changed.emit(vp)
