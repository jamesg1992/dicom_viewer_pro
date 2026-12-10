"""Albero Studio > Serie delle immagini DICOM caricate, con thumbnail e filtro multi-criterio.

Raggruppare per studio evita che la lista diventi un unico elenco piatto e confuso
quando sono caricati molti studi insieme (pazienti diversi, esami diversi).
"""
from __future__ import annotations

from PySide6.QtCore import QModelIndex, QSize, QSortFilterProxyModel, Qt, Signal
from PySide6.QtGui import QFont, QIcon, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QAbstractItemView, QLabel, QMenu, QTreeView, QVBoxLayout, QWidget

from app.core import i18n
from app.core.i18n import tr
from app.models.series import DicomSeries
from app.ui import icons

KEY_ROLE = Qt.ItemDataRole.UserRole + 1
SERIES_ROLE = Qt.ItemDataRole.UserRole + 2


class SeriesFilterProxy(QSortFilterProxyModel):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._filters: dict = {}
        self.setRecursiveFilteringEnabled(True)

    def set_filters(self, filters: dict) -> None:
        self._filters = filters
        self.invalidateFilter()

    def filterAcceptsRow(self, source_row: int, source_parent: QModelIndex) -> bool:
        if not self._filters:
            return True
        model = self.sourceModel()
        index = model.index(source_row, 0, source_parent)
        series: DicomSeries = model.data(index, SERIES_ROLE)
        if series is None:
            # riga di testata studio: la visibilita' la decide il filtro ricorsivo
            # in base alle serie figlie, quindi qui non va scartata a priori.
            return True
        inst = series.first
        f = self._filters
        if f.get("name") and f["name"] not in inst.patient_name.lower():
            return False
        if f.get("patient_id") and f["patient_id"] not in inst.patient_id.lower():
            return False
        if f.get("modality") and inst.modality != f["modality"]:
            return False
        if f.get("date_enabled"):
            d = inst.study_date
            if d:
                if not (f["date_from"] <= d <= f["date_to"]):
                    return False
        return True


class FileListWidget(QWidget):
    series_selected = Signal(object)  # DicomSeries
    bulk_export_requested = Signal(list)  # list[DicomSeries], dal menu contestuale

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.model = QStandardItemModel(self)
        self.proxy = SeriesFilterProxy(self)
        self.proxy.setSourceModel(self.model)

        self.view = QTreeView()
        self.view.setModel(self.proxy)
        self.view.setHeaderHidden(True)
        self.view.setIndentation(14)
        self.view.setIconSize(QSize(80, 80))
        self.view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.view.setUniformRowHeights(False)
        self.view.setAnimated(True)
        self.view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.view.customContextMenuRequested.connect(self._on_context_menu)

        self.summary_label = QLabel("")
        self.summary_label.setObjectName("SummaryLabel")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.addWidget(self.summary_label)
        layout.addWidget(self.view)

        self._study_items: dict[str, QStandardItem] = {}
        self._series_items: dict[str, QStandardItem] = {}
        self._study_uids: set[str] = set()
        self.view.selectionModel().currentChanged.connect(self._on_current_changed)
        # 'clicked' copre anche il caso in cui si clicca una serie gia' "corrente"
        # (es. dopo un cambio di layout multi-immagine): currentChanged da solo non
        # scatta se l'indice selezionato non cambia, lasciando il riquadro vuoto.
        self.view.clicked.connect(self._on_item_clicked)

    def set_filters(self, filters: dict) -> None:
        self.proxy.set_filters(filters)

    def clear(self) -> None:
        self.model.clear()
        self._study_items.clear()
        self._series_items.clear()
        self._study_uids.clear()
        self._update_summary()

    def add_or_update_series(self, series: DicomSeries) -> QStandardItem:
        inst = series.first
        study_uid = inst.study_instance_uid or inst.study_description or series.key
        study_item = self._study_items.get(study_uid)
        is_new_study = study_item is None
        if is_new_study:
            study_item = QStandardItem("")
            study_item.setEditable(False)
            study_item.setSelectable(False)
            font = QFont()
            font.setBold(True)
            study_item.setFont(font)
            self.model.appendRow(study_item)
            self._study_items[study_uid] = study_item

        item = self._series_items.get(series.key)
        text = self._item_text(series)
        if item is None:
            item = QStandardItem(text)
            item.setEditable(False)
            item.setData(series.key, KEY_ROLE)
            item.setData(series, SERIES_ROLE)
            item.setToolTip(text)
            study_item.appendRow(item)
            self._series_items[series.key] = item
        else:
            item.setText(text)
            item.setToolTip(text)
            item.setData(series, SERIES_ROLE)

        study_item.setText(self._study_text(series, study_item.rowCount()))
        if is_new_study:
            self.view.expand(self.proxy.mapFromSource(study_item.index()))

        self._study_uids.add(study_uid)
        self._update_summary()
        return item

    def set_thumbnail(self, key: str, pixmap) -> None:
        item = self._series_items.get(key)
        if item is not None:
            item.setIcon(QIcon(pixmap))

    def _update_summary(self) -> None:
        n_studies = len(self._study_uids)
        n_series = len(self._series_items)
        if n_series == 0:
            self.summary_label.setText(tr("Nessuno studio caricato"))
        elif i18n.current_language() == "en":
            studies_word = "study" if n_studies == 1 else "studies"
            self.summary_label.setText(f"{n_studies} {studies_word} · {n_series} series")
        else:
            studies_word = "studio" if n_studies == 1 else "studi"
            self.summary_label.setText(f"{n_studies} {studies_word} · {n_series} serie")

    @staticmethod
    def _study_text(series: DicomSeries, series_count: int) -> str:
        inst = series.first
        name = inst.display_name
        parts = [p for p in (inst.modality, inst.study_date, inst.study_description) if p]
        header = f"{name}  —  " + "  ·  ".join(parts) if parts else name
        if i18n.current_language() == "en":
            suffix = "1 series" if series_count == 1 else f"{series_count} series"
        else:
            suffix = "1 serie" if series_count == 1 else f"{series_count} serie"
        return f"{header}  ({suffix})"

    @staticmethod
    def _item_text(series: DicomSeries) -> str:
        inst = series.first
        name = inst.display_name
        date = inst.study_date
        return f"{name}\n{inst.modality}  {date}\n{series.label}"

    def _on_current_changed(self, current: QModelIndex, _previous: QModelIndex) -> None:
        if not current.isValid():
            return
        series = self.proxy.data(current, SERIES_ROLE)
        if series is not None:
            self.series_selected.emit(series)

    def _on_item_clicked(self, index: QModelIndex) -> None:
        if not index.isValid():
            return
        series = self.proxy.data(index, SERIES_ROLE)
        if series is not None:
            self.series_selected.emit(series)

    def selected_series(self) -> list[DicomSeries]:
        result: list[DicomSeries] = []
        seen: set[str] = set()
        for index in self.view.selectionModel().selectedRows():
            series = self.proxy.data(index, SERIES_ROLE)
            if series is not None and series.key not in seen:
                seen.add(series.key)
                result.append(series)
        return result

    def _on_context_menu(self, pos) -> None:
        index = self.view.indexAt(pos)
        if index.isValid() and not self.view.selectionModel().isSelected(index):
            series = self.proxy.data(index, SERIES_ROLE)
            if series is not None:
                self.view.setCurrentIndex(index)

        series_list = self.selected_series()
        if not series_list:
            return

        menu = QMenu(self)
        if len(series_list) == 1:
            label = tr("Esporta tutte le immagini della serie in JPG...")
        elif i18n.current_language() == "en":
            label = f"Export all images of the {len(series_list)} selected series as JPG..."
        else:
            label = f"Esporta tutte le immagini delle {len(series_list)} serie selezionate in JPG..."
        export_action = menu.addAction(icons.bulk_export_icon(), label)
        export_action.triggered.connect(lambda: self.bulk_export_requested.emit(series_list))
        menu.exec(self.view.viewport().mapToGlobal(pos))
