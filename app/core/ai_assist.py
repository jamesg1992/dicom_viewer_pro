"""Bozza di referto assistita da un servizio AI esterno (Claude / ChatGPT / Gemini).

L'utente sceglie il provider e fornisce la propria chiave API nelle Preferenze;
qui si costruisce solo la richiesta e si interpreta la risposta. Il testo e le
immagini scelte dall'utente vengono inviati al servizio esterno: e' una scelta
esplicita dell'utente, fatta con la propria chiave, non un comportamento di
default. Il risultato e' sempre e solo una bozza da rivedere: non e' una diagnosi.
"""
from __future__ import annotations

import base64

import requests
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QThread, Signal
from PySide6.QtGui import QImage

PROVIDERS = {
    "claude": "Claude (Anthropic)",
    "openai": "ChatGPT (OpenAI)",
    "gemini": "Gemini (Google)",
}

# Modelli proposti per servizio: solo suggerimenti (il campo nelle Preferenze resta
# modificabile), perche' ogni provider ne rilascia di nuovi spesso e la lista
# invecchierebbe comunque.
MODEL_PRESETS = {
    "claude": ["claude-sonnet-5-5", "claude-opus-5-5", "claude-haiku-5-5", "claude-fable-5-2"],
    "openai": ["gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.1"],
    "gemini": ["gemini-3.5-flash", "gemini-3.1-pro-preview", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"],
}

DEFAULT_MODELS = {provider: models[0] for provider, models in MODEL_PRESETS.items()}

_SYSTEM_PROMPT = (
    "Sei un assistente che aiuta un veterinario a redigere la BOZZA delle osservazioni "
    "di un referto di un esame diagnostico per immagini (radiologia/ecografia/TC veterinaria). "
    "Non sei un veterinario e non stai fornendo una diagnosi definitiva: descrivi solo cosa e' "
    "visibile nelle immagini e nelle misure fornite, in modo prudente, segnalando dove serve "
    "un approfondimento. Il referto finale resta sempre responsabilita' del veterinario, che "
    "rivedera' e correggera' questo testo. Rispondi in italiano, in modo conciso, come bozza di "
    "osservazioni (non ripetere queste istruzioni nella risposta)."
)

_TIMEOUT = 60


class AIAssistError(Exception):
    pass


def _image_to_jpeg_bytes(image: QImage) -> bytes:
    buffer = QByteArray()
    qbuffer = QBuffer(buffer)
    qbuffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(qbuffer, "JPEG", 85)
    qbuffer.close()
    return bytes(buffer)


def _image_to_b64(image: QImage) -> str:
    return base64.b64encode(_image_to_jpeg_bytes(image)).decode("ascii")


def generate_draft(provider: str, api_key: str, model: str, context_text: str, images: list[QImage]) -> str:
    """Invia il contesto testuale e le immagini al provider/modello scelto, restituisce il testo della bozza."""
    if not api_key.strip():
        raise AIAssistError(
            "Manca la chiave API per questo servizio. Impostala in Impostazioni > Preferenze."
        )
    model = model.strip() or DEFAULT_MODELS.get(provider, "")
    if provider == "claude":
        return _call_claude(api_key, model, context_text, images)
    if provider == "openai":
        return _call_openai(api_key, model, context_text, images)
    if provider == "gemini":
        return _call_gemini(api_key, model, context_text, images)
    raise AIAssistError(f"Servizio AI sconosciuto: {provider}")


def _call_claude(api_key: str, model: str, context_text: str, images: list[QImage]) -> str:
    content: list[dict] = [{"type": "text", "text": context_text}]
    for image in images:
        content.append(
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/jpeg",
                    "data": _image_to_b64(image),
                },
            }
        )
    body = {
        "model": model,
        "max_tokens": 1024,
        "system": _SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": content}],
    }
    try:
        response = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json=body,
            timeout=_TIMEOUT,
        )
    except requests.RequestException as exc:
        raise AIAssistError(f"Errore di connessione a Claude: {exc}") from exc
    if response.status_code != 200:
        raise AIAssistError(_http_error_message("Claude", response))
    data = response.json()
    parts = [block.get("text", "") for block in data.get("content", []) if block.get("type") == "text"]
    text = "".join(parts).strip()
    if not text:
        raise AIAssistError("Claude ha risposto senza testo utilizzabile.")
    return text


def _call_openai(api_key: str, model: str, context_text: str, images: list[QImage]) -> str:
    content: list[dict] = [{"type": "input_text", "text": context_text}]
    for image in images:
        content.append(
            {
                "type": "input_image",
                "image_url": f"data:image/jpeg;base64,{_image_to_b64(image)}",
            }
        )
    body = {
        "model": model,
        "instructions": _SYSTEM_PROMPT,
        "input": [{"role": "user", "content": content}],
    }
    try:
        response = requests.post(
            "https://api.openai.com/v1/responses",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=body,
            timeout=_TIMEOUT,
        )
    except requests.RequestException as exc:
        raise AIAssistError(f"Errore di connessione a ChatGPT: {exc}") from exc
    if response.status_code != 200:
        raise AIAssistError(_http_error_message("ChatGPT", response))
    data = response.json()
    texts: list[str] = []
    for item in data.get("output", []):
        if item.get("type") != "message":
            continue
        for block in item.get("content", []):
            if block.get("type") == "output_text":
                texts.append(block.get("text", ""))
    text = "".join(texts).strip()
    if not text:
        raise AIAssistError("ChatGPT ha risposto senza testo utilizzabile.")
    return text


def _call_gemini(api_key: str, model: str, context_text: str, images: list[QImage]) -> str:
    parts: list[dict] = [{"text": context_text}]
    for image in images:
        parts.append({"inline_data": {"mime_type": "image/jpeg", "data": _image_to_b64(image)}})
    body = {
        "system_instruction": {"parts": [{"text": _SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": parts}],
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    try:
        response = requests.post(
            url,
            headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            json=body,
            timeout=_TIMEOUT,
        )
    except requests.RequestException as exc:
        raise AIAssistError(f"Errore di connessione a Gemini: {exc}") from exc
    if response.status_code != 200:
        raise AIAssistError(_http_error_message("Gemini", response))
    data = response.json()
    try:
        candidate_parts = data["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError):
        raise AIAssistError("Gemini ha risposto senza testo utilizzabile.")
    text = "".join(p.get("text", "") for p in candidate_parts).strip()
    if not text:
        raise AIAssistError("Gemini ha risposto senza testo utilizzabile.")
    return text


def _http_error_message(provider_label: str, response: "requests.Response") -> str:
    if response.status_code in (401, 403):
        return f"Chiave API di {provider_label} non valida o non autorizzata."
    if response.status_code == 429:
        return f"{provider_label} ha segnalato troppe richieste; riprova tra poco."
    return f"Errore da {provider_label} (codice {response.status_code})."


class AIAssistThread(QThread):
    succeeded = Signal(str)
    failed = Signal(str)

    def __init__(self, provider: str, api_key: str, model: str, context_text: str, images: list[QImage], parent=None) -> None:
        super().__init__(parent)
        self._provider = provider
        self._api_key = api_key
        self._model = model
        self._context_text = context_text
        self._images = images

    def run(self) -> None:
        try:
            text = generate_draft(self._provider, self._api_key, self._model, self._context_text, self._images)
        except AIAssistError as exc:
            self.failed.emit(str(exc))
        except Exception as exc:  # protezione extra: mai far sparire il thread in silenzio
            self.failed.emit(f"Errore imprevisto: {exc}")
        else:
            self.succeeded.emit(text)
