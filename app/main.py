"""Punto di ingresso di DICOM Viewer Pro."""
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from app.core import i18n
from app.core.settings import AppSettings
from app.ui import icons
from app.ui.main_window import MainWindow
from app.ui.theme import apply_theme


def _set_windows_app_id() -> None:
    """Su Windows la barra delle applicazioni mostra l'icona dell'eseguibile che ha
    lanciato il processo (python.exe) invece di quella della finestra, a meno che il
    processo non dichiari un proprio AppUserModelID."""
    if sys.platform != "win32":
        return
    import ctypes

    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("DicomViewerPro.App")
    except OSError:
        pass


def main() -> int:
    _set_windows_app_id()
    app = QApplication(sys.argv)
    app.setApplicationName("DICOM Viewer Pro")
    app.setWindowIcon(icons.app_icon())
    settings = AppSettings()
    i18n.set_language(settings.language)
    apply_theme(app, settings.theme)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
