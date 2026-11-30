"""Separate transverse-plate pilot; no implicit conversion of frame projects."""
import csv
import json

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.collections import PolyCollection
from matplotlib.figure import Figure
from matplotlib.path import Path
from matplotlib.patches import Polygon
from PySide6.QtCore import QSaveFile, QIODevice, QThread, QTimer, Qt
from PySide6.QtGui import QUndoCommand, QUndoStack
from PySide6.QtWidgets import (QComboBox, QDialog, QFileDialog, QFormLayout, QFrame, QHBoxLayout,
                              QLabel, QLineEdit, QMessageBox, QPushButton, QSplitter,
                              QScrollArea, QStyle, QToolBar, QVBoxLayout, QWidget)

from .analysis_jobs import AnalysisWorker, AnalysisCancelled, CANCELLED, execute_analysis
from .plate_model import (PlateDefinition, EDGES, PLANES, build_plate, plate_geometry,
                          plate_analysis_child, plate_signature, select_plate_combination)
from .units import UNIT_SYSTEMS
from .theme import colors, style_axes


class PlateWorker(AnalysisWorker):
    def run(self):
        try:
            result = execute_analysis(self.project, self.progress.emit, self.cancelled, target=plate_analysis_child)
            self.finished.emit(result, "")
        except AnalysisCancelled:
            self.finished.emit(None, CANCELLED)
        except Exception as error:
            self.finished.emit(None, str(error))


class PlateEdit(QUndoCommand):
    def __init__(self, window, before, after):
        super().__init__("Change plate")
        self.window, self.before, self.after = window, before, after

    def undo(self):
        self.window.install(self.before, preserve_results=True)

    def redo(self):
        self.window.install(self.after, preserve_results=True)


class PlateWorkspace(QDialog):
    def __init__(self, parent=None, unit_system="imperial", definition=None):
        super().__init__(parent)
        self.setWindowTitle("Rectangular Plate (Experimental)")
        self.resize(1100, 760)
        self.definition = PlateDefinition.from_dict(definition.to_dict()) if definition else PlateDefinition(unit_system=unit_system)
        self.result, self.thread, self.worker, self.path = None, None, None, None
        self.inspector, self.probe_marker, self.probe_outline = None, None, None
        self.pending, self.loading = False, False
        self.saved = self.definition.to_dict()
        self.undo = QUndoStack(self)
        root = QVBoxLayout(self)
        toolbar = QToolBar()
        self.toolbar = toolbar
        root.addWidget(toolbar)
        for text, icon, callback in (("Open plate", QStyle.StandardPixmap.SP_DialogOpenButton, self.open_file),
                                     ("Save plate", QStyle.StandardPixmap.SP_DialogSaveButton, self.save_file)):
            action = toolbar.addAction(self.style().standardIcon(icon), text)
            action.setToolTip(text)
            action.triggered.connect(callback)
        for text, icon, action in (("Undo", QStyle.StandardPixmap.SP_ArrowBack, self.undo.createUndoAction(self, "Undo")),
                                  ("Redo", QStyle.StandardPixmap.SP_ArrowForward, self.undo.createRedoAction(self, "Redo"))):
            action.setIcon(self.style().standardIcon(icon))
            action.setToolTip(text)
            toolbar.addAction(action)
        self.export_action = toolbar.addAction("Export CSV", self.export_csv)
        self.export_action.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DialogSaveButton))
        self.export_action.setEnabled(False)
        self.inspect_action = toolbar.addAction("Inspect Results…", self.inspect_results)
        self.inspect_action.setEnabled(False)
        mesh_action = toolbar.addAction(self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogDetailedView), "Mesh Options", self.configure_mesh)
        mesh_action.setToolTip("Element family, placement, control lines and openings")
        self.loads_action = toolbar.addAction("Load Cases / Combinations…", self.configure_loading)
        splitter = QSplitter()
        root.addWidget(splitter, 1)
        self.controls = QWidget()
        form = QFormLayout(self.controls)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.form = form
        self.units_box = QComboBox()
        for key in ("imperial", "si", "si_mm", "imperial_ft"):
            self.units_box.addItem(UNIT_SYSTEMS[key].label, key)
        if unit_system not in ("imperial", "si", "si_mm", "imperial_ft"):
            self.units_box.addItem(UNIT_SYSTEMS[unit_system].label, unit_system)
        form.addRow("Units", self.units_box)
        self.mode_box = QComboBox()
        self.mode_box.setObjectName("plate_analysis_mode")
        self.mode_box.addItem("Transverse plate / mat foundation", "transverse")
        self.mode_box.addItem("In-plane shear wall (membrane)", "shear_wall")
        self.analysis_mode = self.mode_box
        form.addRow("Mode", self.mode_box)
        self.plane = QComboBox()
        self.plane.addItems(list(PLANES))
        form.addRow("Plane", self.plane)
        from .app import number
        self.fields = {}
        for key in ("width", "height", "thickness", "mesh_size", "E", "nu", "rho", "pressure", "load_factor", "subgrade_modulus"):
            widget = number(0, -1e12, 1e12, 8)
            widget.setObjectName("plate_" + key)
            self.fields[key] = widget
            form.addRow(key, widget)
            widget.valueChanged.connect(self.mark_pending)
        self.subgrade_mode = QComboBox()
        self.subgrade_mode.setObjectName("plate_subgrade_mode")
        self.subgrade_mode.addItem("Compression only (+normal)", "compression_only")
        self.subgrade_mode.addItem("Bilateral", "bilateral")
        self.subgrade_mode.currentIndexChanged.connect(self.mark_pending)
        form.addRow("Subgrade action", self.subgrade_mode)
        self.case = QLineEdit()
        self.case.setToolTip("Primary pressure case. Renaming updates named combination and self-weight references.")
        self.fields["load_factor"].setToolTip("Factor for the primary-case Plate combination. Named combinations have their own factors.")
        self.fields["pressure"].setToolTip("Primary-case pressure at local coordinate zero; linear profiles and end pressures are edited in Load Cases / Combinations.")
        self.fields["rho"].setToolTip("Material weight per unit volume (force/length³). Enable horizontal plate self-weight in Load Cases / Combinations.")
        self.fields["subgrade_modulus"].setToolTip("Winkler soil subgrade modulus ks (force/length³). Set > 0 for mat foundation / grade-supported plate analysis.")
        form.addRow("Load case", self.case)
        self.case.textChanged.connect(self.mark_pending)
        self.loading_summary = QLabel()
        self.loading_summary.setWordWrap(True)
        form.addRow("Load program", self.loading_summary)
        self.supports = {}
        for edge in EDGES:
            box = QComboBox()
            box.addItems(["Free", "Simply supported", "Clamped"])
            form.addRow(edge, box)
            box.currentTextChanged.connect(self.mark_pending)
            self.supports[edge] = box
        self.normal_label = QLabel()
        form.addRow("Positive pressure", self.normal_label)
        self.apply_button = QPushButton("Apply / Preview Mesh")
        self.apply_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload))
        self.apply_button.clicked.connect(self.apply)
        form.addRow(self.apply_button)
        row = QHBoxLayout()
        self.run_button, self.cancel_button = QPushButton("Analyze"), QPushButton("Cancel")
        self.run_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay))
        self.cancel_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserStop))
        self.run_button.clicked.connect(self.run_analysis)
        self.cancel_button.clicked.connect(lambda: self.worker.cancel() if self.worker else None)
        self.cancel_button.setEnabled(False)
        row.addWidget(self.run_button)
        form.addRow(row)
        self.control_scroll = QScrollArea()
        self.control_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.control_scroll.setWidgetResizable(True)
        self.control_scroll.setWidget(self.controls)
        splitter.addWidget(self.control_scroll)
        display = QWidget()
        layout = QVBoxLayout(display)
        self.combination = QComboBox()
        self.combination.setObjectName("plate_result_combination")
        self.combination.setAccessibleName("Solved plate combination")
        self.combination.currentTextChanged.connect(self.select_result_combination)
        layout.addWidget(self.combination)
        self.component = QComboBox()
        self.component.addItems(["Mesh", "Normal displacement", "Mx (element centre)",
                                 "My (element centre)", "Mxy (element centre)",
                                 "Qx (element centre)", "Qy (element centre)", "Applied pressure (element average)", "Recovered Qx (centre)", "Recovered Qy (centre)",
                                 "Soil bearing pressure",
                                 "Membrane Sx (element centre)", "Membrane Sy (element centre)", "Membrane Txy (element centre)",
                                 "In-plane vertical displacement"])
        self.component.setToolTip("Resultants follow the local x/y axes shown on the plot. "
                                 "Positive bending moments oppose positive curvature. "
                                 "Contours use unsmoothed element-centre values; sharp opening-corner peaks are mesh-sensitive.")
        self.component.currentIndexChanged.connect(self.draw)
        layout.addWidget(self.component)
        self.recovery_note = QLabel()
        self.recovery_note.setWordWrap(True)
        layout.addWidget(self.recovery_note)
        self.recovered_note=QLabel();self.recovered_note.setWordWrap(True);layout.addWidget(self.recovered_note)
        self.figure = Figure()
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.plot_toolbar = NavigationToolbar2QT(self.canvas, self)
        layout.addWidget(self.plot_toolbar)
        layout.addWidget(self.canvas, 1)
        self.canvas.mpl_connect("button_press_event", self.click_plot)
        splitter.addWidget(display)
        splitter.setSizes([310, 790])
        self.status = QLabel()
        self.status.setWordWrap(True)
        root.addWidget(self.status)
        root.addWidget(self.cancel_button)
        self.units_box.currentIndexChanged.connect(self.change_units)
        self.mode_box.currentIndexChanged.connect(self._on_mode_changed)
        self.plane.currentTextChanged.connect(self.mark_pending)
        self.install(self.definition.to_dict())

    def _sync_mode_widgets(self):
        is_wall = self.mode_box.currentData() == "shear_wall"
        self.fields["pressure"].setEnabled(not is_wall)
        self.fields["subgrade_modulus"].setEnabled(not is_wall)
        self.subgrade_mode.setEnabled(not is_wall)
        for box in self.supports.values():
            box.setEnabled(not is_wall)

    def _on_mode_changed(self, *_):
        self._sync_mode_widgets()
        self.mark_pending()

    def install(self, data, preserve_results=False):
        previous = self.result
        component = self.component.currentIndex()
        self.definition = PlateDefinition.from_dict(data)
        keep = preserve_results and previous is not None and previous["model_signature"] == plate_signature(self.definition)
        self.loading = True
        units = self.definition.units
        if self.units_box.findData(units.key) < 0:
            self.units_box.addItem(units.label, units.key)
        self.units_box.setCurrentIndex(self.units_box.findData(units.key))
        self.mode_box.setCurrentIndex(max(0, self.mode_box.findData(self.definition.analysis_mode)))
        self.plane.setCurrentText(self.definition.plane)
        labels = {"width": "Width", "height": "Height", "thickness": "Thickness", "mesh_size": "Mesh size",
                  "E": "Elastic modulus", "nu": "Poisson ratio", "rho": "Weight density",
                  "pressure": "Pressure at zero", "load_factor": "Plate factor", "subgrade_modulus": "Subgrade modulus"}
        for key, widget in self.fields.items():
            value = getattr(self.definition.material, key) if key in ("E", "nu", "rho") else getattr(self.definition, key)
            factor, label = self.quantity(key, units)
            widget.setValue(value * factor)
            widget.setProperty("canonical", value)
            widget.setProperty("initial", widget.value())
            self.form.labelForField(widget).setText(labels[key] + (f" ({label})" if label else ""))
        self.subgrade_mode.setCurrentIndex(max(0, self.subgrade_mode.findData(self.definition.subgrade_mode)))
        self.case.setText(self.definition.load_case)
        for edge, box in self.supports.items():
            box.setCurrentText(self.definition.edges[edge])
        _, _, axis, sign = PLANES[self.definition.plane]
        self.normal_label.setText(("+" if sign > 0 else "-") + "XYZ"[axis])
        weight = self.definition.self_weight_case or "Off"
        wall_info = f" | Stories: {len(self.definition.wall_stories)}, Wall loads: {len(self.definition.wall_loads)}" if self.definition.analysis_mode == "shear_wall" or self.definition.wall_stories else ""
        self.loading_summary.setText(f"{len(self.definition.load_cases)} pressure case(s), {len(self.definition.load_combinations)} combination(s)\nSelf-weight: {weight} | Linear profiles: {len(self.definition.pressure_profiles)} | Point loads: {len(self.definition.point_loads)}{wall_info}")
        self.pending, self.loading, self.result = False, False, previous if keep else None
        self._sync_mode_widgets()
        self.export_action.setEnabled(keep)
        self.update_combination_choices()
        self.component.setCurrentIndex(component if keep else 0)
        self.draw()

    @staticmethod
    def quantity(key, units):
        if key in ("width", "height", "thickness", "mesh_size"):
            return units.factor("length"), units.length
        if key == "E":
            return units.factor("stress"), units.stress
        if key in ("rho", "subgrade_modulus"):
            return units.factor("density"), units.density
        if key == "pressure":
            return units.force_factor / units.length_factor**2, units.force + "/" + units.length + "2"
        return 1, ""

    def mark_pending(self, *_):
        if self.loading:
            return
        self.pending, self.result = True, None
        self.update_combination_choices()
        self.export_action.setEnabled(False)
        self.component.setCurrentIndex(0)
        self.draw()
        self.status.setText("Unapplied changes | Results cleared")

    def candidate(self, *, allow_pending_loading=False, allow_pending_self_weight_plane=False):
        definition = PlateDefinition.from_dict(self.definition.to_dict())
        for key, widget in self.fields.items():
            widget.interpretText()
            factor, _ = self.quantity(key, self.definition.units)
            value = widget.property("canonical") if widget.value() == widget.property("initial") else widget.value() / factor
            if key in ("E", "nu", "rho") and value != getattr(definition.material, key):
                definition.material.preset = None
            setattr(definition.material if key in ("E", "nu", "rho") else definition, key, value)
        definition.analysis_mode = self.mode_box.currentData()
        definition.subgrade_mode = self.subgrade_mode.currentData()
        definition.plane = self.plane.currentText()
        if self.case.text() != definition.load_case:
            definition.rename_case(definition.load_case, self.case.text())
        definition.edges = {edge: box.currentText() for edge, box in self.supports.items()}
        if definition.analysis_mode == "shear_wall" and self.definition.analysis_mode == "transverse":
            definition.subgrade_modulus = 0.
            definition.self_weight_case = None
            definition.pressure = 0.
            definition.additional_pressures = {k: 0. for k in definition.additional_pressures}
            definition.pressure_profiles = {}
            definition.edges = dict.fromkeys(EDGES, "Free")
            if not definition.wall_supports:
                definition.wall_supports = [dict(elevation=0., x_start=0., x_end=definition.width)]
            if not definition.wall_stories:
                definition.wall_stories = [dict(name="Top", elevation=definition.height, x_start=0., x_end=definition.width)]
            if not definition.wall_loads:
                definition.wall_loads = [dict(story=definition.wall_stories[0]["name"], case=definition.load_case, kind="shear", magnitude=100.)]
        elif definition.analysis_mode == "transverse" and self.definition.analysis_mode == "shear_wall":
            definition.wall_supports, definition.wall_stories, definition.wall_loads = [], [], []
        allow_pending = allow_pending_loading or allow_pending_self_weight_plane
        if allow_pending:
            saved_weight_case = definition.self_weight_case
            saved_point_loads = definition.point_loads
            if definition.plane != "XZ" and definition.self_weight_case is not None:
                definition.self_weight_case = None
            if definition.point_loads and (
                definition.plane != self.definition.plane
                or definition.analysis_mode != self.definition.analysis_mode
            ):
                definition.point_loads = []
            definition.validate()
            definition.self_weight_case = saved_weight_case
            definition.point_loads = saved_point_loads
        else:
            definition.validate()
        return definition

    def apply(self):
        try:
            candidate = self.candidate()
            before, after = self.definition.to_dict(), candidate.to_dict()
            if before != after:
                self.undo.push(PlateEdit(self, before, after))
            else:
                self.pending = False
                self.draw()
            return True
        except ValueError as error:
            QMessageBox.warning(self, "Invalid Plate", str(error))
            return False

    def change_units(self, *_):
        if self.loading:
            return
        key = self.units_box.currentData()
        if not self.apply():
            self.loading = True
            self.units_box.setCurrentIndex(self.units_box.findData(self.definition.unit_system))
            self.loading = False
            return
        before = self.definition.to_dict()
        after = {**before, "unit_system": key}
        if before != after:
            self.undo.push(PlateEdit(self, before, after))

    def draw(self, *_):
        if not hasattr(self, "canvas"):
            return
        from .surface_results import QUAD_SHEAR_LIMITATION
        self.recovery_note.setText(QUAD_SHEAR_LIMITATION if self.definition.element_type == "Quad" else "")
        self.recovery_note.setVisible(self.definition.element_type == "Quad")
        for index in (5, 6):
            self.component.model().item(index).setEnabled(self.definition.element_type != "Quad")
            self.component.setItemData(index, QUAD_SHEAR_LIMITATION if self.definition.element_type == "Quad" else "Rect polynomial shear recovery", Qt.ItemDataRole.ToolTipRole)
        if self.definition.element_type == "Quad" and self.component.currentIndex() in (5,6):
            self.component.blockSignals(True)
            self.component.setCurrentIndex(1 if self.result is not None else 0)
            self.component.blockSignals(False)
        recovered=self.result.get('recovered_shear') if self.result is not None else None
        enabled=bool(recovered and recovered['available'] and self.definition.element_type=='Quad')
        for index in (8,9):
            self.component.model().item(index).setEnabled(enabled)
            self.component.setItemData(index,recovered['reason'] if recovered else 'Analyze an eligible thin Quad plate first',Qt.ItemDataRole.ToolTipRole)
        self.recovered_note.setVisible(self.definition.element_type=='Quad' and recovered is not None)
        self.recovered_note.setText((f"Recovered centre shear: {recovered['available']}/{recovered['total']} cells. {recovered['reason']}" if recovered else ''))
        if self.component.currentIndex() in (8,9) and not enabled:
            self.component.blockSignals(True);self.component.setCurrentIndex(1 if self.result is not None else 0);self.component.blockSignals(False)
        has_subgrade = self.definition.subgrade_modulus > 0
        self.component.model().item(10).setEnabled(has_subgrade)
        self.component.setItemData(10, "Element-average soil bearing pressure (positive in compression)" if has_subgrade else "Set a positive soil subgrade modulus ks to recover bearing pressure", Qt.ItemDataRole.ToolTipRole)
        if self.component.currentIndex() == 10 and not has_subgrade:
            self.component.blockSignals(True); self.component.setCurrentIndex(1 if self.result is not None else 0); self.component.blockSignals(False)
        is_wall = self.definition.analysis_mode == "shear_wall"
        self.component.setItemText(1, "In-plane lateral displacement" if is_wall else "Normal displacement")
        for idx in (2, 3, 4, 7):
            self.component.model().item(idx).setEnabled(not is_wall)
        self.component.setItemData(7, "Not used in in-plane shear wall mode" if is_wall else "Element-average applied transverse pressure", Qt.ItemDataRole.ToolTipRole)
        if self.component.currentIndex() in (2, 3, 4, 7) and is_wall:
            self.component.blockSignals(True); self.component.setCurrentIndex(1 if self.result is not None else 0); self.component.blockSignals(False)
        for idx in (11, 12, 13, 14):
            self.component.model().item(idx).setEnabled(is_wall)
            self.component.setItemData(idx, "In-plane shear wall membrane stress / displacement" if is_wall else "Switch Mode to In-plane shear wall (membrane)", Qt.ItemDataRole.ToolTipRole)
        if self.component.currentIndex() in (11, 12, 13, 14) and not is_wall:
            self.component.blockSignals(True); self.component.setCurrentIndex(1 if self.result is not None else 0); self.component.blockSignals(False)
        model = build_plate(self.definition)
        _, points, cells = plate_geometry(model, self.definition)
        units = self.definition.units
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        self.ax = ax
        self.probe_marker, self.probe_outline = None, None
        palette = colors()
        polygons = points[cells] * units.length_factor
        index = self.component.currentIndex()
        values, label = None, ""
        if index==7:
            from .plate_pressure import element_pressures
            combination=self.result['combination'] if self.result is not None else 'Plate'
            values=element_pressures(self.definition,points,cells,self.definition.load_combinations[combination])*units.factor('pressure')
            artist=PolyCollection(polygons,array=values,cmap='coolwarm');ax.add_collection(artist)
            peak=max(float(np.max(abs(values))),1e-15);artist.set_clim(-peak,peak)
            self.figure.colorbar(artist,ax=ax,label=units.pressure)
        elif self.result is not None and index in (8,9):
            recovered=self.result['recovered_shear'];column=index-8
            values=np.array([value[column] if value is not None else np.nan for value in recovered['values']])*units.factor('intensity')
            masked=np.ma.masked_invalid(values)
            artist=PolyCollection(polygons,array=masked,cmap='coolwarm');ax.add_collection(artist)
            peak=max(float(np.max(abs(values[np.isfinite(values)]))),1e-15);artist.set_clim(-peak,peak)
            self.figure.colorbar(artist,ax=ax,label=units.intensity)
        elif self.result is not None and index == 10:
            values = self.result["element_bearing_pressures"] * units.factor("pressure")
            artist = PolyCollection(polygons, array=values, cmap="coolwarm")
            ax.add_collection(artist)
            peak = max(float(np.max(np.abs(values))), 1e-15)
            artist.set_clim(-peak, peak)
            self.figure.colorbar(artist, ax=ax, label=units.pressure)
        elif self.result is not None and index in (11, 12, 13):
            values = self.result["membrane"][:, index - 11] * units.factor("stress")
            artist = PolyCollection(polygons, array=values, cmap="coolwarm")
            ax.add_collection(artist)
            peak = max(float(np.max(np.abs(values))), 1e-15)
            artist.set_clim(-peak, peak)
            self.figure.colorbar(artist, ax=ax, label=units.stress)
        elif self.result is not None and index == 14:
            values = self.result["displacement_v"] * units.length_factor
            triangles = np.vstack((cells[:, [0, 1, 2]], cells[:, [0, 2, 3]]))
            artist = ax.tripcolor(points[:, 0]*units.length_factor, points[:, 1]*units.length_factor,
                                  triangles, values, shading="gouraud", cmap="coolwarm")
            peak = max(float(np.max(np.abs(values))), 1e-15)
            artist.set_clim(-peak, peak)
            self.figure.colorbar(artist, ax=ax, label=units.length)
        elif self.result is not None and index:
            if index == 1:
                values = self.result["displacement"] * units.length_factor
                triangles = np.vstack((cells[:, [0, 1, 2]], cells[:, [0, 2, 3]]))
                artist = ax.tripcolor(points[:, 0]*units.length_factor, points[:, 1]*units.length_factor,
                                      triangles, values, shading="gouraud", cmap="coolwarm")
                label = units.length
            else:
                moment = index < 5
                values = self.result["moments" if moment else "shears"][:, index-2 if moment else index-5]
                values = values * units.factor("force" if moment else "intensity")
                artist = PolyCollection(polygons, array=values, cmap="coolwarm")
                ax.add_collection(artist)
                label = f"{units.moment}/{units.length}" if moment else units.intensity
            peak = max(float(np.max(np.abs(values))), 1e-15)
            artist.set_clim(-peak, peak)
            self.figure.colorbar(artist, ax=ax, label=label)
        ax.add_collection(PolyCollection(polygons, facecolors="none" if values is not None else palette["selection"],
                                         edgecolors=palette["muted"], linewidths=0.6))
        width, height = self.definition.width*units.length_factor, self.definition.height*units.length_factor
        edge_points = (((0, 0), (0, height)), ((width, 0), (width, height)),
                       ((0, 0), (width, 0)), ((0, height), (width, height)))
        if not is_wall:
            for edge, endpoints in zip(EDGES, edge_points):
                support = self.definition.edges[edge]
                if support != "Free":
                    xy = np.array(endpoints)
                    ax.plot(xy[:, 0], xy[:, 1], color=palette["support"], linewidth=3,
                            linestyle="-" if support == "Clamped" else "--")
        else:
            for sup in self.definition.wall_supports:
                y_s = sup["elevation"] * units.length_factor
                ax.plot([sup["x_start"] * units.length_factor, sup["x_end"] * units.length_factor],
                        [y_s, y_s], color=palette["support"], linewidth=3.5, linestyle="-")
            for story in self.definition.wall_stories:
                y_s = story["elevation"] * units.length_factor
                ax.plot([story["x_start"] * units.length_factor, story["x_end"] * units.length_factor],
                        [y_s, y_s], color=palette["accent"], linewidth=2., linestyle=":")
        u, v, _, _ = PLANES[self.definition.plane]
        ax.set_xlabel(f"Local x / Global {'XYZ'[u]} ({units.length})")
        ax.set_ylabel(f"Local y / Global {'XYZ'[v]} ({units.length})")
        title = self.component.currentText() + (" | DKMQ quads" if self.definition.element_type == "Quad" else " | Polynomial rectangles")
        if self.result is not None:
            title += f"\n{self.result['combination']} | Snapshot {self.result['snapshot_id']}"
        if index in (8,9):title+='\nSmoothed centre fit; blank cells are unavailable'
        if index==7:
            title+='\nCentroid pressure per element; refine varying profiles'
            if self.result is None:title+=' | Plate combination preview'
        ax.set_title(title)
        ax.autoscale()
        ax.set_aspect("equal")
        for axis in self.figure.axes:
            style_axes(axis)
        self.figure.tight_layout()
        self.inspect_action.setEnabled(self.result is not None)
        if self.inspector is not None:
            self.inspector.set_snapshot(self.result, units)
            self.draw_probe()
        self.canvas.draw_idle()
        if self.result is None:
            if is_wall:
                self.status.setText(f"{len(points)} nodes | {len(cells)} {self.definition.element_type} elements | In-plane shear wall | Out-of-plane motion restrained")
            else:
                self.status.setText(f"{len(points)} nodes | {len(cells)} {self.definition.element_type} elements | Transverse bending only | In-plane motion restrained")
        else:
            peak = max(abs(self.result["displacement"])) * units.length_factor
            reaction = self.result["reactions"].sum() * units.force_factor
            if is_wall:
                rigidity = self.result.get("wall_rigidity", 0.) * units.factor("stiffness")
                stiff_txt = f" | Rigidity {rigidity:.6g} {units.stiffness}" if rigidity > 0 else ""
                piers_txt = f" | {len(self.result.get('piers', ()))} pier(s), {len(self.result.get('coupling_beams', ()))} coupling beam(s)"
                self.status.setText(f"{len(cells)} {self.definition.element_type} elements | Max |lateral displacement| {peak:.6g} {units.length} | "
                                    f"Lateral reaction sum {reaction:.6g} {units.force}{stiff_txt}{piers_txt} | {self.result['combination']}: "
                                    + "; ".join(f"{case} x {factor:g}" for case, factor in self.result["factors"].items())
                                    + " | Force/moment equilibrium passed")
            else:
                self.status.setText(f"{len(cells)} {self.definition.element_type} elements | Max |normal displacement| {peak:.6g} {units.length} | "
                                    f"Normal reaction sum {reaction:.6g} {units.force} | {self.result['combination']}: "
                                    + "; ".join(f"{case} x {factor:g}" for case, factor in self.result["factors"].items())
                                    + " | Force/moment equilibrium passed")
                if max(abs(self.result["displacement"])) > self.definition.thickness / 2:
                    self.status.setText(self.status.text() + " | Large deflection: linear plate assumptions may be invalid")
                if self.definition.subgrade_modulus > 0:
                    bearing_peak = float(np.max(np.abs(self.result["nodal_bearing_pressure"]))) * units.factor("pressure")
                    self.status.setText(self.status.text() + f" | Max |bearing pressure| {bearing_peak:.6g} {units.pressure} | Active soil springs {self.result['active_soil_springs']}/{self.result['total_soil_springs']}")

    def inspect_results(self):
        if self.result is None:
            return
        if self.inspector is None:
            from .plate_inspection_dialog import PlateInspector
            self.inspector = PlateInspector(self)
            self.inspector.probe_changed.connect(self.draw_probe)
            self.inspector.finished.connect(self.draw_probe)
        self.inspector.set_snapshot(self.result, self.definition.units)
        self.inspector.show()
        self.inspector.raise_()
        self.draw_probe()

    def draw_probe(self, *_):
        for artist in (self.probe_marker, self.probe_outline):
            if artist is not None:
                artist.remove()
        self.probe_marker, self.probe_outline = None, None
        if self.result is not None and self.inspector is not None and self.inspector.isVisible() and self.inspector.probe_data:
            probe = self.inspector.probe_data
            index = self.result["element_names"].index(probe["element"])
            factor = self.definition.units.length_factor
            polygon = self.result["points"][self.result["cells"][index]]*factor
            self.probe_outline = Polygon(polygon, fill=False, edgecolor=colors()["highlight"], linewidth=2.)
            self.ax.add_patch(self.probe_outline)
            self.probe_marker, = self.ax.plot(*(np.array(probe["position"])*factor), marker="+", markersize=11,
                                            markeredgewidth=2., color=colors()["highlight"], linestyle="none")
        self.canvas.draw_idle()

    def click_plot(self, event):
        if self.result is None or event.inaxes is not self.ax or event.button != 1 or self.plot_toolbar.mode or event.xdata is None or event.ydata is None:
            return
        point = np.array((event.xdata, event.ydata))/self.definition.units.length_factor
        # Deterministic first owner at an interface; the element selector lets
        # the user explicitly inspect the other side. Holes have no owner.
        for index, cell in enumerate(self.result["cells"]):
            polygon = self.result["points"][cell]
            if Path(polygon).contains_point(point, radius=1e-10):
                self.inspect_results()
                xi = 2*(point[0]-polygon[0, 0])/(polygon[1, 0]-polygon[0, 0])-1
                eta = 2*(point[1]-polygon[0, 1])/(polygon[3, 1]-polygon[0, 1])-1
                self.inspector.select_probe(self.result["element_names"][index], float(np.clip(xi, -1, 1)), float(np.clip(eta, -1, 1)))
                break

    def configure_mesh(self):
        if self.thread is not None or not self.apply():
            return
        from .mesh_workspace import MeshWorkspace, transfer_rectangle
        dialog = MeshWorkspace(self, definition=self.definition.mesh_definition(), selection_only=True)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            candidate = PlateDefinition.from_dict(self.definition.to_dict())
            try:
                transfer_rectangle(dialog.definition, candidate)
                after = candidate.to_dict()
            except ValueError as error:
                QMessageBox.warning(self, "Plate Mesh Options", str(error))
                return
            self.undo.push(PlateEdit(self, self.definition.to_dict(), after))

    def configure_loading(self):
        if self.thread is not None:
            return
        pending_weight_plane = self.plane.currentText() != "XZ" and self.definition.self_weight_case is not None
        pending_point_load_switch = bool(self.definition.point_loads) and (
            self.plane.currentText() != self.definition.plane
            or self.mode_box.currentData() != self.definition.analysis_mode
        )
        if pending_weight_plane or pending_point_load_switch:
            try:
                draft = self.candidate(allow_pending_loading=True)
            except ValueError as error:
                QMessageBox.warning(self, "Invalid Plate", str(error))
                return
        else:
            if not self.apply():
                return
            draft = self.definition
        from .plate_loads import PlateLoadsDialog
        dialog = PlateLoadsDialog(self, draft)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            before, after = self.definition.to_dict(), dialog.definition.to_dict()
            if before != after:
                self.undo.push(PlateEdit(self, before, after))

    def update_combination_choices(self):
        self.combination.blockSignals(True)
        self.combination.clear()
        if self.result is not None:
            self.combination.addItems(list(self.result["solutions"]))
            self.combination.setCurrentText(self.result["combination"])
        self.combination.setEnabled(self.result is not None)
        self.combination.blockSignals(False)

    def select_result_combination(self, name):
        if self.result is None or not name:
            return
        self.result = select_plate_combination(self.result, name)
        self.draw()

    def run_analysis(self):
        if self.thread is not None or not self.apply():
            return
        self.result = None
        self.export_action.setEnabled(False)
        self.update_combination_choices()
        self.component.setCurrentIndex(0)
        self.draw()
        self.thread = QThread(self)
        self.worker = PlateWorker(PlateDefinition.from_dict(self.definition.to_dict()))
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.progress.connect(self.status.setText)
        self.worker.finished.connect(self.analysis_finished)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.analysis_stopped)
        self.controls.setEnabled(False)
        self.toolbar.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.thread.start()

    def analysis_finished(self, result, error):
        self.result = result
        self.update_combination_choices()
        self.export_action.setEnabled(result is not None)
        if error:
            self.status.setText(error)
            if error != CANCELLED:
                QMessageBox.warning(self, "Plate Analysis", error)
        else:
            self.component.setCurrentIndex(1)
            self.draw()

    def analysis_stopped(self):
        # finished precedes deferred worker cleanup; avoid a blocking destructor.
        if not self.thread.wait(0):
            QTimer.singleShot(10, self.analysis_stopped)
            return
        self.thread.deleteLater()
        self.thread, self.worker = None, None
        self.controls.setEnabled(True)
        self.toolbar.setEnabled(True)
        self.cancel_button.setEnabled(False)

    def confirm_discard(self):
        if self.pending or self.definition.to_dict() != self.saved:
            return QMessageBox.question(self, "Unsaved Plate", "Discard unsaved plate changes?",
                                        QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                                        QMessageBox.StandardButton.Cancel) == QMessageBox.StandardButton.Discard
        return True

    def open_file(self):
        if self.thread is not None or not self.confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Open Plate", "", "Plate (*.pyniteplate)")
        if not path:
            return
        try:
            definition = PlateDefinition.open(path)
            self.install(definition.to_dict())
            self.undo.clear()
            self.path, self.saved = path, definition.to_dict()
        except (ValueError, OSError) as error:
            QMessageBox.warning(self, "Open Plate", str(error))

    def save_file(self):
        if self.thread is not None or not self.apply():
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save Plate", self.path or "plate.pyniteplate", "Plate (*.pyniteplate)")
        if not path:
            return
        if not path.endswith(".pyniteplate"):
            path += ".pyniteplate"
        data = json.dumps(self.definition.to_dict(), indent=2).encode()
        file = QSaveFile(path)
        if not file.open(QIODevice.OpenModeFlag.WriteOnly) or file.write(data) != len(data) or not file.commit():
            QMessageBox.warning(self, "Save Plate", file.errorString())
            return
        self.path, self.saved = path, self.definition.to_dict()

    def export_csv(self):
        if self.result is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export Plate Nodes", "plate-nodes.csv", "CSV (*.csv)")
        if not path:
            return
        units = self.definition.units
        is_wall = self.definition.analysis_mode == "shear_wall"
        try:
            with open(path, "w", newline="") as stream:
                writer = csv.writer(stream)
                disp_u = self.result.get("displacement_u", np.zeros_like(self.result["displacement"]))
                disp_v = self.result.get("displacement_v", np.zeros_like(self.result["displacement"]))
                rxn_u = self.result.get("reactions_u", np.zeros_like(self.result["reactions"]))
                rxn_v = self.result.get("reactions_v", np.zeros_like(self.result["reactions"]))
                factors_str = "; ".join(f"{case}: {factor:g}" for case, factor in self.result["factors"].items())
                normal_str = ", ".join(f"{v:g}" for v in self.definition.normal)
                if is_wall:
                    writer.writerow(["Node", f"Local x ({units.length})", f"Local y ({units.length})",
                                     f"Lateral displacement u ({units.length})", f"Vertical displacement v ({units.length})",
                                     f"Horizontal reaction Rx ({units.force})", f"Vertical reaction Ry ({units.force})",
                                     "Combination", "Case factors", "Snapshot", "Analyzed UTC", "Model signature",
                                     "Global normal", f"Tributary area ({units.length}2)"])
                    for name, point, trib, u_val, v_val, ru_val, rv_val in zip(
                            self.result["names"], self.result["points"],
                            self.result["tributary_areas"], disp_u, disp_v, rxn_u, rxn_v):
                        writer.writerow([name, *(point*units.length_factor),
                                         u_val*units.length_factor, v_val*units.length_factor,
                                         ru_val*units.force_factor, rv_val*units.force_factor,
                                         self.result["combination"], factors_str,
                                         self.result["snapshot_id"], self.result["analyzed_at"],
                                         self.result["model_signature"], normal_str,
                                         trib*units.length_factor**2])
                else:
                    writer.writerow(["Node", f"Local x ({units.length})", f"Local y ({units.length})",
                                     f"Normal displacement ({units.length})", f"Normal reaction ({units.force})",
                                     "Combination", "Case factors", "Snapshot", "Analyzed UTC", "Model signature",
                                     "Global normal", "Self-weight case", "Pressure profiles (canonical kip/in2)", "Pressure representation",
                                     "Combined pressure at zero (kip/in2)", "dq/dlocal x (kip/in3)", "dq/dlocal y (kip/in3)",
                                     f"Tributary area ({units.length}2)", f"Soil bearing pressure ({units.pressure})", "Soil spring active",
                                     f"Lateral displacement u ({units.length})", f"Vertical displacement v ({units.length})",
                                     f"Horizontal reaction Rx ({units.force})", f"Vertical reaction Ry ({units.force})"])
                    for name, point, displacement, reaction, trib, bearing, active, u_val, v_val, ru_val, rv_val in zip(
                            self.result["names"], self.result["points"],
                            self.result["displacement"], self.result["reactions"],
                            self.result["tributary_areas"], self.result["nodal_bearing_pressure"],
                            self.result["soil_spring_active"], disp_u, disp_v, rxn_u, rxn_v):
                        writer.writerow([name, *(point*units.length_factor), displacement*units.length_factor,
                                         reaction*units.force_factor, self.result["combination"], factors_str,
                                         self.result["snapshot_id"], self.result["analyzed_at"], self.result["model_signature"],
                                         normal_str, self.definition.self_weight_case or "Off",
                                         json.dumps(self.definition.pressure_profiles,sort_keys=True),self.result["pressure_representation"],
                                         *self.result["pressure_coefficients"],
                                         trib*units.length_factor**2, bearing*units.factor("pressure"), bool(active),
                                         u_val*units.length_factor, v_val*units.length_factor,
                                         ru_val*units.force_factor, rv_val*units.force_factor])
        except OSError as error:
            QMessageBox.warning(self, "Export Plate", str(error))

    def reject(self):
        if self.thread is not None:
            self.worker.cancel()
            self.status.setText("Cancelling plate analysis; close again after it stops")
            return
        if self.confirm_discard():
            super().reject()

    def closeEvent(self, event):
        event.ignore()
        self.reject()
