"""Striscia di miniature per scegliere direttamente un'immagine della serie."""
from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QListView, QListWidget, QListWidgetItem, QVBoxLayout, QWidget

from app.core.settings import AppSettings
from app.core.workers import BackgroundJobs
from app.models.series import DicomSeries


class FilmstripWidget(QWidget):
    frame_selected = Signal(int)

    def __init__(self, jobs: BackgroundJobs, settings: AppSettings, parent=None) -> None:
        super().__init__(parent)
        self._jobs = jobs
        self._settings = settings
        self._series: DicomSeries | None = None
        self._key_to_row: dict[str, int] = {}

        size = settings.filmstrip_thumbnail_size
        self.list = QListWidget()
        self.list.setFlow(QListView.Flow.LeftToRight)
        self.list.setWrapping(False)
        self.list.setViewMode(QListView.ViewMode.IconMode)
        self.list.setIconSize(QSize(size, size))
        self.list.setResizeMode(QListView.ResizeMode.Adjust)
        self.list.setMovement(QListView.Movement.Static)
        self.list.setSpacing(3)
        self.list.setFixedHeight(size + 34)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.list.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.itemClicked.connect(self._on_item_clicked)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.list)

        jobs.thumbnail_ready.connect(self.set_thumbnail)

    def set_series(self, series: DicomSeries) -> None:
        self._series = series
        self._key_to_row.clear()
        self.list.clear()
        size = self._settings.filmstrip_thumbnail_size
        n = series.frame_count
        for i in range(n):
            item = QListWidgetItem(str(i + 1))
            item.setSizeHint(QSize(size + 12, size + 26))
            item.setTextAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom)
            self.list.addItem(item)
            instance, frame_index = series.instance_and_frame_for(i)
            key = f"{series.key}#{i}"
            self._key_to_row[key] = i
            self._jobs.request_thumbnail(instance, key, size, frame_index)

    def set_thumbnail(self, key: str, pixmap) -> None:
        row = self._key_to_row.get(key)
        if row is not None and row < self.list.count():
            self.list.item(row).setIcon(QIcon(pixmap))

    def set_current_index(self, index: int) -> None:
        self.list.blockSignals(True)
        self.list.setCurrentRow(index)
        self.list.blockSignals(False)
        item = self.list.item(index)
        if item is not None:
            self.list.scrollToItem(item)

    def _on_item_clicked(self, item: QListWidgetItem) -> None:
        self.frame_selected.emit(self.list.row(item))
