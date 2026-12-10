"""Esempio di plugin filtro: nitidezza (unsharp mask), numpy puro senza dipendenze
extra. Vedi _README.txt nella cartella dei plugin dell'utente per il contratto."""
import numpy as np

FILTER_NAME = "Nitidezza (Unsharp Mask)"
PARAMETERS = [
    {"name": "intensita", "label": "Intensita'", "min": 0, "max": 100, "default": 50},
]

_BLUR_RADIUS = 2


def _box_blur(gray: np.ndarray, radius: int) -> np.ndarray:
    padded = np.pad(gray, radius, mode="edge")
    out = np.zeros_like(gray)
    k = 2 * radius + 1
    for dy in range(k):
        for dx in range(k):
            out += padded[dy:dy + gray.shape[0], dx:dx + gray.shape[1]]
    return out / (k * k)


def apply(gray_u8: np.ndarray, intensita: int = 50) -> np.ndarray:
    gray = gray_u8.astype(np.float32)
    blurred = _box_blur(gray, _BLUR_RADIUS)
    amount = max(0, min(100, intensita)) / 100.0 * 2.0  # 0..2
    sharpened = gray + amount * (gray - blurred)
    return np.clip(sharpened, 0, 255).astype(np.uint8)
