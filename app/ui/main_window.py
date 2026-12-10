"""Finestra principale: assembla menu, toolbar, filtri, lista studi/serie e griglia di visualizzazione."""
from __future__ import annotations

import json
import os
from typing import Callable

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QAction, QActionGroup, QColor, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QColorDialog,
    QDockWidget,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QStatusBar,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from app.core.bulk_export import BulkExportThread, MultiSeriesBulkExportThread
from app.core.dicom_loader import ScanThread
from app.core.rtstruct import RTStructROI, RTStructureSet
from app.core.workers import BackgroundJobs
from app.core import exporters, naming
from app.core.settings import AppSettings
from app.models.series import DicomSeries, add_instance
from app.ui.file_list_widget import FileListWidget
from app.ui.filters_widget import FiltersWidget
from app.ui.report_dialog import ReportDialog
from app.ui.settings_dialog import SettingsDialog
from app.ui.viewer_widget import Tool
from app.ui.viewport_grid import ViewportGridWidget
from app.ui.viewport_widget import ViewportWidget
from app.ui import icons
from app.ui.theme import set_theme


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("DICOM Viewer Pro")
        self.resize(1400, 880)

        self._settings = AppSettings()

        self._jobs = BackgroundJobs(self)
        self._jobs.thumbnail_ready.connect(self._on_thumbnail_ready)
        self._jobs.job_error.connect(self._on_job_error)

        self._scan_thread: ScanThread | None = None
        self._bulk_thread: BulkExportThread | None = None
        self._multi_bulk_thread: MultiSeriesBulkExportThread | None = None
        self._series_registry: dict[str, DicomSeries] = {}
        self._icon_actions: list[tuple[QAction, Callable[[], object]]] = []
        self._rt_structure_sets: list[RTStructureSet] = []
        self._rt_visible: dict[int, bool] = {}  # id(roi) -> visibile

        icons.set_icon_color(self._settings.theme)

        self._build_ui()
        self._build_menu_and_toolbar()

    # ------------------------------------------------------------------- ui
    def _build_ui(self) -> None:
        self.viewports = ViewportGridWidget(self._jobs, self._settings)
        self.viewports.active_changed.connect(self._on_active_viewport_changed)
        self.viewports.measurements_changed.connect(self._refresh_measurements_list)
        self._wire_viewport(self.viewports.active())
        self.setCentralWidget(self.viewports)

        self.filters = FiltersWidget()
        self.filters.filters_changed.connect(self._on_filters_changed)
        filters_dock = QDockWidget("Filtri")
        filters_dock.setWidget(self.filters)
        filters_dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, filters_dock)

        self.file_list = FileListWidget()
        self.file_list.series_selected.connect(self._on_series_selected)
        self.file_list.bulk_export_requested.connect(self._on_list_bulk_export)
        list_dock = QDockWidget("Studi / Serie")
        list_dock.setWidget(self.file_list)
        list_dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, list_dock)

        self.info_label = QLabel("Apri un file, una cartella o un archivio ZIP per iniziare.")
        self.info_label.setWordWrap(True)
        self.info_label.setContentsMargins(10, 8, 10, 8)
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        info_dock = QDockWidget("Informazioni")
        info_dock.setWidget(self.info_label)
        info_dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, info_dock)

        measurements_panel = QWidget()
        measurements_layout = QVBoxLayout(measurements_panel)
        measurements_layout.setContentsMargins(8, 8, 8, 8)
        measurements_layout.setSpacing(6)
        self.measurements_list = QListWidget()
        self.measurements_list.setIconSize(QSize(14, 14))
        measurements_layout.addWidget(self.measurements_list, 1)
        measurements_buttons = QHBoxLayout()
        delete_measurement_btn = QPushButton("Elimina")
        delete_measurement_btn.clicked.connect(self._delete_selected_measurement)
        export_measurements_btn = QPushButton("Esporta...")
        export_measurements_btn.clicked.connect(self._export_measurements)
        measurements_buttons.addWidget(delete_measurement_btn)
        measurements_buttons.addWidget(export_measurements_btn)
        measurements_layout.addLayout(measurements_buttons)
        measurements_dock = QDockWidget("Misure e annotazioni")
        measurements_dock.setWidget(measurements_panel)
        measurements_dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, measurements_dock)

        self.rt_structures_list = QListWidget()
        self.rt_structures_list.setIconSize(QSize(14, 14))
        self.rt_structures_list.itemChanged.connect(self._on_rt_item_changed)
        self._set_rt_list_placeholder()
        rt_dock = QDockWidget("Strutture RT")
        rt_dock.setWidget(self.rt_structures_list)
        rt_dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, rt_dock)
        self.tabifyDockWidget(measurements_dock, rt_dock)
        measurements_dock.raise_()

        filters_dock.setMinimumWidth(260)
        list_dock.setMinimumWidth(260)
        info_dock.setMinimumWidth(240)
        measurements_dock.setMinimumWidth(240)
        self.splitDockWidget(info_dock, measurements_dock, Qt.Orientation.Vertical)
        self.resizeDocks([filters_dock, list_dock, info_dock], [260, 260, 240], Qt.Orientation.Horizontal)
        self.resizeDocks([info_dock, measurements_dock], [260, 240], Qt.Orientation.Vertical)

        status = QStatusBar()
        self.setStatusBar(status)
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(220)
        self.progress_bar.setVisible(False)
        status.addPermanentWidget(self.progress_bar)

    def _build_menu_and_toolbar(self) -> None:
        toolbar = QToolBar("Strumenti")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(22, 22))
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.addToolBar(toolbar)

        menu_bar = self.menuBar()

        # ---------------------------------------------------------------- File
        file_menu = menu_bar.addMenu("&File")
        open_file = self._make_action(icons.open_file_icon, "Apri file...")
        open_file.setShortcut(QKeySequence.StandardKey.Open)
        open_file.triggered.connect(self._open_file)
        open_folder = self._make_action(icons.open_folder_icon, "Apri cartella...")
        open_folder.triggered.connect(self._open_folder)
        open_zip = self._make_action(icons.open_archive_icon, "Apri archivio ZIP...")
        open_zip.triggered.connect(self._open_zip)
        file_menu.addAction(open_file)
        file_menu.addAction(open_folder)
        file_menu.addAction(open_zip)

        self.recent_menu = QMenu("Apri recenti", self)
        file_menu.addMenu(self.recent_menu)
        self._rebuild_recent_menu()

        file_menu.addSeparator()

        export_jpg = self._make_action(icons.export_icon, "Esporta immagine in JPG...")
        export_jpg.triggered.connect(self._export_jpg)
        export_png = self._make_action(icons.export_icon, "Esporta immagine in PNG (con misure)...")
        export_png.triggered.connect(self._export_png)
        export_dicom = self._make_action(icons.export_icon, "Esporta in DICOM...")
        export_dicom.triggered.connect(self._export_dicom)
        create_report = self._make_action(icons.export_icon, "Crea referto...")
        create_report.triggered.connect(self._create_report)
        export_bulk = self._make_action(icons.bulk_export_icon, "Esporta tutte le immagini della serie in JPG...")
        export_bulk.triggered.connect(self._export_bulk_jpg)
        file_menu.addAction(export_jpg)
        file_menu.addAction(export_png)
        file_menu.addAction(export_bulk)
        file_menu.addAction(export_dicom)
        file_menu.addAction(create_report)
        file_menu.addSeparator()

        exit_action = self._make_action(icons.exit_icon, "Esci")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        toolbar.addAction(open_folder)
        toolbar.addAction(create_report)
        toolbar.addSeparator()

        # ------------------------------------------------------------ Strumenti
        tools_menu = menu_bar.addMenu("&Strumenti")
        tool_group = QActionGroup(self)
        tool_group.setExclusive(True)

        nav_action = self._make_action(icons.navigate_icon, "Naviga")
        nav_action.setCheckable(True)
        nav_action.setShortcut(QKeySequence("N"))
        nav_action.setToolTip("Naviga: clic sinistro per spostare, destro per luminosità/contrasto (N)")
        nav_action.triggered.connect(lambda: self.viewports.set_tool(Tool.NAVIGATE))

        distance_action = self._make_action(icons.distance_icon, "Distanza")
        distance_action.setCheckable(True)
        distance_action.setShortcut(QKeySequence("D"))
        distance_action.setToolTip("Misura una distanza: clic e trascina (D)")
        distance_action.triggered.connect(lambda: self.viewports.set_tool(Tool.DISTANCE))

        area_action = self._make_action(icons.area_icon, "Area")
        area_action.setCheckable(True)
        area_action.setShortcut(QKeySequence("A"))
        area_action.setToolTip("Misura un'area rettangolare: clic e trascina (A)")
        area_action.triggered.connect(lambda: self.viewports.set_tool(Tool.AREA))

        annotation_action = self._make_action(icons.annotation_icon, "Annotazione")
        annotation_action.setCheckable(True)
        annotation_action.setShortcut(QKeySequence("T"))
        annotation_action.setToolTip("Aggiunge una nota di testo libera in un punto dell'immagine (T)")
        annotation_action.triggered.connect(lambda: self.viewports.set_tool(Tool.ANNOTATION))

        for a in (nav_action, distance_action, area_action, annotation_action):
            tool_group.addAction(a)
            tools_menu.addAction(a)
            toolbar.addAction(a)
        # Il check iniziale va impostato DOPO l'inserimento nel gruppo esclusivo:
        # altrimenti QActionGroup puo' scaricarlo quando le altre azioni vengono aggiunte.
        nav_action.setChecked(True)

        self.color_action = self._make_action(
            lambda: icons.color_swatch_icon(self.viewports.measurement_color()), "Colore"
        )
        self.color_action.setToolTip("Colore delle misure e annotazioni che disegnerai da ora in poi")
        self.color_action.triggered.connect(self._pick_measurement_color)
        tools_menu.addAction(self.color_action)
        toolbar.addAction(self.color_action)

        tools_menu.addSeparator()
        clear_measure = self._make_action(icons.clear_icon, "Pulisci")
        clear_measure.setToolTip("Cancella tutte le misure e annotazioni dell'immagine attiva")
        clear_measure.triggered.connect(self._clear_active_measurements)
        tools_menu.addAction(clear_measure)
        toolbar.addAction(clear_measure)
        toolbar.addSeparator()

        # ----------------------------------------------------------------- Vista
        view_menu = menu_bar.addMenu("&Vista")
        layout_group = QActionGroup(self)
        layout_group.setExclusive(True)

        layout_1x1 = self._make_action(icons.layout_1x1_icon, "1 immagine")
        layout_1x1.setCheckable(True)
        layout_1x1.setToolTip("Un solo riquadro di visualizzazione")
        layout_1x1.triggered.connect(lambda: self._set_layout(1, 1))

        layout_1x2 = self._make_action(icons.layout_1x2_icon, "2 affiancate")
        layout_1x2.setCheckable(True)
        layout_1x2.setToolTip("Due riquadri affiancati, per confrontare due immagini")
        layout_1x2.triggered.connect(lambda: self._set_layout(1, 2))

        layout_2x2 = self._make_action(icons.layout_2x2_icon, "4 riquadri")
        layout_2x2.setCheckable(True)
        layout_2x2.setToolTip("Quattro riquadri, per confrontare piu' immagini dello stesso studio")
        layout_2x2.triggered.connect(lambda: self._set_layout(2, 2))

        for a in (layout_1x1, layout_1x2, layout_2x2):
            layout_group.addAction(a)
            view_menu.addAction(a)
            toolbar.addAction(a)
        layout_1x1.setChecked(True)

        # ------------------------------------------------------------ Impostazioni
        settings_menu = menu_bar.addMenu("&Impostazioni")
        preferences_action = self._make_action(icons.settings_icon, "Preferenze...")
        preferences_action.triggered.connect(self._open_settings)
        settings_menu.addAction(preferences_action)

    def _make_action(self, icon_factory: Callable[[], object], text: str) -> QAction:
        action = QAction(icon_factory(), text, self)
        self._icon_actions.append((action, icon_factory))
        return action

    def _refresh_icons(self) -> None:
        icons.set_icon_color(self._settings.theme)
        for action, factory in self._icon_actions:
            action.setIcon(factory())

    # ------------------------------------------------------------- settings
    def _open_settings(self) -> None:
        dialog = SettingsDialog(self._settings, self)
        if dialog.exec() == SettingsDialog.DialogCode.Accepted:
            self.viewports.apply_settings()
            app = QApplication.instance()
            if app is not None:
                set_theme(app, self._settings.theme)
            self._refresh_icons()

    # --------------------------------------------------------------- layout
    def _set_layout(self, rows: int, cols: int) -> None:
        self.viewports.set_layout_grid(rows, cols)
        for vp in self.viewports.all_viewports():
            self._wire_viewport(vp)
        self._apply_rt_overlay_to_all_viewports()
        self._update_info_panel(self.viewports.active())

    def _wire_viewport(self, vp: ViewportWidget | None) -> None:
        if vp is None:
            return
        vp.window_changed.connect(self._on_window_changed)
        vp.series_changed.connect(lambda series, vp=vp: self._on_viewport_series_changed(vp, series))
        vp.context_menu_requested.connect(self._on_viewport_context_menu)

    def _on_viewport_context_menu(self, global_pos) -> None:
        vp = self.viewports.active()
        if vp is None:
            return
        menu = QMenu(self)
        has_series = vp.current_series is not None

        export_jpg = menu.addAction(icons.export_icon(), "Esporta immagine in JPG...")
        export_jpg.setEnabled(has_series)
        export_jpg.triggered.connect(self._export_jpg)

        export_png = menu.addAction(icons.export_icon(), "Esporta immagine in PNG (con misure)...")
        export_png.setEnabled(has_series)
        export_png.triggered.connect(self._export_png)

        export_bulk = menu.addAction(icons.bulk_export_icon(), "Esporta tutte le immagini della serie in JPG...")
        export_bulk.setEnabled(has_series)
        export_bulk.triggered.connect(self._export_bulk_jpg)

        export_dicom = menu.addAction(icons.export_icon(), "Esporta in DICOM...")
        export_dicom.setEnabled(has_series)
        export_dicom.triggered.connect(self._export_dicom)

        create_report = menu.addAction(icons.export_icon(), "Crea referto...")
        create_report.setEnabled(has_series)
        create_report.triggered.connect(self._create_report)

        menu.addSeparator()

        invert_action = menu.addAction("Inverti scala di grigi")
        invert_action.setCheckable(True)
        invert_action.setChecked(vp.viewer.is_inverted())
        invert_action.setEnabled(has_series)
        invert_action.triggered.connect(lambda checked: vp.viewer.set_invert(checked))

        fit_action = menu.addAction("Adatta alla finestra")
        fit_action.setEnabled(has_series)
        fit_action.triggered.connect(vp.viewer.fit_to_window)

        clear_action = menu.addAction(icons.clear_icon(), "Pulisci misure")
        clear_action.triggered.connect(self._clear_active_measurements)

        menu.exec(global_pos)

    def _on_viewport_series_changed(self, vp: ViewportWidget, series: DicomSeries) -> None:
        if vp is self.viewports.active():
            self._update_info_panel(vp)

    def _on_active_viewport_changed(self, vp: ViewportWidget) -> None:
        self._update_info_panel(vp)
        self._refresh_measurements_list()

    def _clear_active_measurements(self) -> None:
        vp = self.viewports.active()
        if vp is not None:
            vp.viewer.clear_measurements()

    # --------------------------------------------------------- misure/annotazioni
    def _refresh_measurements_list(self) -> None:
        self.measurements_list.clear()
        vp = self.viewports.active()
        if vp is None:
            return
        for m in vp.measurements():
            item = QListWidgetItem(icons.color_swatch_icon(m.color), f"{m.kind_label}: {m.text}")
            item.setData(Qt.ItemDataRole.UserRole, m.id)
            self.measurements_list.addItem(item)

    def _delete_selected_measurement(self) -> None:
        vp = self.viewports.active()
        item = self.measurements_list.currentItem()
        if vp is None or item is None:
            return
        measurement_id = item.data(Qt.ItemDataRole.UserRole)
        vp.remove_measurement(measurement_id)

    def _export_measurements(self) -> None:
        vp = self.viewports.active()
        if vp is None or not vp.measurements():
            QMessageBox.information(self, "Esporta misure", "Non ci sono misure o annotazioni da esportare.")
            return
        base = "misure"
        if vp.current_series is not None:
            instance, _ = vp.current_series.instance_and_frame_for(vp.current_frame_index)
            base = naming.suggest_basename(instance, vp.current_frame_index)
        suggested = os.path.join(self._settings.export_dir or "", f"{base}_misure.json")
        path, _ = QFileDialog.getSaveFileName(self, "Esporta misure e annotazioni", suggested, "JSON (*.json)")
        if not path:
            return
        data = [
            {"tipo": m.kind, "testo": m.text, "colore": m.color, "punti": m.points}
            for m in vp.measurements()
        ]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        self.statusBar().showMessage(f"Esportato: {path}", 5000)

    def _pick_measurement_color(self) -> None:
        current = QColor(self.viewports.measurement_color())
        color = QColorDialog.getColor(current, self, "Colore misure e annotazioni")
        if color.isValid():
            self.viewports.set_measurement_color(color.name())
            self.color_action.setIcon(icons.color_swatch_icon(color.name()))

    # -------------------------------------------------------------- opening
    def _open_file(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(self, "Apri file DICOM")
        if paths:
            self._start_scan(paths)

    def _open_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Apri cartella")
        if path:
            self._open_folder_path(path)

    def _open_folder_path(self, path: str) -> None:
        self._settings.add_recent_folder(path)
        self._settings.sync()
        self._rebuild_recent_menu()
        self._start_scan([path])

    def _rebuild_recent_menu(self) -> None:
        self.recent_menu.clear()
        folders = self._settings.recent_folders
        if not folders:
            empty = self.recent_menu.addAction("(nessuna cartella recente)")
            empty.setEnabled(False)
        else:
            for path in folders:
                action = self.recent_menu.addAction(path)
                action.triggered.connect(lambda checked=False, p=path: self._open_recent_folder(p))
            self.recent_menu.addSeparator()
            clear_action = self.recent_menu.addAction("Svuota elenco")
            clear_action.triggered.connect(self._clear_recent_folders)

    def _open_recent_folder(self, path: str) -> None:
        if not os.path.isdir(path):
            QMessageBox.warning(self, "Apri recenti", f"La cartella non e' piu' disponibile:\n{path}")
            self._settings.remove_recent_folder(path)
            self._settings.sync()
            self._rebuild_recent_menu()
            return
        self._open_folder_path(path)

    def _clear_recent_folders(self) -> None:
        self._settings.clear_recent_folders()
        self._settings.sync()
        self._rebuild_recent_menu()

    def _open_zip(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Apri archivio ZIP", filter="Archivi ZIP (*.zip)")
        if path:
            self._start_scan([path])

    def _start_scan(self, paths: list[str]) -> None:
        if self._scan_thread is not None and self._scan_thread.isRunning():
            self._scan_thread.stop()
            self._scan_thread.wait()

        self.file_list.clear()
        self._series_registry = {}
        self._rt_structure_sets = []
        self._rt_visible = {}
        self._set_rt_list_placeholder()
        self._apply_rt_overlay_to_all_viewports()
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)

        self._scan_thread = ScanThread(paths, self)
        self._scan_thread.instance_found.connect(self._on_instance_found)
        self._scan_thread.rtstruct_found.connect(self._on_rtstruct_found)
        self._scan_thread.progress.connect(self._on_scan_progress)
        self._scan_thread.finished_scan.connect(self._on_scan_finished)
        self._scan_thread.start()

    def _on_instance_found(self, instance) -> None:
        self.filters.add_known_modality(instance.modality)
        series, is_new = add_instance(instance, self._series_registry)
        self.file_list.add_or_update_series(series)
        if is_new:
            self._jobs.request_thumbnail(series.first, series.key, self._settings.thumbnail_size)

    def _on_scan_progress(self, current: int, total: int) -> None:
        if total:
            self.progress_bar.setMaximum(total)
            self.progress_bar.setValue(current)

    def _on_scan_finished(self, found: int) -> None:
        self.progress_bar.setVisible(False)
        self.statusBar().showMessage(f"Trovate {found} immagini DICOM.", 5000)

    # ------------------------------------------------------------- strutture RT
    def _set_rt_list_placeholder(self) -> None:
        self.rt_structures_list.blockSignals(True)
        self.rt_structures_list.clear()
        item = QListWidgetItem("(nessuna struttura RT caricata)")
        item.setFlags(Qt.ItemFlag.NoItemFlags)
        self.rt_structures_list.addItem(item)
        self.rt_structures_list.blockSignals(False)

    def _on_rtstruct_found(self, structure_set: RTStructureSet) -> None:
        self._rt_structure_sets.append(structure_set)
        for roi in structure_set.rois:
            self._rt_visible[id(roi)] = True
        self._rebuild_rt_structures_list()
        self._apply_rt_overlay_to_all_viewports()
        self.statusBar().showMessage(
            f"Strutture RT caricate da {structure_set.source_label}: {len(structure_set.rois)} ROI.", 5000
        )

    def _rebuild_rt_structures_list(self) -> None:
        self.rt_structures_list.blockSignals(True)
        self.rt_structures_list.clear()
        any_roi = False
        for structure_set in self._rt_structure_sets:
            for roi in structure_set.rois:
                any_roi = True
                item = QListWidgetItem(icons.color_swatch_icon(roi.color), roi.name)
                item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
                check = Qt.CheckState.Checked if self._rt_visible.get(id(roi), True) else Qt.CheckState.Unchecked
                item.setCheckState(check)
                item.setData(Qt.ItemDataRole.UserRole, id(roi))
                self.rt_structures_list.addItem(item)
        self.rt_structures_list.blockSignals(False)
        if not any_roi:
            self._set_rt_list_placeholder()

    def _on_rt_item_changed(self, item: QListWidgetItem) -> None:
        roi_id = item.data(Qt.ItemDataRole.UserRole)
        if roi_id is None:
            return
        self._rt_visible[roi_id] = item.checkState() == Qt.CheckState.Checked
        self._apply_rt_overlay_to_all_viewports()

    def _visible_rt_rois(self) -> list[RTStructROI]:
        rois: list[RTStructROI] = []
        for structure_set in self._rt_structure_sets:
            for roi in structure_set.rois:
                if self._rt_visible.get(id(roi), True):
                    rois.append(roi)
        return rois

    def _apply_rt_overlay_to_all_viewports(self) -> None:
        visible_rois = self._visible_rt_rois()
        for vp in self.viewports.all_viewports():
            vp.set_rt_rois(visible_rois)

    # ----------------------------------------------------------- thumbnails
    def _on_thumbnail_ready(self, key: str, pixmap) -> None:
        self.file_list.set_thumbnail(key, pixmap)

    def _on_job_error(self, message: str) -> None:
        self.statusBar().showMessage("Errore nel caricamento di un'immagine.", 5000)

    # ------------------------------------------------------------- filters
    def _on_filters_changed(self, filters: dict) -> None:
        self.file_list.set_filters(filters)

    # ---------------------------------------------------------- selection
    def _on_series_selected(self, series: DicomSeries) -> None:
        vp = self.viewports.active()
        if vp is not None:
            vp.load_series(series)

    def _update_info_panel(self, vp: ViewportWidget | None) -> None:
        series = vp.current_series if vp is not None else None
        if series is None:
            self.info_label.setText("Seleziona una serie dall'elenco a sinistra.")
            return
        inst = series.first
        lines = [
            f"Paziente: {inst.display_name}",
            f"ID: {inst.patient_id}",
            f"Data studio: {inst.study_date}",
            f"Modalita': {inst.modality}",
            f"Descrizione studio: {inst.study_description}",
            f"Descrizione serie: {inst.series_description}",
            f"Dimensioni: {inst.columns} x {inst.rows}",
        ]
        self.info_label.setText("\n".join(lines))

    def _on_window_changed(self, wc: float, ww: float) -> None:
        self.statusBar().showMessage(f"Finestra: centro {wc:.0f}  ampiezza {ww:.0f}", 2000)

    # --------------------------------------------------------------- export
    def _export_jpg(self) -> None:
        vp = self.viewports.active()
        if vp is None or vp.current_series is None:
            return
        image = vp.viewer.render_flat_image()
        if image.isNull():
            return
        instance, _ = vp.current_series.instance_and_frame_for(vp.current_frame_index)
        suggested = os.path.join(self._settings.export_dir or "", f"{naming.suggest_basename(instance, vp.current_frame_index)}.jpg")
        path, _ = QFileDialog.getSaveFileName(self, "Esporta JPG", suggested, "Immagini JPG (*.jpg)")
        if path:
            image.save(path, "JPG", quality=92)
            self.statusBar().showMessage(f"Esportato: {path}", 5000)

    def _export_png(self) -> None:
        vp = self.viewports.active()
        if vp is None or vp.current_series is None:
            return
        image = vp.viewer.render_flat_image()
        if image.isNull():
            return
        instance, _ = vp.current_series.instance_and_frame_for(vp.current_frame_index)
        suggested = os.path.join(self._settings.export_dir or "", f"{naming.suggest_basename(instance, vp.current_frame_index)}.png")
        path, _ = QFileDialog.getSaveFileName(self, "Esporta PNG", suggested, "Immagini PNG (*.png)")
        if path:
            image.save(path, "PNG")
            self.statusBar().showMessage(f"Esportato: {path}", 5000)

    def _export_dicom(self) -> None:
        vp = self.viewports.active()
        if vp is None or vp.current_series is None:
            return
        instance, _ = vp.current_series.instance_and_frame_for(vp.current_frame_index)
        suggested = os.path.join(self._settings.export_dir or "", f"{naming.suggest_basename(instance, vp.current_frame_index)}.dcm")
        path, _ = QFileDialog.getSaveFileName(self, "Esporta DICOM", suggested, "File DICOM (*.dcm)")
        if path:
            exporters.export_dicom(instance, path)
            self.statusBar().showMessage(f"Esportato: {path}", 5000)

    def _create_report(self) -> None:
        vp = self.viewports.active()
        if vp is None or vp.current_series is None:
            QMessageBox.information(self, "Crea referto", "Seleziona prima una serie da inserire nel referto.")
            return
        dialog = ReportDialog(self.viewports.all_viewports(), self._settings, self)
        dialog.exec()

    def _export_bulk_jpg(self) -> None:
        vp = self.viewports.active()
        if vp is None or vp.current_series is None:
            QMessageBox.information(self, "Esporta tutte le immagini", "Seleziona prima una serie da esportare.")
            return
        dest_dir = QFileDialog.getExistingDirectory(
            self, "Cartella di destinazione per l'esportazione massiva", self._settings.export_dir
        )
        if not dest_dir:
            return
        self._settings.export_dir = dest_dir
        self._settings.sync()

        self._bulk_thread = BulkExportThread(vp.current_series, dest_dir, self)
        self._bulk_thread.progress.connect(self._on_bulk_progress)
        self._bulk_thread.finished_export.connect(self._on_bulk_finished)
        self._bulk_thread.item_error.connect(lambda msg: self.statusBar().showMessage(msg, 4000))
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self._bulk_thread.start()

    def _on_bulk_progress(self, current: int, total: int) -> None:
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(current)

    def _on_bulk_finished(self, count: int, dest_dir: str) -> None:
        self.progress_bar.setVisible(False)
        self.statusBar().showMessage(f"Esportate {count} immagini in {dest_dir}", 6000)

    def _on_list_bulk_export(self, series_list: list[DicomSeries]) -> None:
        if not series_list:
            return
        dest_dir = QFileDialog.getExistingDirectory(
            self, "Cartella di destinazione per l'esportazione massiva", self._settings.export_dir
        )
        if not dest_dir:
            return
        self._settings.export_dir = dest_dir
        self._settings.sync()

        self._multi_bulk_thread = MultiSeriesBulkExportThread(series_list, dest_dir, self)
        self._multi_bulk_thread.series_progress.connect(self._on_multi_bulk_progress)
        self._multi_bulk_thread.finished_all.connect(self._on_multi_bulk_finished)
        self._multi_bulk_thread.item_error.connect(lambda msg: self.statusBar().showMessage(msg, 4000))
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self._multi_bulk_thread.start()

    def _on_multi_bulk_progress(self, series_index: int, series_total: int, image: int, image_total: int) -> None:
        self.progress_bar.setMaximum(image_total)
        self.progress_bar.setValue(image)
        self.statusBar().showMessage(f"Esportazione serie {series_index}/{series_total}  —  immagine {image}/{image_total}")

    def _on_multi_bulk_finished(self, count_images: int, count_series: int, dest_dir: str) -> None:
        self.progress_bar.setVisible(False)
        self.statusBar().showMessage(
            f"Esportate {count_images} immagini da {count_series} serie in {dest_dir}", 6000
        )
