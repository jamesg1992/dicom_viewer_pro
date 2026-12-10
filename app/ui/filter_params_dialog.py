"""Dialog per regolare i parametri (slider) di un plugin filtro prima di applicarlo."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from app.core.filters import FilterPlugin
from app.core.i18n import tr


class FilterParamsDialog(QDialog):
    def __init__(self, plugin: FilterPlugin, current_params: dict, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Parametri filtro: ") + plugin.name)
        self.setMinimumWidth(360)

        self._sliders: dict[str, QSlider] = {}

        layout = QVBoxLayout(self)
        form = QFormLayout()
        for p in plugin.parameters:
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setMinimum(p.minimum)
            slider.setMaximum(p.maximum)
            slider.setValue(int(current_params.get(p.name, p.default)))
            value_label = QLabel(str(slider.value()))
            value_label.setMinimumWidth(32)
            slider.valueChanged.connect(lambda v, lbl=value_label: lbl.setText(str(v)))
            row_layout.addWidget(slider, 1)
            row_layout.addWidget(value_label)
            form.addRow(p.label, row)
            self._sliders[p.name] = slider
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self) -> dict:
        return {name: slider.value() for name, slider in self._sliders.items()}
