"""Decodifica pixel DICOM e windowing vettorizzato con numpy (rapido anche su immagini grandi)."""
from __future__ import annotations

import numpy as np
import pydicom
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap


def get_frame_array(ds: pydicom.Dataset, frame_index: int = 0) -> np.ndarray:
    """Ritorna il frame richiesto come array float64, con rescale slope/intercept applicati."""
    arr = ds.pixel_array
    if arr.ndim == 3 and ds.get("NumberOfFrames", 1) and int(ds.get("NumberOfFrames", 1)) > 1:
        frame_index = max(0, min(frame_index, arr.shape[0] - 1))
        arr = arr[frame_index]
    arr = arr.astype(np.float64)
    slope = float(ds.get("RescaleSlope", 1) or 1)
    intercept = float(ds.get("RescaleIntercept", 0) or 0)
    if slope != 1.0 or intercept != 0.0:
        arr = arr * slope + intercept
    return arr


def default_window(arr: np.ndarray, ds: pydicom.Dataset) -> tuple[float, float]:
    wc = ds.get("WindowCenter")
    ww = ds.get("WindowWidth")
    try:
        if wc is not None and ww is not None:
            if hasattr(wc, "__iter__") and not isinstance(wc, str):
                wc = wc[0]
            if hasattr(ww, "__iter__") and not isinstance(ww, str):
                ww = ww[0]
            wc, ww = float(wc), float(ww)
            if ww > 0:
                return wc, ww
    except Exception:
        pass
    lo, hi = float(arr.min()), float(arr.max())
    if hi <= lo:
        hi = lo + 1
    return (lo + hi) / 2.0, hi - lo


def apply_window(arr: np.ndarray, window_center: float, window_width: float) -> np.ndarray:
    """Windowing vettorizzato -> array uint8 pronto per il display."""
    window_width = max(float(window_width), 1.0)
    low = window_center - window_width / 2.0
    high = window_center + window_width / 2.0
    out = (arr - low) / (high - low) * 255.0
    np.clip(out, 0, 255, out=out)
    return out.astype(np.uint8)


def to_qimage(gray_u8: np.ndarray) -> QImage:
    """Array uint8 2D -> QImage (copia il buffer per evitare dangling pointer)."""
    gray_u8 = np.ascontiguousarray(gray_u8)
    h, w = gray_u8.shape
    qimg = QImage(gray_u8.data, w, h, w, QImage.Format.Format_Grayscale8)
    return qimg.copy()


def make_thumbnail_pixmap(gray_u8: np.ndarray, size: int = 128) -> QPixmap:
    qimg = to_qimage(gray_u8)
    pix = QPixmap.fromImage(qimg)
    return pix.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)


def render_instance_preview(ds: pydicom.Dataset, frame_index: int = 0, max_size: int = 128) -> QPixmap:
    arr = get_frame_array(ds, frame_index)
    wc, ww = default_window(arr, ds)
    u8 = apply_window(arr, wc, ww)
    return make_thumbnail_pixmap(u8, max_size)
