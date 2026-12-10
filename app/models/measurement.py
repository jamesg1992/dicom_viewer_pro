"""Una misura (distanza/area) o un'annotazione libera disegnata su un'immagine."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field


@dataclass
class Measurement:
    kind: str  # "distance" | "area" | "annotation"
    color: str
    text: str = ""
    points: list = field(default_factory=list)  # coordinate scena: (x, y)
    label_pos: tuple | None = None  # posizione del testo (solo annotazioni), coordinate scena
    id: str = field(default_factory=lambda: uuid.uuid4().hex)

    @property
    def kind_label(self) -> str:
        return {"distance": "Distanza", "area": "Area", "annotation": "Annotazione"}.get(self.kind, self.kind)
