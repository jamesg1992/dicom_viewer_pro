"""Finestra Impostazioni / Preferenze."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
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
    QSpinBox,
    QVBoxLayout,
)

from app.core import ai_assist, i18n
from app.core.i18n import tr
from app.core.settings import AppSettings


class SettingsDialog(QDialog):
    def __init__(self, settings: AppSettings, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Impostazioni"))
        self.setMinimumWidth(420)
        self._settings = settings

        layout = QVBoxLayout(self)
        layout.addWidget(self._build_appearance_group(settings))
        layout.addWidget(self._build_viewer_group(settings))
        layout.addWidget(self._build_export_group(settings))
        layout.addWidget(self._build_ai_group(settings))

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _build_appearance_group(self, settings: AppSettings) -> QGroupBox:
        group = QGroupBox(tr("Aspetto"))
        form = QFormLayout(group)

        self.theme_combo = QComboBox()
        self.theme_combo.addItem(tr("Scuro"), "dark")
        self.theme_combo.addItem(tr("Chiaro"), "light")
        idx = self.theme_combo.findData(settings.theme)
        self.theme_combo.setCurrentIndex(max(0, idx))
        form.addRow(tr("Tema"), self.theme_combo)

        self.language_combo = QComboBox()
        for code, label in i18n.LANGUAGES.items():
            self.language_combo.addItem(label, code)
        idx = self.language_combo.findData(settings.language)
        self.language_combo.setCurrentIndex(max(0, idx))
        form.addRow(tr("Lingua"), self.language_combo)

        self.thumbnail_size = QSpinBox()
        self.thumbnail_size.setRange(64, 256)
        self.thumbnail_size.setSingleStep(16)
        self.thumbnail_size.setValue(settings.thumbnail_size)
        form.addRow(tr("Dimensione miniature studio/serie (px)"), self.thumbnail_size)

        self.filmstrip_size = QSpinBox()
        self.filmstrip_size.setRange(40, 160)
        self.filmstrip_size.setSingleStep(8)
        self.filmstrip_size.setValue(settings.filmstrip_thumbnail_size)
        form.addRow(tr("Dimensione miniature striscia immagini (px)"), self.filmstrip_size)

        return group

    def _build_viewer_group(self, settings: AppSettings) -> QGroupBox:
        group = QGroupBox(tr("Visualizzazione"))
        form = QFormLayout(group)

        self.measurement_decimals = QSpinBox()
        self.measurement_decimals.setRange(0, 3)
        self.measurement_decimals.setValue(settings.measurement_decimals)
        form.addRow(tr("Cifre decimali nelle misure"), self.measurement_decimals)

        self.refit_on_every_frame = QCheckBox(tr("Adatta zoom ad ogni immagine della serie"))
        self.refit_on_every_frame.setChecked(settings.refit_on_every_frame)
        form.addRow(self.refit_on_every_frame)

        self.smooth_zoom = QCheckBox(tr("Interpolazione fluida durante lo zoom"))
        self.smooth_zoom.setChecked(settings.smooth_zoom)
        form.addRow(self.smooth_zoom)

        self.invert_default = QCheckBox(tr("Inverti la scala di grigi di default"))
        self.invert_default.setChecked(settings.invert_default)
        form.addRow(self.invert_default)

        self.show_overlay = QCheckBox(tr("Mostra dati paziente sovrapposti all'immagine"))
        self.show_overlay.setChecked(settings.show_overlay)
        form.addRow(self.show_overlay)

        return group

    def _build_export_group(self, settings: AppSettings) -> QGroupBox:
        group = QGroupBox(tr("Esportazione"))
        form = QFormLayout(group)

        self.export_dir = QLineEdit(settings.export_dir)
        self.export_dir.setPlaceholderText(tr("Cartella proposta per JPG / DICOM / PDF"))
        browse_button = QPushButton(tr("Sfoglia..."))
        browse_button.clicked.connect(self._browse_export_dir)
        row = QHBoxLayout()
        row.addWidget(self.export_dir, 1)
        row.addWidget(browse_button)
        form.addRow(tr("Cartella di esportazione predefinita"), row)

        return group

    def _build_ai_group(self, settings: AppSettings) -> QGroupBox:
        group = QGroupBox(tr("Assistente AI per il referto (opzionale)"))
        form = QFormLayout(group)

        note = QLabel(tr("La bozza e' solo un aiuto: testo e immagini scelte vengono inviati al servizio selezionato."))
        note.setWordWrap(True)
        note.setStyleSheet("color: #9aa2b1; font-size: 11px;")
        form.addRow(tr("Nota"), note)

        self.ai_provider_combo = QComboBox()
        for key, label in ai_assist.PROVIDERS.items():
            self.ai_provider_combo.addItem(label, key)
        idx = self.ai_provider_combo.findData(settings.ai_provider)
        self.ai_provider_combo.setCurrentIndex(max(0, idx))
        form.addRow(tr("Servizio da usare"), self.ai_provider_combo)

        self.ai_key_claude = QLineEdit(settings.ai_api_key_claude)
        self.ai_key_claude.setEchoMode(QLineEdit.EchoMode.Password)
        self.ai_key_claude.setPlaceholderText("Chiave API Anthropic (Claude)")
        form.addRow(tr("Chiave API Claude"), self.ai_key_claude)

        self.ai_model_claude = self._make_model_combo(ai_assist.MODEL_PRESETS["claude"], settings.ai_model_claude)
        form.addRow(tr("Modello Claude"), self.ai_model_claude)

        self.ai_key_openai = QLineEdit(settings.ai_api_key_openai)
        self.ai_key_openai.setEchoMode(QLineEdit.EchoMode.Password)
        self.ai_key_openai.setPlaceholderText("Chiave API OpenAI (ChatGPT)")
        form.addRow(tr("Chiave API ChatGPT"), self.ai_key_openai)

        self.ai_model_openai = self._make_model_combo(ai_assist.MODEL_PRESETS["openai"], settings.ai_model_openai)
        form.addRow(tr("Modello ChatGPT"), self.ai_model_openai)

        self.ai_key_gemini = QLineEdit(settings.ai_api_key_gemini)
        self.ai_key_gemini.setEchoMode(QLineEdit.EchoMode.Password)
        self.ai_key_gemini.setPlaceholderText("Chiave API Google (Gemini)")
        form.addRow(tr("Chiave API Gemini"), self.ai_key_gemini)

        self.ai_model_gemini = self._make_model_combo(ai_assist.MODEL_PRESETS["gemini"], settings.ai_model_gemini)
        form.addRow(tr("Modello Gemini"), self.ai_model_gemini)

        self._ai_form = form
        self._ai_key_rows = {
            "claude": self.ai_key_claude,
            "openai": self.ai_key_openai,
            "gemini": self.ai_key_gemini,
        }
        self._ai_model_rows = {
            "claude": self.ai_model_claude,
            "openai": self.ai_model_openai,
            "gemini": self.ai_model_gemini,
        }
        self.ai_provider_combo.currentIndexChanged.connect(self._update_ai_key_visibility)
        self._update_ai_key_visibility()

        return group

    def _make_model_combo(self, presets: list[str], current_value: str) -> QComboBox:
        """Combo modificabile: propone alcuni modelli noti, ma il provider ne rilascia
        spesso di nuovi, quindi l'utente puo' sempre digitare un nome di modello diverso."""
        combo = QComboBox()
        combo.setEditable(True)
        combo.addItems(presets)
        value = current_value.strip() or (presets[0] if presets else "")
        idx = combo.findText(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)
        else:
            combo.setEditText(value)
        return combo

    def _update_ai_key_visibility(self) -> None:
        selected = self.ai_provider_combo.currentData()
        for provider, field in self._ai_key_rows.items():
            visible = provider == selected
            field.setVisible(visible)
            label = self._ai_form.labelForField(field)
            if label is not None:
                label.setVisible(visible)
        for provider, field in self._ai_model_rows.items():
            visible = provider == selected
            field.setVisible(visible)
            label = self._ai_form.labelForField(field)
            if label is not None:
                label.setVisible(visible)

    def _browse_export_dir(self) -> None:
        path = QFileDialog.getExistingDirectory(self, tr("Cartella di esportazione predefinita"), self.export_dir.text())
        if path:
            self.export_dir.setText(path)

    def _on_accept(self) -> None:
        language_changed = self.language_combo.currentData() != self._settings.language
        self._settings.language = self.language_combo.currentData()
        self._settings.theme = self.theme_combo.currentData()
        self._settings.thumbnail_size = self.thumbnail_size.value()
        self._settings.filmstrip_thumbnail_size = self.filmstrip_size.value()
        self._settings.measurement_decimals = self.measurement_decimals.value()
        self._settings.refit_on_every_frame = self.refit_on_every_frame.isChecked()
        self._settings.smooth_zoom = self.smooth_zoom.isChecked()
        self._settings.invert_default = self.invert_default.isChecked()
        self._settings.show_overlay = self.show_overlay.isChecked()
        self._settings.export_dir = self.export_dir.text().strip()
        self._settings.ai_provider = self.ai_provider_combo.currentData()
        self._settings.ai_api_key_claude = self.ai_key_claude.text().strip()
        self._settings.ai_api_key_openai = self.ai_key_openai.text().strip()
        self._settings.ai_api_key_gemini = self.ai_key_gemini.text().strip()
        self._settings.ai_model_claude = self.ai_model_claude.currentText().strip()
        self._settings.ai_model_openai = self.ai_model_openai.currentText().strip()
        self._settings.ai_model_gemini = self.ai_model_gemini.currentText().strip()
        self._settings.sync()
        if language_changed:
            QMessageBox.information(
                self, tr("Lingua"), tr("Cambiare la lingua richiede di riavviare l'app per avere effetto.")
            )
        self.accept()
