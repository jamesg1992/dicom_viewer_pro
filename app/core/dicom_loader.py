"""Scansione di file/cartelle/zip DICOM senza bloccare la UI."""
from __future__ import annotations

import io
import os
import zipfile
from dataclasses import dataclass, field

import pydicom
from pydicom.errors import InvalidDicomError
from PySide6.QtCore import QThread, Signal

from app.core.rtstruct import is_rtstruct, load_rtstruct


@dataclass
class DicomInstance:
    path: str
    patient_name: str = ""
    patient_id: str = ""
    study_date: str = ""
    study_time: str = ""
    study_description: str = ""
    study_instance_uid: str = ""
    series_description: str = ""
    series_instance_uid: str = ""
    series_number: str = ""
    instance_number: int = 0
    modality: str = ""
    sop_class_uid: str = ""
    rows: int = 0
    columns: int = 0
    number_of_frames: int = 1
    pixel_spacing: tuple[float, float] | None = None
    window_center: float | None = None
    window_width: float | None = None
    sop_instance_uid: str = ""
    image_position_patient: tuple[float, float, float] | None = None
    image_orientation_patient: tuple[float, float, float, float, float, float] | None = None
    zip_source: str | None = None
    zip_entry: str | None = None
    dicomweb_client: object | None = None  # DicomWebClient, se l'istanza viene da un server DICOMweb
    key: str = field(default="")

    def __post_init__(self) -> None:
        if not self.key:
            self.key = f"{self.zip_source}!{self.zip_entry}" if self.zip_source else self.path

    def open_dataset(self, stop_before_pixels: bool = False) -> pydicom.Dataset:
        if self.dicomweb_client is not None:
            # WADO-RS restituisce sempre l'istanza completa: non esiste un "solo header"
            # analogo a stop_before_pixels per un file locale.
            return self.dicomweb_client.fetch_instance(
                self.study_instance_uid, self.series_instance_uid, self.sop_instance_uid
            )
        if self.zip_source:
            with zipfile.ZipFile(self.zip_source) as zf:
                data = zf.read(self.zip_entry)
            return pydicom.dcmread(io.BytesIO(data), stop_before_pixels=stop_before_pixels, force=True)
        return pydicom.dcmread(self.path, stop_before_pixels=stop_before_pixels, force=True)

    @property
    def display_name(self) -> str:
        return self.patient_name or "(nome non disponibile)"


def _safe_float_pair(value) -> tuple[float, float] | None:
    try:
        if value is None:
            return None
        a, b = value[0], value[1]
        return float(a), float(b)
    except Exception:
        return None


def _safe_float(value) -> float | None:
    try:
        if value is None:
            return None
        if hasattr(value, "__iter__") and not isinstance(value, str):
            value = value[0]
        return float(value)
    except Exception:
        return None


def _safe_float_tuple(value, n: int) -> tuple | None:
    try:
        if value is None or len(value) != n:
            return None
        return tuple(float(v) for v in value)
    except Exception:
        return None


def _dataset_to_instance(ds: pydicom.Dataset, path: str, zip_source: str | None, zip_entry: str | None) -> DicomInstance:
    name = str(ds.get("PatientName", "")) if ds.get("PatientName") is not None else ""
    return DicomInstance(
        path=path,
        patient_name=name,
        patient_id=str(ds.get("PatientID", "")),
        study_date=str(ds.get("StudyDate", "")),
        study_time=str(ds.get("StudyTime", "")),
        study_description=str(ds.get("StudyDescription", "")),
        study_instance_uid=str(ds.get("StudyInstanceUID", "")),
        series_description=str(ds.get("SeriesDescription", "")),
        series_instance_uid=str(ds.get("SeriesInstanceUID", "")),
        series_number=str(ds.get("SeriesNumber", "")),
        instance_number=int(ds.get("InstanceNumber", 0) or 0),
        modality=str(ds.get("Modality", "")),
        sop_class_uid=str(ds.get("SOPClassUID", "")),
        rows=int(ds.get("Rows", 0) or 0),
        columns=int(ds.get("Columns", 0) or 0),
        number_of_frames=int(ds.get("NumberOfFrames", 1) or 1),
        pixel_spacing=_safe_float_pair(ds.get("PixelSpacing")),
        window_center=_safe_float(ds.get("WindowCenter")),
        window_width=_safe_float(ds.get("WindowWidth")),
        sop_instance_uid=str(ds.get("SOPInstanceUID", "")),
        image_position_patient=_safe_float_tuple(ds.get("ImagePositionPatient"), 3),
        image_orientation_patient=_safe_float_tuple(ds.get("ImageOrientationPatient"), 6),
        zip_source=zip_source,
        zip_entry=zip_entry,
    )


def _iter_candidate_files(paths: list[str]):
    """Produce (path, zip_source, zip_entry) tuples for every candidate file."""
    for p in paths:
        if os.path.isdir(p):
            for root, _dirs, files in os.walk(p):
                for f in files:
                    yield os.path.join(root, f), None, None
        elif p.lower().endswith(".zip") and os.path.isfile(p):
            try:
                with zipfile.ZipFile(p) as zf:
                    for entry in zf.namelist():
                        if not entry.endswith("/"):
                            yield p, p, entry
            except zipfile.BadZipFile:
                continue
        elif os.path.isfile(p):
            yield p, None, None


class ScanThread(QThread):
    """Scansiona file/cartelle/zip in background ed emette ogni istanza DICOM trovata."""

    instance_found = Signal(object)
    rtstruct_found = Signal(object)  # RTStructureSet
    progress = Signal(int, int)
    finished_scan = Signal(int)

    def __init__(self, paths: list[str], parent=None) -> None:
        super().__init__(parent)
        self._paths = paths
        self._stop_requested = False

    def stop(self) -> None:
        self._stop_requested = True

    def run(self) -> None:
        candidates = list(_iter_candidate_files(self._paths))
        total = len(candidates)
        found = 0
        for i, (path, zip_source, zip_entry) in enumerate(candidates):
            if self._stop_requested:
                break
            try:
                if zip_source:
                    with zipfile.ZipFile(zip_source) as zf:
                        data = zf.read(zip_entry)
                    ds = pydicom.dcmread(io.BytesIO(data), stop_before_pixels=True, force=True)
                else:
                    ds = pydicom.dcmread(path, stop_before_pixels=True, force=True)
                modality = str(ds.get("Modality", ""))
                sop_class_uid = str(ds.get("SOPClassUID", ""))
                if is_rtstruct(modality, sop_class_uid):
                    label = path if zip_source is None else f"{os.path.basename(zip_source)}:{zip_entry}"
                    structure_set = load_rtstruct(ds, label)
                    if structure_set.rois:
                        self.rtstruct_found.emit(structure_set)
                        found += 1
                    continue
                instance = _dataset_to_instance(ds, path, zip_source, zip_entry)
                self.instance_found.emit(instance)
                found += 1
            except (InvalidDicomError, OSError, ValueError, KeyError):
                pass
            except Exception:
                pass
            if i % 10 == 0 or i == total - 1:
                self.progress.emit(i + 1, total)
        self.finished_scan.emit(found)
