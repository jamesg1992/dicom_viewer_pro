"""Lettura di oggetti RT Structure Set (RTSTRUCT): contorni di strutture (ROI) di
radioterapia, da sovrapporre alle immagini della serie a cui si riferiscono.

Supporto in sola lettura: i contorni vengono solo visualizzati (con il colore
definito nel file stesso), non modificati."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pydicom

RTSTRUCT_SOP_CLASS_UID = "1.2.840.10008.5.1.4.1.1.481.3"


def is_rtstruct(modality: str, sop_class_uid: str) -> bool:
    return modality == "RTSTRUCT" or sop_class_uid == RTSTRUCT_SOP_CLASS_UID


@dataclass
class RTStructROI:
    roi_number: int
    name: str
    color: str  # "#rrggbb"
    # SOPInstanceUID dell'immagine -> lista di contorni, ciascuno una lista di punti (x, y, z) in mm
    contours_by_sop: dict[str, list[list[tuple[float, float, float]]]] = field(default_factory=dict)


@dataclass
class RTStructureSet:
    source_label: str  # per mostrare da quale file provengono le strutture
    rois: list[RTStructROI] = field(default_factory=list)


def _color_to_hex(rgb) -> str:
    try:
        r, g, b = (max(0, min(255, int(v))) for v in rgb)
        return f"#{r:02x}{g:02x}{b:02x}"
    except Exception:
        return "#ff6a00"


def load_rtstruct(ds: pydicom.Dataset, source_label: str) -> RTStructureSet:
    names_by_number: dict[int, str] = {}
    for item in ds.get("StructureSetROISequence", []):
        try:
            names_by_number[int(item.ROINumber)] = str(item.ROIName)
        except Exception:
            continue

    rois: list[RTStructROI] = []
    for item in ds.get("ROIContourSequence", []):
        try:
            roi_number = int(item.ReferencedROINumber)
        except Exception:
            continue
        name = names_by_number.get(roi_number, f"ROI {roi_number}")
        color = _color_to_hex(item.get("ROIDisplayColor", (255, 106, 0)))
        roi = RTStructROI(roi_number=roi_number, name=name, color=color)
        for contour in item.get("ContourSequence", []):
            data = contour.get("ContourData")
            if not data or len(data) % 3 != 0:
                continue
            points = [
                (float(data[i]), float(data[i + 1]), float(data[i + 2]))
                for i in range(0, len(data), 3)
            ]
            ref_images = contour.get("ContourImageSequence")
            sop_uid = ""
            if ref_images:
                sop_uid = str(ref_images[0].get("ReferencedSOPInstanceUID", ""))
            if not sop_uid:
                continue
            roi.contours_by_sop.setdefault(sop_uid, []).append(points)
        if roi.contours_by_sop:
            rois.append(roi)

    return RTStructureSet(source_label=source_label, rois=rois)


def patient_points_to_pixel(
    points: list[tuple[float, float, float]],
    image_position: tuple[float, float, float],
    image_orientation: tuple[float, float, float, float, float, float],
    pixel_spacing: tuple[float, float],
) -> list[tuple[float, float]] | None:
    """Converte punti in coordinate paziente (mm) in coordinate pixel dell'immagine
    (colonna=x, riga=y), usando posizione/orientamento/spaziatura della slice: formula
    standard DICOM (PS3.3 C.7.6.2.1.1), valida per qualsiasi orientamento (assiale,
    coronale, sagittale, obliquo), non solo per il caso assiale."""
    if not image_position or not image_orientation or not pixel_spacing:
        return None
    ipp = np.array(image_position, dtype=float)
    row_cos = np.array(image_orientation[0:3], dtype=float)
    col_cos = np.array(image_orientation[3:6], dtype=float)
    row_spacing, col_spacing = pixel_spacing  # ordine DICOM: (spaziatura righe, spaziatura colonne)
    if row_spacing <= 0 or col_spacing <= 0:
        return None
    pts = np.array(points, dtype=float) - ipp
    i = pts @ row_cos / col_spacing  # colonna (x)
    j = pts @ col_cos / row_spacing  # riga (y)
    return list(zip(i.tolist(), j.tolist()))
