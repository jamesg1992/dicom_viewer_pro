"""Dialog per connettersi a un server DICOMweb (QIDO-RS/WADO-RS) e cercare studi."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
)

from app.core.i18n import tr
from app.core.settings import AppSettings


class DicomWebDialog(QDialog):
    def __init__(self, settings: AppSettings, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Connetti a server DICOM (DICOMweb)"))
        self.setMinimumWidth(420)
        self._settings = settings

        layout = QVBoxLayout(self)
        note = QLabel(tr(
            "Inserisci l'indirizzo del server DICOMweb (QIDO-RS/WADO-RS), ad es.\n"
            "http://host:8042/dicom-web. Senza filtro sul cognome verranno cercati\n"
            "tutti gli studi disponibili: su un archivio grande puo' essere lento."
        ))
        note.setWordWrap(True)
        layout.addWidget(note)

        form = QFormLayout()
        self.url_edit = QLineEdit(settings.dicomweb_url)
        self.url_edit.setPlaceholderText("http://host:8042/dicom-web")
        form.addRow(tr("Indirizzo server"), self.url_edit)

        self.username_edit = QLineEdit(settings.dicomweb_username)
        self.username_edit.setPlaceholderText(tr("(opzionale)"))
        form.addRow(tr("Nome utente"), self.username_edit)

        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_edit.setPlaceholderText(tr("(opzionale)"))
        form.addRow(tr("Password"), self.password_edit)

        self.patient_name_edit = QLineEdit()
        self.patient_name_edit.setPlaceholderText(tr("(opzionale) cognome del paziente"))
        form.addRow(tr("Filtra per cognome"), self.patient_name_edit)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_accept(self) -> None:
        self._settings.dicomweb_url = self.url_edit.text().strip()
        self._settings.dicomweb_username = self.username_edit.text().strip()
        self._settings.sync()
        self.accept()

    def server_url(self) -> str:
        return self.url_edit.text().strip()

    def username(self) -> str:
        return self.username_edit.text().strip()

    def password(self) -> str:
        return self.password_edit.text()

    def patient_name_filter(self) -> str:
        return self.patient_name_edit.text().strip()
