"""Client DICOMweb minimale (QIDO-RS per interrogare, WADO-RS per scaricare), in sola
lettura: solo GET verso il server configurato dall'utente, nessuna scrittura/STOW-RS."""
from __future__ import annotations

import email
import io
from dataclasses import dataclass

import pydicom
import requests
from PySide6.QtCore import QThread, Signal

from app.core.dicom_loader import DicomInstance
from app.core.rtstruct import is_rtstruct, load_rtstruct


class DicomWebError(Exception):
    pass


@dataclass
class DicomWebClient:
    base_url: str
    username: str = ""
    password: str = ""
    timeout: float = 20.0

    def __post_init__(self) -> None:
        self.base_url = self.base_url.rstrip("/")

    @property
    def _auth(self):
        return (self.username, self.password) if self.username else None

    def _get_json(self, path: str, params: dict | None = None) -> list:
        url = f"{self.base_url}{path}"
        try:
            resp = requests.get(
                url, params=params, auth=self._auth, timeout=self.timeout,
                headers={"Accept": "application/dicom+json"},
            )
            resp.raise_for_status()
        except requests.RequestException as exc:
            raise DicomWebError(f"{url}: {exc}") from exc
        if not resp.content:
            return []
        try:
            return resp.json()
        except ValueError as exc:
            raise DicomWebError(f"{url}: risposta non valida (non JSON)") from exc

    def query_studies(self, patient_name: str = "", limit: int = 200) -> list:
        params: dict = {"limit": limit}
        if patient_name:
            params["PatientName"] = f"*{patient_name}*"
        return self._get_json("/studies", params)

    def query_series(self, study_uid: str) -> list:
        return self._get_json(f"/studies/{study_uid}/series")

    def query_instances(self, study_uid: str, series_uid: str) -> list:
        # includefield=all: chiede al server anche gli attributi opzionali (spaziatura
        # pixel, orientamento, finestra di default) cosi', quando presenti, l'anteprima
        # e la sovrapposizione RT funzionano gia' prima di scaricare il file completo.
        return self._get_json(
            f"/studies/{study_uid}/series/{series_uid}/instances", {"includefield": "all"}
        )

    def fetch_instance(self, study_uid: str, series_uid: str, sop_uid: str) -> pydicom.Dataset:
        url = f"{self.base_url}/studies/{study_uid}/series/{series_uid}/instances/{sop_uid}"
        try:
            resp = requests.get(
                url, auth=self._auth, timeout=self.timeout,
                headers={"Accept": 'multipart/related; type="application/dicom"'},
            )
            resp.raise_for_status()
        except requests.RequestException as exc:
            raise DicomWebError(f"{url}: {exc}") from exc
        content_type = resp.headers.get("Content-Type", "")
        dicom_bytes = _extract_multipart_dicom(resp.content, content_type)
        return pydicom.dcmread(io.BytesIO(dicom_bytes), force=True)


def _extract_multipart_dicom(content: bytes, content_type: str) -> bytes:
    """Estrae il primo part DICOM da una risposta multipart/related (WADO-RS), riusando
    il parser MIME della libreria standard invece di spezzare a mano sul boundary."""
    header = f"Content-Type: {content_type}\r\n\r\n".encode("ascii", errors="replace")
    message = email.message_from_bytes(header + content)
    if message.is_multipart():
        for part in message.walk():
            if part.get_content_maintype() != "multipart":
                payload = part.get_payload(decode=True)
                if payload:
                    return payload
        raise DicomWebError("risposta multipart senza parti leggibili")
    payload = message.get_payload(decode=True)
    if not payload:
        raise DicomWebError("risposta vuota o non multipart")
    return payload


# --------------------------------------------------------------- DICOM JSON (QIDO-RS)
def _tag_values(obj: dict, tag: str) -> list | None:
    entry = obj.get(tag)
    if not entry:
        return None
    return entry.get("Value")


def tag_str(obj: dict, tag: str) -> str:
    values = _tag_values(obj, tag)
    if not values:
        return ""
    v = values[0]
    return "" if isinstance(v, dict) else str(v)


def tag_person_name(obj: dict, tag: str) -> str:
    values = _tag_values(obj, tag)
    if not values:
        return ""
    v = values[0]
    return v.get("Alphabetic", "") if isinstance(v, dict) else str(v)


def tag_int(obj: dict, tag: str, default: int = 0) -> int:
    values = _tag_values(obj, tag)
    if not values:
        return default
    try:
        return int(values[0])
    except (TypeError, ValueError):
        return default


def tag_float_tuple(obj: dict, tag: str) -> tuple | None:
    values = _tag_values(obj, tag)
    if not values:
        return None
    try:
        return tuple(float(v) for v in values)
    except (TypeError, ValueError):
        return None


def instance_from_qido(merged: dict, client: DicomWebClient) -> DicomInstance:
    """Costruisce una DicomInstance da un oggetto DICOM JSON (QIDO-RS), fondendo i
    livelli studio+serie+istanza (il piu' specifico vince). I pixel non vengono
    scaricati qui: solo quando l'utente apre davvero l'immagine (open_dataset) si
    fa la richiesta WADO-RS."""
    study_uid = tag_str(merged, "0020000D")
    series_uid = tag_str(merged, "0020000E")
    sop_uid = tag_str(merged, "00080018")
    pixel_spacing = tag_float_tuple(merged, "00280030")
    wc = tag_float_tuple(merged, "00281050")
    ww = tag_float_tuple(merged, "00281051")
    ipp = tag_float_tuple(merged, "00200032")
    iop = tag_float_tuple(merged, "00200037")
    return DicomInstance(
        path=f"dicomweb://{client.base_url}/studies/{study_uid}/series/{series_uid}/instances/{sop_uid}",
        patient_name=tag_person_name(merged, "00100010"),
        patient_id=tag_str(merged, "00100020"),
        study_date=tag_str(merged, "00080020"),
        study_time=tag_str(merged, "00080030"),
        study_description=tag_str(merged, "00081030"),
        study_instance_uid=study_uid,
        series_description=tag_str(merged, "0008103E"),
        series_instance_uid=series_uid,
        series_number=tag_str(merged, "00200011"),
        instance_number=tag_int(merged, "00200013"),
        modality=tag_str(merged, "00080060"),
        sop_class_uid=tag_str(merged, "00080016"),
        rows=tag_int(merged, "00280010"),
        columns=tag_int(merged, "00280011"),
        number_of_frames=tag_int(merged, "00280008", 1) or 1,
        pixel_spacing=(pixel_spacing[0], pixel_spacing[1]) if pixel_spacing and len(pixel_spacing) == 2 else None,
        window_center=wc[0] if wc else None,
        window_width=ww[0] if ww else None,
        sop_instance_uid=sop_uid,
        image_position_patient=ipp if ipp and len(ipp) == 3 else None,
        image_orientation_patient=iop if iop and len(iop) == 6 else None,
        dicomweb_client=client,
    )


class DicomWebQueryThread(QThread):
    """Interroga un server DICOMweb (QIDO-RS, a cascata studi->serie->istanze) in
    background ed emette gli stessi segnali di ScanThread, cosi' la finestra
    principale puo' riusare gli stessi gestori della scansione locale."""

    instance_found = Signal(object)
    rtstruct_found = Signal(object)
    progress = Signal(int, int)
    finished_scan = Signal(int)
    error = Signal(str)

    def __init__(self, client: DicomWebClient, patient_name: str = "", parent=None) -> None:
        super().__init__(parent)
        self._client = client
        self._patient_name = patient_name
        self._stop_requested = False

    def stop(self) -> None:
        self._stop_requested = True

    def run(self) -> None:
        found = 0
        try:
            studies = self._client.query_studies(self._patient_name)
        except DicomWebError as exc:
            self.error.emit(str(exc))
            self.finished_scan.emit(0)
            return

        total = max(1, len(studies))
        for i, study in enumerate(studies):
            if self._stop_requested:
                break
            study_uid = tag_str(study, "0020000D")
            try:
                series_list = self._client.query_series(study_uid)
            except DicomWebError as exc:
                self.error.emit(str(exc))
                series_list = []
            for series_json in series_list:
                if self._stop_requested:
                    break
                series_uid = tag_str(series_json, "0020000E")
                try:
                    instances = self._client.query_instances(study_uid, series_uid)
                except DicomWebError as exc:
                    self.error.emit(str(exc))
                    continue
                for inst_json in instances:
                    merged = {**study, **series_json, **inst_json}
                    modality = tag_str(merged, "00080060")
                    sop_class = tag_str(merged, "00080016")
                    if is_rtstruct(modality, sop_class):
                        sop_uid = tag_str(merged, "00080018")
                        try:
                            ds = self._client.fetch_instance(study_uid, series_uid, sop_uid)
                            structure_set = load_rtstruct(ds, f"{self._client.base_url} ({sop_uid})")
                        except Exception as exc:
                            self.error.emit(f"RTSTRUCT non leggibile: {exc}")
                            continue
                        if structure_set.rois:
                            self.rtstruct_found.emit(structure_set)
                            found += 1
                        continue
                    instance = instance_from_qido(merged, self._client)
                    self.instance_found.emit(instance)
                    found += 1
            self.progress.emit(i + 1, total)
        self.finished_scan.emit(found)
