"""Temi (scuro/chiaro) applicati all'intera applicazione."""
from __future__ import annotations

import re

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

STYLESHEET_DARK = """
* {
    outline: none;
}
QMainWindow, QDialog {
    background: #1b1d22;
}
QWidget {
    background: #1b1d22;
    color: #e6e8ec;
    font-size: 13px;
}
QMenuBar {
    background: #202229;
    border-bottom: 1px solid #2d3038;
    padding: 2px 4px;
}
QMenuBar::item {
    padding: 6px 12px;
    border-radius: 4px;
    background: transparent;
}
QMenuBar::item:selected {
    background: #2b3d52;
    color: #ffffff;
}
QMenu {
    background: #23252c;
    border: 1px solid #343842;
    padding: 4px;
}
QMenu::item {
    padding: 6px 24px 6px 10px;
    border-radius: 4px;
}
QMenu::item:selected {
    background: #3a6ea5;
    color: #ffffff;
}
QMenu::separator {
    height: 1px;
    background: #343842;
    margin: 4px 6px;
}
QToolBar {
    background: #202229;
    border: none;
    border-bottom: 1px solid #2d3038;
    padding: 4px 6px;
    spacing: 4px;
}
QToolButton {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 5px;
    padding: 5px 8px;
}
QToolButton:hover {
    background: #2a2d36;
    border: 1px solid #3a3e4a;
}
QToolButton:checked {
    background: #2b5a8c;
    border: 1px solid #3f7cb8;
    color: #ffffff;
}
QStatusBar {
    background: #202229;
    border-top: 1px solid #2d3038;
}
QDockWidget {
    titlebar-close-icon: none;
    color: #e6e8ec;
}
QDockWidget::title {
    background: #23252c;
    padding: 6px 8px;
    border-bottom: 1px solid #343842;
    font-weight: 600;
}
QLabel#SectionLabel {
    color: #9aa2b1;
    font-weight: 600;
    text-transform: uppercase;
    font-size: 11px;
    padding: 2px 0;
}
QLabel#SummaryLabel {
    color: #b7bdc9;
    font-size: 12px;
    padding: 4px 2px 8px 2px;
}
QLineEdit, QDateEdit, QComboBox, QSpinBox {
    background: #24262d;
    border: 1px solid #343842;
    border-radius: 5px;
    padding: 5px 7px;
    selection-background-color: #3a6ea5;
}
QLineEdit:focus, QDateEdit:focus, QComboBox:focus, QSpinBox:focus {
    border: 1px solid #4da3ff;
}
QComboBox::drop-down {
    border: none;
    width: 20px;
}
QComboBox::down-arrow {
    width: 0;
    height: 0;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid #9aa2b1;
    margin-right: 6px;
}
QPushButton {
    background: #2a2d36;
    border: 1px solid #3a3e4a;
    border-radius: 5px;
    padding: 6px 12px;
}
QPushButton:hover {
    background: #333744;
    border: 1px solid #4da3ff;
}
QPushButton:pressed {
    background: #24262d;
}
QCheckBox::indicator {
    width: 15px;
    height: 15px;
    border-radius: 3px;
    border: 1px solid #454a56;
    background: #24262d;
}
QCheckBox::indicator:checked {
    background: #4da3ff;
    border: 1px solid #4da3ff;
}
QListView {
    background: #1e2026;
    border: none;
    padding: 4px;
}
QListView::item {
    border-radius: 6px;
    padding: 6px;
    margin: 2px 0;
}
QListView::item:hover {
    background: #262a33;
}
QListView::item:selected {
    background: #2b5a8c;
    color: #ffffff;
}
QSlider::groove:horizontal {
    height: 5px;
    background: #2a2d36;
    border-radius: 2px;
}
QSlider::sub-page:horizontal {
    background: #4da3ff;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    width: 15px;
    margin: -6px 0;
    border-radius: 7px;
    background: #e6e8ec;
}
QScrollBar:vertical, QScrollBar:horizontal {
    background: #1b1d22;
    width: 11px;
    height: 11px;
    margin: 0;
}
QScrollBar::handle {
    background: #3a3e4a;
    border-radius: 5px;
    min-height: 24px;
    min-width: 24px;
}
QScrollBar::handle:hover {
    background: #4a4f5e;
}
QScrollBar::add-line, QScrollBar::sub-line {
    height: 0;
    width: 0;
}
QProgressBar {
    background: #24262d;
    border: 1px solid #343842;
    border-radius: 5px;
    text-align: center;
    height: 14px;
}
QProgressBar::chunk {
    background: #4da3ff;
    border-radius: 4px;
}
QGraphicsView {
    border: none;
    background: #000000;
}
QSplitter::handle {
    background: #1b1d22;
}
QToolTip {
    background: #23252c;
    color: #e6e8ec;
    border: 1px solid #343842;
    padding: 4px 6px;
}
"""

_DARK_TO_LIGHT = {
    "#1b1d22": "#f2f3f5",
    "#1e2026": "#e9eaed",
    "#202229": "#e3e5e9",
    "#23252c": "#ffffff",
    "#24262d": "#ffffff",
    "#262a33": "#eef0f3",
    "#2a2d36": "#e3e5e9",
    "#2b3d52": "#cfe3ff",
    "#2b5a8c": "#4da3ff",
    "#2d3038": "#d7dae0",
    "#333744": "#dbe6f5",
    "#343842": "#c7cbd4",
    "#3a3e4a": "#c7cbd4",
    "#3a6ea5": "#4da3ff",
    "#454a56": "#b7bcc6",
    "#4a4f5e": "#9aa2b1",
    "#9aa2b1": "#5a6170",
    "#b7bdc9": "#4a5160",
    "#e6e8ec": "#1c1e24",
}
# Un singolo giro di .replace() incatenati farebbe ricolorare anche i colori
# chiari appena scritti (es. "#4a4f5e"->"#9aa2b1" seguito da "#9aa2b1"->"#5a6170"
# finirebbe per cambiare anche il primo): si sostituisce tutto in un solo passaggio.
_DARK_COLOR_RE = re.compile("|".join(re.escape(k) for k in _DARK_TO_LIGHT))
STYLESHEET_LIGHT = _DARK_COLOR_RE.sub(lambda m: _DARK_TO_LIGHT[m.group(0)], STYLESHEET_DARK)

_THEMES = {"dark": STYLESHEET_DARK, "light": STYLESHEET_LIGHT}


def apply_theme(app: QApplication, theme: str = "dark") -> None:
    app.setStyle("Fusion")
    font = QFont("Segoe UI", 9)
    app.setFont(font)
    set_theme(app, theme)


def set_theme(app: QApplication, theme: str) -> None:
    app.setStyleSheet(_THEMES.get(theme, STYLESHEET_DARK))
    # app.setStyleSheet() da solo non ridipinge i widget gia' visibili (es. le
    # dock gia' aperte restano col tema vecchio): bisogna forzare un repolish.
    for widget in app.allWidgets():
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.update()
