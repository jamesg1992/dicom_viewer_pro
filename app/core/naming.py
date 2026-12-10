"""Nomi di file/cartella suggeriti per le esportazioni, a partire dai dati del paziente."""
from __future__ import annotations

import re

from app.core.dicom_loader import DicomInstance


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*]', "_", name).strip(" .")
    return cleaned or "file"


def suggest_basename(instance: DicomInstance, frame_index: int | None = None) -> str:
    parts = [instance.patient_name or instance.patient_id or "paziente"]
    if instance.study_date:
        parts.append(instance.study_date)
    if instance.series_description:
        parts.append(instance.series_description)
    if frame_index is not None:
        parts.append(f"img{frame_index + 1:03d}")
    return sanitize_filename("_".join(p.replace(" ", "") for p in parts if p))
