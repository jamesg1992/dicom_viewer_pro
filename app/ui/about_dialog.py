"""Finestra "Informazioni" con crediti, versione e link al repository GitHub."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QVBoxLayout

from app.core.i18n import tr
from app.version import __version__

GITHUB_URL = "https://github.com/jamesg1992/dicom_viewer_pro"


class AboutDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Informazioni su DICOM Viewer Pro"))
        self.setMinimumWidth(380)

        layout = QVBoxLayout(self)

        title = QLabel(f"DICOM Viewer Pro  v{__version__}")
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(title)

        credit = QLabel("Created James Tech 2026 with Claude Assistant")
        credit.setWordWrap(True)
        layout.addWidget(credit)

        link = QLabel(f'<a href="{GITHUB_URL}">{GITHUB_URL}</a>')
        link.setOpenExternalLinks(True)
        link.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        layout.addWidget(link)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)
