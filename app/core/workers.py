"""Thumbnail e decodifica frame eseguiti su un thread pool, risultati raccolti via coda.

Si usa una coda + QTimer invece di segnali cross-thread diretti da QRunnable: più
semplice da far convivere con PySide6 senza problemi di ownership tra i thread.
"""
from __future__ import annotations

import queue
import traceback
from dataclasses import dataclass
from typing import Any, Callable

from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, Signal

from app.core import image_processing
from app.core.dicom_loader import DicomInstance


@dataclass
class JobResult:
    kind: str  # "thumbnail" | "frame"
    key: str
    request_id: int
    payload: Any
    error: str | None = None


class _Job(QRunnable):
    def __init__(self, fn: Callable[[], JobResult], result_queue: "queue.Queue[JobResult]") -> None:
        super().__init__()
        self._fn = fn
        self._queue = result_queue

    def run(self) -> None:
        try:
            result = self._fn()
        except Exception as exc:  # pragma: no cover - defensive
            result = JobResult(kind="error", key="", request_id=-1, payload=None, error=f"{exc}\n{traceback.format_exc()}")
        self._queue.put(result)


class BackgroundJobs(QObject):
    """Coordina un QThreadPool; i risultati vengono pollati su thread UI con QTimer."""

    thumbnail_ready = Signal(str, object)  # key, QPixmap
    frame_ready = Signal(int, object, object, object)  # request_id, float array, wc, ww
    job_error = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._pool = QThreadPool.globalInstance()
        self._queue: "queue.Queue[JobResult]" = queue.Queue()
        self._timer = QTimer(self)
        self._timer.setInterval(30)
        self._timer.timeout.connect(self._drain)
        self._timer.start()
        self._latest_frame_request = 0

    def request_thumbnail(self, instance: DicomInstance, key: str, size: int = 128, frame_index: int = 0) -> None:
        # key e' la chiave della RIGA nella lista (series.key, o chiave di filmstrip
        # "series.key#frame"), non quella del singolo file DicomInstance: una serie
        # puo' avere una SeriesInstanceUID diversa dal path/entry del file.
        def task() -> JobResult:
            ds = instance.open_dataset(stop_before_pixels=False)
            pix = image_processing.render_instance_preview(ds, frame_index, size)
            return JobResult(kind="thumbnail", key=key, request_id=0, payload=pix)

        self._pool.start(_Job(task, self._queue))

    def request_frame(self, instance: DicomInstance, frame_index: int,
                       window_center: float | None, window_width: float | None) -> int:
        # request_id e' globale al coordinatore ma il filtro "e' ancora quello che
        # voglio?" spetta a chi ha chiamato (ogni viewport tiene il proprio ultimo
        # request_id): con piu' viewport in parallelo, scartare qui in base a un
        # solo "ultimo" condiviso perderebbe i risultati degli altri viewport.
        self._latest_frame_request += 1
        request_id = self._latest_frame_request

        def task() -> JobResult:
            # La parte lenta (lettura file + decodifica pixel) resta sul worker;
            # il windowing viene fatto sul thread UI perche' e' rapido e va rifatto
            # ad ogni drag del tasto destro senza round-trip al worker.
            ds = instance.open_dataset(stop_before_pixels=False)
            arr = image_processing.get_frame_array(ds, frame_index)
            wc, ww = window_center, window_width
            if wc is None or ww is None:
                wc, ww = image_processing.default_window(arr, ds)
            return JobResult(kind="frame", key=instance.key, request_id=request_id, payload=(arr, wc, ww))

        self._pool.start(_Job(task, self._queue))
        return request_id

    def _drain(self) -> None:
        drained = 0
        while drained < 50:
            try:
                result = self._queue.get_nowait()
            except queue.Empty:
                return
            drained += 1
            if result.kind == "thumbnail":
                self.thumbnail_ready.emit(result.key, result.payload)
            elif result.kind == "frame":
                arr, wc, ww = result.payload
                self.frame_ready.emit(result.request_id, arr, wc, ww)
            elif result.kind == "error":
                self.job_error.emit(result.error or "errore sconosciuto")
