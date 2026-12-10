"""Esportazione massiva in JPG di tutte le immagini di una o piu' serie, in background."""
from __future__ import annotations

import os

from PySide6.QtCore import QThread, Signal

from app.core import exporters, image_processing
from app.core.naming import sanitize_filename as sanitize_folder_name
from app.models.series import DicomSeries


class BulkExportThread(QThread):
    progress = Signal(int, int)
    finished_export = Signal(int, str)  # numero immagini esportate, cartella di destinazione
    item_error = Signal(str)

    def __init__(self, series: DicomSeries, dest_dir: str, parent=None) -> None:
        super().__init__(parent)
        self._series = series
        self._dest_dir = dest_dir
        self._stop_requested = False

    def stop(self) -> None:
        self._stop_requested = True

    def run(self) -> None:
        n = self._series.frame_count
        exported = 0
        for i in range(n):
            if self._stop_requested:
                break
            instance, frame_index = self._series.instance_and_frame_for(i)
            try:
                ds = instance.open_dataset(stop_before_pixels=False)
                arr = image_processing.get_frame_array(ds, frame_index)
                wc, ww = image_processing.default_window(arr, ds)
                u8 = image_processing.apply_window(arr, wc, ww)
                dest_path = os.path.join(self._dest_dir, f"{i + 1:04d}.jpg")
                exporters.export_jpg(u8, dest_path)
                exported += 1
            except Exception as exc:  # pragma: no cover - difensivo, un file non valido non deve fermare gli altri
                self.item_error.emit(f"Immagine {i + 1}: {exc}")
            self.progress.emit(i + 1, n)
        self.finished_export.emit(exported, self._dest_dir)


class MultiSeriesBulkExportThread(QThread):
    """Esporta in JPG piu' serie insieme, una sottocartella per serie."""

    series_progress = Signal(int, int, int, int)  # indice_serie, totale_serie, immagine, totale_immagini
    item_error = Signal(str)
    finished_all = Signal(int, int, str)  # immagini esportate, serie esportate, cartella di destinazione

    def __init__(self, series_list: list[DicomSeries], dest_dir: str, parent=None) -> None:
        super().__init__(parent)
        self._series_list = series_list
        self._dest_dir = dest_dir
        self._stop_requested = False

    def stop(self) -> None:
        self._stop_requested = True

    def run(self) -> None:
        total_series = len(self._series_list)
        total_exported = 0
        for series_index, series in enumerate(self._series_list, start=1):
            if self._stop_requested:
                break
            inst = series.first
            folder_name = sanitize_folder_name(f"{inst.display_name} - {series.label}")
            series_dir = os.path.join(self._dest_dir, folder_name)
            os.makedirs(series_dir, exist_ok=True)

            n = series.frame_count
            for i in range(n):
                if self._stop_requested:
                    break
                instance, frame_index = series.instance_and_frame_for(i)
                try:
                    ds = instance.open_dataset(stop_before_pixels=False)
                    arr = image_processing.get_frame_array(ds, frame_index)
                    wc, ww = image_processing.default_window(arr, ds)
                    u8 = image_processing.apply_window(arr, wc, ww)
                    dest_path = os.path.join(series_dir, f"{i + 1:04d}.jpg")
                    exporters.export_jpg(u8, dest_path)
                    total_exported += 1
                except Exception as exc:  # pragma: no cover - difensivo
                    self.item_error.emit(f"{folder_name} - immagine {i + 1}: {exc}")
                self.series_progress.emit(series_index, total_series, i + 1, n)
        self.finished_all.emit(total_exported, total_series, self._dest_dir)
