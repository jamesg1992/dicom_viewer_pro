"""Pannello filtri: nome/ID paziente, periodo studio, modalita'."""
from __future__ import annotations

from PySide6.QtCore import QDate, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.core.i18n import tr


class FiltersWidget(QWidget):
    filters_changed = Signal(dict)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText(tr("Cognome o nome"))
        self.id_edit = QLineEdit()
        self.id_edit.setPlaceholderText(tr("ID paziente"))

        self.date_enabled = QCheckBox(tr("Filtra per periodo"))
        self.date_from = QDateEdit(calendarPopup=True)
        self.date_to = QDateEdit(calendarPopup=True)
        today = QDate.currentDate()
        self.date_from.setDate(today.addYears(-5))
        self.date_to.setDate(today)
        self.date_from.setEnabled(False)
        self.date_to.setEnabled(False)

        self.modality_combo = QComboBox()
        self.modality_combo.addItem(tr("Tutte le modalita'"), "")

        self.reset_button = QPushButton(tr("Azzera filtri"))

        form = QFormLayout()
        form.addRow(tr("Paziente"), self.name_edit)
        form.addRow(tr("ID"), self.id_edit)
        form.addRow(tr("Modalita'"), self.modality_combo)

        date_row = QHBoxLayout()
        date_row.addWidget(self.date_from)
        date_row.addWidget(self.date_to)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        form.setVerticalSpacing(8)
        layout.addLayout(form)
        layout.addWidget(self.date_enabled)
        layout.addLayout(date_row)
        layout.addWidget(self.reset_button)
        layout.addStretch(1)

        self.name_edit.textChanged.connect(self._emit)
        self.id_edit.textChanged.connect(self._emit)
        self.modality_combo.currentIndexChanged.connect(self._emit)
        self.date_enabled.toggled.connect(self._on_date_toggle)
        self.date_from.dateChanged.connect(self._emit)
        self.date_to.dateChanged.connect(self._emit)
        self.reset_button.clicked.connect(self.reset)

    def _on_date_toggle(self, checked: bool) -> None:
        self.date_from.setEnabled(checked)
        self.date_to.setEnabled(checked)
        self._emit()

    def add_known_modality(self, modality: str) -> None:
        if not modality:
            return
        for i in range(self.modality_combo.count()):
            if self.modality_combo.itemData(i) == modality:
                return
        self.modality_combo.addItem(modality, modality)

    def reset(self) -> None:
        self.name_edit.clear()
        self.id_edit.clear()
        self.modality_combo.setCurrentIndex(0)
        self.date_enabled.setChecked(False)

    def _emit(self) -> None:
        self.filters_changed.emit(self.current_filters())

    def current_filters(self) -> dict:
        return {
            "name": self.name_edit.text().strip().lower(),
            "patient_id": self.id_edit.text().strip().lower(),
            "modality": self.modality_combo.currentData() or "",
            "date_enabled": self.date_enabled.isChecked(),
            "date_from": self.date_from.date().toString("yyyyMMdd"),
            "date_to": self.date_to.date().toString("yyyyMMdd"),
        }
