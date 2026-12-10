"""Finestra per creare un referto: dati paziente + testo + immagini (con misure incluse)."""
from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.core import ai_assist, exporters, naming
from app.core.settings import AppSettings
from app.ui.viewport_widget import ViewportWidget

_MAX_AI_IMAGES = 6
_PDF_IMAGE_TARGET_WIDTH = 1800  # px: immagine ridisegnata a questa risoluzione per il PDF, non sgranata


class ReportDialog(QDialog):
    def __init__(self, viewports: list[ViewportWidget], settings: AppSettings, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Crea referto")
        self.resize(560, 680)
        self._settings = settings
        self._viewports = [vp for vp in viewports if vp.current_series is not None]
        self._ai_thread: ai_assist.AIAssistThread | None = None

        layout = QVBoxLayout(self)

        patient_group = QGroupBox("Dati paziente")
        form = QFormLayout(patient_group)
        inst = None
        if self._viewports:
            first_vp = self._viewports[0]
            inst, _ = first_vp.current_series.instance_and_frame_for(first_vp.current_frame_index)
        self.patient_name = QLineEdit(inst.display_name if inst else "")
        self.patient_id = QLineEdit(inst.patient_id if inst else "")
        self.study_date = QLineEdit(inst.study_date if inst else "")
        self.modality = QLineEdit(inst.modality if inst else "")
        self.study_description = QLineEdit(inst.study_description if inst else "")
        form.addRow("Paziente", self.patient_name)
        form.addRow("ID", self.patient_id)
        form.addRow("Data studio", self.study_date)
        form.addRow("Modalita'", self.modality)
        form.addRow("Descrizione studio", self.study_description)
        layout.addWidget(patient_group)

        images_group = QGroupBox(f"Immagini da includere ({len(self._viewports)} riquadri aperti)")
        images_scroll = QScrollArea()
        images_scroll.setWidgetResizable(True)
        images_scroll.setMaximumHeight(220)
        images_container = QWidget()
        images_layout = QVBoxLayout(images_container)
        self._image_checks: list[tuple[QCheckBox, ViewportWidget]] = []
        for i, vp in enumerate(self._viewports):
            row = QHBoxLayout()
            preview = QLabel()
            pix = QPixmap.fromImage(vp.viewer.render_flat_image())
            if not pix.isNull():
                pix = pix.scaled(
                    80, 80, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
            preview.setPixmap(pix)
            label = f"Riquadro {i + 1}: {vp.current_series.label}  —  immagine {vp.current_frame_index + 1}"
            n_meas = len(vp.measurements())
            if n_meas:
                label += f"  ({n_meas} misure/annotazioni)"
            check = QCheckBox(label)
            check.setChecked(True)
            row.addWidget(preview)
            row.addWidget(check, 1)
            images_layout.addLayout(row)
            self._image_checks.append((check, vp))
        images_layout.addStretch(1)
        images_scroll.setWidget(images_container)
        outer_images_layout = QVBoxLayout(images_group)
        outer_images_layout.addWidget(images_scroll)
        layout.addWidget(images_group)

        findings_group = QGroupBox("Referto / osservazioni")
        findings_layout = QVBoxLayout(findings_group)
        self.findings_text = QTextEdit()
        self.findings_text.setPlaceholderText("Scrivi qui il referto...")
        findings_layout.addWidget(self.findings_text)

        ai_row = QHBoxLayout()
        provider_label = ai_assist.PROVIDERS.get(self._settings.ai_provider, self._settings.ai_provider)
        self.ai_button = QPushButton(f"Assisti con AI ({provider_label})...")
        self.ai_button.clicked.connect(self._assist_with_ai)
        ai_row.addWidget(self.ai_button)
        ai_disclaimer = QLabel("Genera solo una bozza da rivedere: non sostituisce il veterinario.")
        ai_disclaimer.setWordWrap(True)
        ai_disclaimer.setStyleSheet("color: #9aa2b1; font-size: 11px;")
        ai_row.addWidget(ai_disclaimer, 1)
        findings_layout.addLayout(ai_row)

        layout.addWidget(findings_group, 1)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        generate_button = buttons.addButton("Genera PDF...", QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.rejected.connect(self.reject)
        generate_button.clicked.connect(self._generate)
        layout.addWidget(buttons)

    def _assist_with_ai(self) -> None:
        selected = [(check, vp) for check, vp in self._image_checks if check.isChecked()]
        if not selected:
            QMessageBox.warning(self, "Assisti con AI", "Seleziona almeno un'immagine da analizzare.")
            return

        provider = self._settings.ai_provider
        api_key = {
            "claude": self._settings.ai_api_key_claude,
            "openai": self._settings.ai_api_key_openai,
            "gemini": self._settings.ai_api_key_gemini,
        }.get(provider, "")
        model = {
            "claude": self._settings.ai_model_claude,
            "openai": self._settings.ai_model_openai,
            "gemini": self._settings.ai_model_gemini,
        }.get(provider, "").strip() or ai_assist.DEFAULT_MODELS.get(provider, "")
        if not api_key.strip():
            QMessageBox.warning(
                self,
                "Assisti con AI",
                "Manca la chiave API per il servizio scelto.\n"
                "Impostala in Impostazioni > Preferenze > Assistente AI.",
            )
            return

        if len(selected) > _MAX_AI_IMAGES:
            QMessageBox.information(
                self,
                "Assisti con AI",
                f"Verranno analizzate solo le prime {_MAX_AI_IMAGES} immagini selezionate.",
            )
        selected = selected[:_MAX_AI_IMAGES]

        context_lines = [
            f"Modalita': {self.modality.text() or 'n/d'}",
            f"Descrizione studio: {self.study_description.text() or 'n/d'}",
        ]
        images: list = []
        for _, vp in selected:
            measurements = vp.measurements()
            if measurements:
                meas_text = "; ".join(f"{m.kind_label}: {m.text}" for m in measurements)
                context_lines.append(f"Immagine {vp.current_frame_index + 1}: misure/annotazioni - {meas_text}")
            images.append(vp.viewer.render_flat_image())
        existing = self.findings_text.toPlainText().strip()
        if existing:
            context_lines.append(f"Note gia' scritte dal veterinario: {existing}")
        context_text = "\n".join(context_lines)

        self.ai_button.setEnabled(False)
        self.ai_button.setText("Generazione della bozza in corso...")
        self._ai_thread = ai_assist.AIAssistThread(provider, api_key, model, context_text, images, self)
        self._ai_thread.succeeded.connect(self._on_ai_succeeded)
        self._ai_thread.failed.connect(self._on_ai_failed)
        self._ai_thread.finished.connect(self._on_ai_finished)
        self._ai_thread.start()

    def _on_ai_succeeded(self, text: str) -> None:
        provider_label = ai_assist.PROVIDERS.get(self._settings.ai_provider, self._settings.ai_provider)
        current = self.findings_text.toPlainText()
        separator = "\n\n" if current.strip() else ""
        banner = f"--- Bozza generata da {provider_label}: da rivedere e correggere ---\n"
        self.findings_text.setPlainText(f"{current}{separator}{banner}{text}")

    def _on_ai_failed(self, message: str) -> None:
        QMessageBox.warning(self, "Assisti con AI", message)

    def _on_ai_finished(self) -> None:
        self.ai_button.setEnabled(True)
        provider_label = ai_assist.PROVIDERS.get(self._settings.ai_provider, self._settings.ai_provider)
        self.ai_button.setText(f"Assisti con AI ({provider_label})...")
        self._ai_thread = None

    def _generate(self) -> None:
        selected = [(check, vp) for check, vp in self._image_checks if check.isChecked()]
        if not selected:
            QMessageBox.warning(self, "Crea referto", "Seleziona almeno un'immagine da includere.")
            return

        patient_info = {
            "patient_name": self.patient_name.text(),
            "patient_id": self.patient_id.text(),
            "study_date": self.study_date.text(),
            "modality": self.modality.text(),
            "study_description": self.study_description.text(),
        }

        images = []
        for _, vp in selected:
            instance, _ = vp.current_series.instance_and_frame_for(vp.current_frame_index)
            caption = f"{instance.display_name}  -  {vp.current_series.label}  -  immagine {vp.current_frame_index + 1}"
            images.append((vp.viewer.render_flat_image(_PDF_IMAGE_TARGET_WIDTH), caption, vp.measurements()))

        name_part = patient_info["patient_name"] or "referto"
        base = naming.sanitize_filename(f"{name_part}_referto")
        suggested = os.path.join(self._settings.export_dir or "", f"{base}.pdf")
        path, _ = QFileDialog.getSaveFileName(self, "Salva referto PDF", suggested, "File PDF (*.pdf)")
        if not path:
            return
        try:
            exporters.export_report_pdf(patient_info, self.findings_text.toPlainText(), images, path)
        except Exception as exc:
            QMessageBox.warning(self, "Errore nella creazione del referto", str(exc))
            return
        QMessageBox.information(self, "Referto creato", f"Referto salvato in:\n{path}")
        self.accept()
