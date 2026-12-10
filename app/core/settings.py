"""Preferenze persistenti dell'applicazione (file INI accanto ai dati utente, app portabile)."""
from __future__ import annotations

import json
import os

from PySide6.QtCore import QSettings, QStandardPaths

_MAX_RECENT_FOLDERS = 10


def _settings_path() -> str:
    base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, "settings.ini")


class AppSettings:
    def __init__(self) -> None:
        self._qs = QSettings(_settings_path(), QSettings.Format.IniFormat)

    @property
    def thumbnail_size(self) -> int:
        return int(self._qs.value("thumbnail_size", 128))

    @thumbnail_size.setter
    def thumbnail_size(self, value: int) -> None:
        self._qs.setValue("thumbnail_size", int(value))

    @property
    def measurement_decimals(self) -> int:
        return int(self._qs.value("measurement_decimals", 1))

    @measurement_decimals.setter
    def measurement_decimals(self, value: int) -> None:
        self._qs.setValue("measurement_decimals", int(value))

    @property
    def refit_on_every_frame(self) -> bool:
        return self._qs.value("refit_on_every_frame", False, type=bool)

    @refit_on_every_frame.setter
    def refit_on_every_frame(self, value: bool) -> None:
        self._qs.setValue("refit_on_every_frame", bool(value))

    @property
    def theme(self) -> str:
        return str(self._qs.value("theme", "dark"))

    @theme.setter
    def theme(self, value: str) -> None:
        self._qs.setValue("theme", value)

    @property
    def smooth_zoom(self) -> bool:
        return self._qs.value("smooth_zoom", True, type=bool)

    @smooth_zoom.setter
    def smooth_zoom(self, value: bool) -> None:
        self._qs.setValue("smooth_zoom", bool(value))

    @property
    def invert_default(self) -> bool:
        return self._qs.value("invert_default", False, type=bool)

    @invert_default.setter
    def invert_default(self, value: bool) -> None:
        self._qs.setValue("invert_default", bool(value))

    @property
    def show_overlay(self) -> bool:
        return self._qs.value("show_overlay", True, type=bool)

    @show_overlay.setter
    def show_overlay(self, value: bool) -> None:
        self._qs.setValue("show_overlay", bool(value))

    @property
    def export_dir(self) -> str:
        return str(self._qs.value("export_dir", ""))

    @export_dir.setter
    def export_dir(self, value: str) -> None:
        self._qs.setValue("export_dir", value)

    @property
    def filmstrip_thumbnail_size(self) -> int:
        return int(self._qs.value("filmstrip_thumbnail_size", 64))

    @filmstrip_thumbnail_size.setter
    def filmstrip_thumbnail_size(self, value: int) -> None:
        self._qs.setValue("filmstrip_thumbnail_size", int(value))

    @property
    def ai_provider(self) -> str:
        return str(self._qs.value("ai_provider", "claude"))

    @ai_provider.setter
    def ai_provider(self, value: str) -> None:
        self._qs.setValue("ai_provider", value)

    @property
    def ai_api_key_claude(self) -> str:
        return str(self._qs.value("ai_api_key_claude", ""))

    @ai_api_key_claude.setter
    def ai_api_key_claude(self, value: str) -> None:
        self._qs.setValue("ai_api_key_claude", value)

    @property
    def ai_api_key_openai(self) -> str:
        return str(self._qs.value("ai_api_key_openai", ""))

    @ai_api_key_openai.setter
    def ai_api_key_openai(self, value: str) -> None:
        self._qs.setValue("ai_api_key_openai", value)

    @property
    def ai_api_key_gemini(self) -> str:
        return str(self._qs.value("ai_api_key_gemini", ""))

    @ai_api_key_gemini.setter
    def ai_api_key_gemini(self, value: str) -> None:
        self._qs.setValue("ai_api_key_gemini", value)

    @property
    def ai_model_claude(self) -> str:
        return str(self._qs.value("ai_model_claude", ""))

    @ai_model_claude.setter
    def ai_model_claude(self, value: str) -> None:
        self._qs.setValue("ai_model_claude", value)

    @property
    def ai_model_openai(self) -> str:
        return str(self._qs.value("ai_model_openai", ""))

    @ai_model_openai.setter
    def ai_model_openai(self, value: str) -> None:
        self._qs.setValue("ai_model_openai", value)

    @property
    def ai_model_gemini(self) -> str:
        return str(self._qs.value("ai_model_gemini", ""))

    @ai_model_gemini.setter
    def ai_model_gemini(self, value: str) -> None:
        self._qs.setValue("ai_model_gemini", value)

    @property
    def language(self) -> str:
        return str(self._qs.value("language", "it"))

    @language.setter
    def language(self, value: str) -> None:
        self._qs.setValue("language", value)

    @property
    def dicomweb_url(self) -> str:
        return str(self._qs.value("dicomweb_url", ""))

    @dicomweb_url.setter
    def dicomweb_url(self, value: str) -> None:
        self._qs.setValue("dicomweb_url", value)

    @property
    def dicomweb_username(self) -> str:
        return str(self._qs.value("dicomweb_username", ""))

    @dicomweb_username.setter
    def dicomweb_username(self, value: str) -> None:
        self._qs.setValue("dicomweb_username", value)

    @property
    def recent_folders(self) -> list[str]:
        raw = str(self._qs.value("recent_folders", ""))
        if not raw:
            return []
        try:
            folders = json.loads(raw)
        except ValueError:
            return []
        return [f for f in folders if isinstance(f, str)]

    def add_recent_folder(self, path: str) -> None:
        folders = [f for f in self.recent_folders if f != path]
        folders.insert(0, path)
        folders = folders[:_MAX_RECENT_FOLDERS]
        self._qs.setValue("recent_folders", json.dumps(folders))

    def remove_recent_folder(self, path: str) -> None:
        folders = [f for f in self.recent_folders if f != path]
        self._qs.setValue("recent_folders", json.dumps(folders))

    def clear_recent_folders(self) -> None:
        self._qs.setValue("recent_folders", json.dumps([]))

    def sync(self) -> None:
        self._qs.sync()
