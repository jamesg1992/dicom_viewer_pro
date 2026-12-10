"""Sistema di plugin per filtri immagine personalizzati: ogni plugin e' un semplice
file .py con una funzione apply(gray_u8, **params) -> np.ndarray, caricato a runtime
senza bisogno di modificare il codice dell'app (vedi app/plugins/_README.txt)."""
from __future__ import annotations

import importlib.util
import os
import sys
from dataclasses import dataclass, field
from typing import Callable

import numpy as np
from PySide6.QtCore import QStandardPaths

_README_TEXT = """Cartella dei plugin filtro di DICOM Viewer Pro
================================================

Metti qui un file .py per aggiungere un filtro immagine personalizzato, senza
modificare il programma. Dopo averlo aggiunto o modificato, usa "Strumenti >
Ricarica plugin filtri" per caricarlo senza riavviare l'app.

Il file deve definire:

  FILTER_NAME = "Nome mostrato nel menu"

  PARAMETERS = [  # opzionale: parametri regolabili (slider 0-100 o altro range)
      {"name": "intensita", "label": "Intensita'", "min": 0, "max": 100, "default": 50},
  ]

  def apply(gray_u8, intensita=50):
      # gray_u8: immagine in scala di grigi (numpy, uint8, 0-255), gia' con
      # finestra/contrasto applicati, cosi' come viene mostrata a schermo.
      # Deve restituire un array della STESSA forma, valori 0-255 (uint8).
      ...
      return gray_u8

Un file che non rispetta il contratto (manca apply, errore nel modulo, ecc.)
viene semplicemente ignorato: non blocca l'avvio dell'app ne' gli altri plugin.
Un file che inizia con "_" non viene caricato (come questo stesso file).
"""


@dataclass
class FilterParam:
    name: str
    label: str
    minimum: int
    maximum: int
    default: int


@dataclass
class FilterPlugin:
    key: str
    name: str
    apply_fn: Callable[..., np.ndarray]
    source_path: str
    parameters: list[FilterParam] = field(default_factory=list)

    def default_params(self) -> dict:
        return {p.name: p.default for p in self.parameters}


def bundled_plugins_dir() -> str:
    """Esempi inclusi con l'app (cartella app/plugins, sola lettura una volta installata)."""
    return os.path.join(os.path.dirname(os.path.dirname(__file__)), "plugins")


def user_plugins_dir() -> str:
    """Cartella scrivibile dall'utente per i propri filtri; creata al primo utilizzo
    con un file di istruzioni, cosi' non si trova vuota e senza spiegazioni."""
    base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    folder = os.path.join(base, "plugins")
    is_new = not os.path.isdir(folder)
    os.makedirs(folder, exist_ok=True)
    if is_new:
        try:
            with open(os.path.join(folder, "_README.txt"), "w", encoding="utf-8") as f:
                f.write(_README_TEXT)
        except OSError:
            pass
    return folder


def _load_single(path: str) -> FilterPlugin:
    key = os.path.splitext(os.path.basename(path))[0]
    module_name = f"dicom_viewer_pro_filter_{key}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError("impossibile leggere il file come modulo Python")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(module_name, None)
    apply_fn = getattr(module, "apply", None)
    if not callable(apply_fn):
        raise AttributeError("manca una funzione apply(gray_u8, **params)")
    name = str(getattr(module, "FILTER_NAME", key))
    raw_params = getattr(module, "PARAMETERS", []) or []
    parameters = [
        FilterParam(
            name=str(p["name"]),
            label=str(p.get("label", p["name"])),
            minimum=int(p.get("min", 0)),
            maximum=int(p.get("max", 100)),
            default=int(p.get("default", 0)),
        )
        for p in raw_params
    ]
    return FilterPlugin(key=key, name=name, apply_fn=apply_fn, source_path=path, parameters=parameters)


def load_plugins(folders: list[str]) -> tuple[list[FilterPlugin], list[tuple[str, str]]]:
    """Carica i plugin dalle cartelle indicate, nell'ordine dato (un file con lo
    stesso nome in una cartella precedente vince su quello di una cartella
    successiva: passa prima la cartella utente per permettergli di sovrascrivere
    un esempio incluso). Ritorna (plugin caricati, [(nomefile, errore), ...])."""
    plugins: list[FilterPlugin] = []
    errors: list[tuple[str, str]] = []
    seen_keys: set[str] = set()
    for folder in folders:
        if not folder or not os.path.isdir(folder):
            continue
        for fname in sorted(os.listdir(folder)):
            if not fname.endswith(".py") or fname.startswith("_"):
                continue
            key = os.path.splitext(fname)[0]
            if key in seen_keys:
                continue
            path = os.path.join(folder, fname)
            try:
                plugin = _load_single(path)
            except Exception as exc:  # un plugin rotto non deve bloccare gli altri
                errors.append((fname, str(exc)))
                continue
            plugins.append(plugin)
            seen_keys.add(key)
    return plugins, errors
