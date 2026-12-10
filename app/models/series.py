"""Raggruppa le istanze DICOM caricate in serie (stessa SeriesInstanceUID)."""
from __future__ import annotations

from dataclasses import dataclass, field

from app.core.dicom_loader import DicomInstance


@dataclass
class DicomSeries:
    series_instance_uid: str
    instances: list[DicomInstance] = field(default_factory=list)

    @property
    def first(self) -> DicomInstance:
        return self.instances[0]

    @property
    def frame_count(self) -> int:
        """Numero totale di slice navigabili: frame del singolo file, oppure numero di file nella serie."""
        if len(self.instances) > 1:
            return len(self.instances)
        return max(1, self.first.number_of_frames)

    def instance_and_frame_for(self, index: int) -> tuple[DicomInstance, int]:
        if len(self.instances) > 1:
            idx = max(0, min(index, len(self.instances) - 1))
            return self.instances[idx], 0
        idx = max(0, min(index, self.first.number_of_frames - 1))
        return self.first, idx

    @property
    def key(self) -> str:
        return self.series_instance_uid or self.first.key

    @property
    def label(self) -> str:
        first = self.first
        desc = first.series_description or first.modality or "Serie"
        n = self.frame_count
        suffix = f" ({n} immagini)" if n > 1 else ""
        return f"{desc}{suffix}"


def add_instance(instance: DicomInstance, registry: dict[str, DicomSeries]) -> tuple[DicomSeries, bool]:
    """Inserisce un'istanza nel registro delle serie in modo incrementale (O(n) nella serie,
    non O(n) su tutte le istanze viste finora): usata durante la scansione per evitare di
    ricostruire tutte le serie ad ogni file trovato.

    Ritorna (serie, is_new_series).
    """
    uid = instance.series_instance_uid or f"__single__{instance.key}"
    series = registry.get(uid)
    is_new = series is None
    if series is None:
        series = DicomSeries(series_instance_uid=uid)
        registry[uid] = series
    # inserimento ordinato per instance_number (le serie restano poche decine/centinaia di elementi)
    pos = len(series.instances)
    for i, existing in enumerate(series.instances):
        if (instance.instance_number, instance.path) < (existing.instance_number, existing.path):
            pos = i
            break
    series.instances.insert(pos, instance)
    return series, is_new


def group_into_series(instances: list[DicomInstance]) -> list[DicomSeries]:
    by_uid: dict[str, DicomSeries] = {}
    order: list[str] = []
    for inst in instances:
        uid = inst.series_instance_uid or f"__single__{inst.key}"
        if uid not in by_uid:
            by_uid[uid] = DicomSeries(series_instance_uid=uid)
            order.append(uid)
        by_uid[uid].instances.append(inst)
    for series in by_uid.values():
        series.instances.sort(key=lambda i: (i.instance_number, i.path))
    return [by_uid[uid] for uid in order]
