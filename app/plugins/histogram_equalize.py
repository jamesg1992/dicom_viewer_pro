"""Esempio di plugin filtro: equalizzazione dell'istogramma, con una sfumatura
regolabile verso l'immagine originale."""
import numpy as np

FILTER_NAME = "Equalizzazione istogramma"
PARAMETERS = [
    {"name": "forza", "label": "Forza", "min": 0, "max": 100, "default": 100},
]


def apply(gray_u8: np.ndarray, forza: int = 100) -> np.ndarray:
    hist, _ = np.histogram(gray_u8.reshape(-1), bins=256, range=(0, 255))
    cdf = hist.cumsum().astype(np.float64)
    if cdf[-1] <= 0:
        return gray_u8
    cdf = (cdf - cdf.min()) / (cdf[-1] - cdf.min()) * 255.0
    equalized = cdf[gray_u8].astype(np.uint8)
    blend = max(0, min(100, forza)) / 100.0
    out = gray_u8.astype(np.float64) * (1 - blend) + equalized.astype(np.float64) * blend
    return np.clip(out, 0, 255).astype(np.uint8)
