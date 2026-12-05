"""Standalone curved-shell analysis workspace; no implicit conversion of frame projects."""
from dataclasses import replace
import json
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from PySide6.QtCore import QIODevice, QSaveFile, QThread, QTimer, Qt
from PySide6.QtGui import QUndoCommand, QUndoStack
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QStyle,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from pynitegui import __version__

from .analysis_jobs import AnalysisCancelled, AnalysisWorker, CANCELLED, execute_analysis
from .plot_export import SnapshotPlotToolbar
from .shell_inspection import PROFILE_QUANTITIES, meridional_profile, write_shell_nodes_csv
from .shell_model import (
    ANNULAR_SHAPES,
    COUNT_KEYS,
    MAX_SHELL_ELEMENTS,
    RING_SUPPORT_DESCRIPTIONS,
    RING_SUPPORT_TYPES,
    SHAPE_RINGS,
    SHELL_PARAMETERS,
    SHELL_SHAPES,
    SHELL_SHAPE_LABELS,
    ShellDefinition,
    build_shell,
    default_supports,
    select_shell_combination,
    shell_analysis_child,
    shell_axial_bounds,
    shell_geometry,
    shell_signature,
    shell_target_pressure,
)
from .surface_results import QUAD_SHEAR_LIMITATION
from .theme import colors, style_axes
from .units import UNIT_SYSTEMS


SHELL_COMPONENTS = (
    ("Mesh", "mesh", None),
    ("Displacement magnitude |u|", "u_mag", "length"),
    ("Radial displacement u_r", "u_r", "length"),
    ("Axial displacement u_s", "u_s", "length"),
    ("Membrane Sx (hoop / local x)", "Sx", "stress"),
    ("Membrane Sy (meridional / local y)", "Sy", "stress"),
    ("Membrane Txy (shear)", "Txy", "stress"),
    ("Moment Mx", "Mx", "surface_moment"),
    ("Moment My", "My", "surface_moment"),
    ("Twisting Mxy", "Mxy", "surface_moment"),
    ("Applied pressure", "pressure", "pressure"),
    ("Qx / Qy (unavailable)", "shear_unavailable", None),
)

_RING_ONLY_SHAPES = ("cylinder_ring", "annulus_ring", "annulus_transition")

_PARAMETER_LABELS = {
    "radius": "Radius",
    "height": "Height",
    "large_radius": "Large radius",
    "small_radius": "Small radius",
    "outer_radius": "Outer radius",
    "inner_radius": "Inner radius",
    "hopper_radius": "Hopper radius",
    "shell_height": "Shell height",
    "hopper_height": "Hopper height",
    "num_elements": "Circumferential divisions",
    "num_quads": "Circumferential divisions",
    "num_inner_quads": "Inner circumferential divisions",
}

_PRESSURE_KIND_LABELS = (
    ("Uniform", "uniform"),
    ("Hydrostatic", "hydrostatic"),
    ("Linear axial", "linear_axial"),
)


def _clone_shell_definition(definition):
    return replace(
        definition,
        parameters=dict(definition.parameters),
        material=replace(definition.material),
        origin=list(definition.origin),
        supports=dict(definition.supports),
        pressure_cases={k: dict(v) for k, v in definition.pressure_cases.items()},
        combinations={k: dict(v) for k, v in definition.combinations.items()},
    )


def _quantity_unit(units, quantity):
    if quantity == "surface_moment":
        return units.force_factor, f"{units.moment}/{units.length}"
    if quantity == "length":
        return units.length_factor, units.length
    if quantity == "stress":
        return units.factor("stress"), units.stress
    if quantity == "pressure":
        return units.factor("pressure"), units.pressure
    return 1.0, ""


def _primary_pressure_summary(definition):
    units = definition.units
    lf = units.length_factor
    pf = units.factor("pressure")
    df = units.factor("density")
    spec = definition.pressure_cases[definition.load_case]
    kind = spec["kind"]
    if kind == "uniform":
        primary = f"{definition.load_case}: uniform {spec['pressure'] * pf:+.6g} {units.pressure}"
    elif kind == "hydrostatic":
        clip = "clipped >=0" if spec.get("clip_zero", False) else "signed"
        primary = (
            f"{definition.load_case}: hydrostatic gamma={spec['fluid_density'] * df:.6g} {units.density}, "
            f"fill s={spec['fill_level'] * lf:.6g} {units.length} ({clip})"
        )
    else:
        s_min, s_max = shell_axial_bounds(definition)
        primary = (
            f"{definition.load_case}: linear {spec['start_pressure'] * pf:+.6g} -> "
            f"{spec['end_pressure'] * pf:+.6g} {units.pressure} "
            f"(s=[{s_min * lf:.6g}, {s_max * lf:.6g}] {units.length})"
        )
    weight = (
        f"{definition.self_weight_case} × {definition.self_weight_factor:g}"
        if definition.self_weight_case is not None
        else "Off"
    )
    return (
        f"{primary}\n"
        f"{len(definition.load_cases)} case(s), {len(definition.load_combinations)} combination(s) | "
        f"Self-weight (-Y): {weight}"
    )


class ShellWorker(AnalysisWorker):
    def run(self):
        try:
            result = execute_analysis(
                self.project,
                self.progress.emit,
                self.cancelled,
                target=shell_analysis_child,
            )
            self.finished.emit(result, "")
        except AnalysisCancelled:
            self.finished.emit(None, CANCELLED)
        except Exception as error:
            self.finished.emit(None, str(error))


class ShellEdit(QUndoCommand):
    def __init__(self, window, before, after):
        super().__init__("Change curved shell")
        self.window, self.before, self.after = window, before, after

    def undo(self):
        self.window.install(self.before, preserve_results=True)

    def redo(self):
        self.window.install(self.after, preserve_results=True)


class ShellLoadsDialog(QDialog):
    """Staged pressure-case, named combination, and vertical self-weight editor for curved shells."""

    def __init__(self, parent, definition):
        super().__init__(parent)
        self.definition = _clone_shell_definition(definition)
        self._loading = False
        self.setWindowTitle("Curved Shell Load Cases and Combinations")
        self.resize(1040, 620)

        layout = QVBoxLayout(self)
        note = QLabel(
            "Define axisymmetric normal pressure cases (uniform, hydrostatic, or linear along the revolution axis). "
            "Hydrostatic pressure evaluates gamma * (fill_level - s) at each quad's axial centre; enable Clip >= 0 to "
            "zero pressure above the liquid surface. 'Shell' uses the primary case/factor from the main controls; "
            "named combinations combine all cases. Self-weight adds global -Y gravity on vertical (axis Y) shells only."
        )
        note.setWordWrap(True)
        layout.addWidget(note)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)
        self.cases = QTableWidget()
        self.combinations = QTableWidget()
        self.buttons = {}

        for kind, table, title in (
            ("cases", self.cases, "Pressure cases"),
            ("combinations", self.combinations, "Combinations"),
        ):
            page = QWidget()
            page_layout = QVBoxLayout(page)
            table.setObjectName("shell_load_" + kind)
            table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            page_layout.addWidget(table)
            row = QHBoxLayout()
            actions = (
                ("add", "Add…"),
                ("edit", "Rename…" if kind == "cases" else "Edit…"),
                ("delete", "Delete"),
            )
            for action, text in actions:
                button = QPushButton(text)
                button.clicked.connect(lambda checked=False, k=kind, a=action: self.perform(k, a))
                self.buttons[kind, action] = button
                row.addWidget(button)
            row.addStretch()
            page_layout.addLayout(row)
            self.tabs.addTab(page, title)
            table.itemSelectionChanged.connect(self.update_buttons)

        form = QFormLayout()
        self.weight_case = QComboBox()
        self.weight_case.setObjectName("shell_weight_case")
        from .app import number

        self.weight_factor = number(self.definition.self_weight_factor, 1e-8, 1e6, 8)
        self.weight_factor.setObjectName("shell_weight_factor")
        self.weight_factor.setProperty("canonical", self.definition.self_weight_factor)
        self.weight_factor.setProperty("initial", self.weight_factor.value())
        form.addRow("Self-weight case", self.weight_case)
        form.addRow("Self-weight multiplier", self.weight_factor)
        density = self.definition.units.to_display(self.definition.material.rho, "density")
        form.addRow("Material weight density", QLabel(f"{density:.8g} {self.definition.units.density}"))
        self.weight_case.setEnabled(self.definition.axis == "Y" or self.definition.self_weight_case is not None)
        self.weight_factor.setEnabled(self.definition.axis == "Y")
        self.weight_case.setToolTip(
            "Vertical revolution axis 'Y' is required for curved shell self-weight (-Y gravity)."
        )
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.refresh()

    def selected(self, kind):
        table = self.cases if kind == "cases" else self.combinations
        item = table.item(table.currentRow(), 0)
        return item.text() if item else None

    def _find_row_for_widget(self, widget, column):
        for row in range(self.cases.rowCount()):
            if self.cases.cellWidget(row, column) is widget:
                return row
        return None

    def _populate_case_spec_widgets(self, row, name, spec):
        from .app import unit_number

        units = self.definition.units
        s_min, s_max = shell_axial_bounds(self.definition)
        lf = units.length_factor
        kind = spec["kind"]
        if kind == "uniform":
            v1 = unit_number(spec["pressure"], units, "pressure", -1e6, 1e6, decimals=10)
            v1.setSuffix(f" {units.pressure}")
            v1.setToolTip(f"Uniform normal pressure ({units.pressure})")
            v2 = unit_number(0.0, units, "pressure", -1e6, 1e6, decimals=10)
            v2.setEnabled(False)
            v2.setToolTip("Not used for uniform pressure")
            clip = QCheckBox("Clip >= 0")
            clip.setChecked(False)
            clip.setEnabled(False)
        elif kind == "hydrostatic":
            v1 = unit_number(spec["fluid_density"], units, "density", -1e6, 1e6, decimals=10)
            v1.setSuffix(f" {units.density}")
            v1.setToolTip(f"Fluid weight density gamma ({units.density})")
            v2 = unit_number(spec["fill_level"], units, "length", -1e6, 1e6, decimals=8)
            v2.setSuffix(f" {units.length}")
            v2.setToolTip(f"Liquid fill level along revolution axis relative to origin ({units.length})")
            clip = QCheckBox("Clip >= 0")
            clip.setChecked(bool(spec.get("clip_zero", False)))
            clip.setEnabled(True)
            clip.setToolTip("Clamp hydrostatic pressure to zero where axial s >= fill_level")
        else:  # linear_axial
            v1 = unit_number(spec["start_pressure"], units, "pressure", -1e6, 1e6, decimals=10)
            v1.setSuffix(f" {units.pressure}")
            v1.setToolTip(f"Start pressure at s_min = {s_min * lf:.6g} {units.length} ({units.pressure})")
            v2 = unit_number(spec["end_pressure"], units, "pressure", -1e6, 1e6, decimals=10)
            v2.setSuffix(f" {units.pressure}")
            v2.setToolTip(f"End pressure at s_max = {s_max * lf:.6g} {units.length} ({units.pressure})")
            clip = QCheckBox("Clip >= 0")
            clip.setChecked(False)
            clip.setEnabled(False)
        v1.setObjectName("shell_case_v1_" + name)
        v2.setObjectName("shell_case_v2_" + name)
        clip.setObjectName("shell_case_clip_" + name)
        self.cases.setCellWidget(row, 3, v1)
        self.cases.setCellWidget(row, 4, v2)
        self.cases.setCellWidget(row, 5, clip)

    def _on_kind_changed(self, kind_box):
        if self._loading:
            return
        row = self._find_row_for_widget(kind_box, 2)
        if row is None:
            return
        name = self.cases.item(row, 0).text()
        kind = kind_box.currentData()
        _, s_max = shell_axial_bounds(self.definition)
        if kind == "uniform":
            spec = {"kind": "uniform", "pressure": 0.0}
        elif kind == "hydrostatic":
            spec = {
                "kind": "hydrostatic",
                "fluid_density": 62.4 / 1000.0 / 12.0**3,
                "fill_level": float(s_max),
                "clip_zero": False,
            }
        else:
            spec = {"kind": "linear_axial", "start_pressure": 0.0, "end_pressure": 0.0}
        self._populate_case_spec_widgets(row, name, spec)
        self.cases.resizeColumnsToContents()

    def read_inputs(self):
        from .app import unit_value

        cases = {}
        for row in range(self.cases.rowCount()):
            name = self.cases.item(row, 0).text()
            kind = self.cases.cellWidget(row, 2).currentData()
            v1 = self.cases.cellWidget(row, 3)
            v2 = self.cases.cellWidget(row, 4)
            clip = self.cases.cellWidget(row, 5)
            v1.interpretText()
            v2.interpretText()
            if kind == "uniform":
                cases[name] = {
                    "kind": "uniform",
                    "pressure": unit_value(v1, self.definition.units, "pressure"),
                }
            elif kind == "hydrostatic":
                cases[name] = {
                    "kind": "hydrostatic",
                    "fluid_density": unit_value(v1, self.definition.units, "density"),
                    "fill_level": unit_value(v2, self.definition.units, "length"),
                    "clip_zero": bool(clip.isChecked()),
                }
            else:
                cases[name] = {
                    "kind": "linear_axial",
                    "start_pressure": unit_value(v1, self.definition.units, "pressure"),
                    "end_pressure": unit_value(v2, self.definition.units, "pressure"),
                }
        self.definition.pressure_cases = cases
        self.definition.self_weight_case = self.weight_case.currentData()
        self.weight_factor.interpretText()
        self.definition.self_weight_factor = (
            self.weight_factor.property("canonical")
            if self.weight_factor.value() == self.weight_factor.property("initial")
            else self.weight_factor.value()
        )

    def refresh(self, kind=None, selected=None):
        self._loading = True
        selection = selected if kind == "cases" else self.selected("cases")
        self.cases.blockSignals(True)
        self.cases.setColumnCount(6)
        self.cases.setHorizontalHeaderLabels(
            ["Case", "Role", "Kind", "Pressure / Gamma / Start", "Fill level / End pressure", "Hydrostatic clip"]
        )
        self.cases.setRowCount(len(self.definition.pressure_cases))
        is_annular = self.definition.shape in ANNULAR_SHAPES
        for row, (name, spec) in enumerate(self.definition.pressure_cases.items()):
            self.cases.setItem(row, 0, QTableWidgetItem(name))
            self.cases.setItem(row, 1, QTableWidgetItem("Primary" if name == self.definition.load_case else "Additional"))
            kind_box = QComboBox()
            kind_box.setObjectName("shell_case_kind_" + name)
            for label, code in _PRESSURE_KIND_LABELS:
                kind_box.addItem(label, code)
            if is_annular:
                lin_idx = kind_box.findData("linear_axial")
                kind_box.model().item(lin_idx).setEnabled(False)
                kind_box.setItemData(
                    lin_idx,
                    "Linear axial pressure requires an axial shell height (cylinder, frustum, or bin_hopper).",
                    Qt.ItemDataRole.ToolTipRole,
                )
            kind_box.setCurrentIndex(max(0, kind_box.findData(spec["kind"])))
            kind_box.currentIndexChanged.connect(lambda _idx, box=kind_box: self._on_kind_changed(box))
            self.cases.setCellWidget(row, 2, kind_box)
            self._populate_case_spec_widgets(row, name, spec)
            if name == selection or (selection not in self.definition.pressure_cases and row == 0):
                self.cases.selectRow(row)
        self.cases.resizeColumnsToContents()
        self.cases.horizontalHeader().setStretchLastSection(True)
        self.cases.blockSignals(False)

        selection = selected if kind == "combinations" else self.selected("combinations")
        self.combinations.blockSignals(True)
        self.combinations.setColumnCount(2)
        self.combinations.setHorizontalHeaderLabels(["Combination", "Case factors"])
        self.combinations.setRowCount(len(self.definition.load_combinations))
        for row, (name, factors) in enumerate(self.definition.load_combinations.items()):
            self.combinations.setItem(row, 0, QTableWidgetItem(name))
            self.combinations.setItem(
                row,
                1,
                QTableWidgetItem("; ".join(f"{case}: {factor:g}" for case, factor in factors.items())),
            )
            if name == selection or (selection not in self.definition.load_combinations and row == 0):
                self.combinations.selectRow(row)
        self.combinations.resizeColumnsToContents()
        self.combinations.setColumnWidth(0, max(140, self.combinations.columnWidth(0)))
        self.combinations.horizontalHeader().setStretchLastSection(True)
        self.combinations.blockSignals(False)

        self.weight_case.blockSignals(True)
        self.weight_case.clear()
        self.weight_case.addItem("Off", None)
        for name in self.definition.load_cases:
            self.weight_case.addItem(name, name)
        self.weight_case.setCurrentIndex(max(0, self.weight_case.findData(self.definition.self_weight_case)))
        self.weight_case.blockSignals(False)
        self._loading = False
        self.update_buttons()

    def update_buttons(self):
        if len(self.buttons) < 6:
            return
        case, combination = self.selected("cases"), self.selected("combinations")
        self.buttons["cases", "edit"].setEnabled(case is not None)
        self.buttons["cases", "delete"].setEnabled(case is not None and case != self.definition.load_case)
        for action in ("edit", "delete"):
            self.buttons["combinations", action].setEnabled(combination is not None and combination != "Shell")
        self.buttons["combinations", "edit"].setToolTip(
            "Shell uses the primary case/factor from the main controls; named combinations can mix all cases."
        )

    def perform(self, kind, action):
        from .load_cases import CombinationEditor

        backup = _clone_shell_definition(self.definition)
        self.read_inputs()
        previous = self.selected(kind)
        if action != "add" and previous is None:
            self.definition = backup
            return
        try:
            if kind == "cases":
                if action == "delete":
                    if (
                        previous == self.definition.load_case
                        or previous == self.definition.self_weight_case
                        or any(previous in factors for factors in self.definition.combinations.values())
                    ):
                        raise ValueError(
                            "Remove combination and self-weight references before deleting an additional case; keep the primary case."
                        )
                    del self.definition.pressure_cases[previous]
                else:
                    name, accepted = QInputDialog.getText(
                        self,
                        "Add Pressure Case" if action == "add" else "Rename Pressure Case",
                        "Name",
                        text="" if action == "add" else previous,
                    )
                    if not accepted:
                        self.definition = backup
                        return
                    name = name.strip()
                    self.definition.validate_load_name(name)
                    if action == "add":
                        if name in self.definition.pressure_cases:
                            raise ValueError("A pressure case with that name already exists.")
                        if len(self.definition.pressure_cases) >= 32:
                            raise ValueError("Use at most 32 shell pressure cases.")
                        self.definition.pressure_cases[name] = {"kind": "uniform", "pressure": 0.0}
                    else:
                        self.definition.rename_case(previous, name)
                    self.refresh(kind, name)
                    return
            elif action == "delete":
                if previous == "Shell":
                    raise ValueError("Keep the primary Shell combination.")
                del self.definition.combinations[previous]
            else:
                if action == "add" and len(self.definition.load_combinations) >= 32:
                    raise ValueError("Use at most 32 shell combinations including Shell.")
                name = (
                    previous
                    if action == "edit"
                    else next(
                        f"Combination {i}"
                        for i in range(1, 33)
                        if f"Combination {i}" not in self.definition.combinations
                    )
                )
                factors = (
                    self.definition.combinations[previous]
                    if action == "edit"
                    else {self.definition.load_case: 1.0}
                )
                editor = CombinationEditor(self, self.definition, name, factors, previous if action == "edit" else None)
                if editor.exec() != QDialog.DialogCode.Accepted:
                    self.definition = backup
                    return
                name, factors = editor.definition
                if action == "edit":
                    del self.definition.combinations[previous]
                self.definition.combinations[name] = factors
                self.refresh(kind, name)
                return
            self.refresh()
        except ValueError as error:
            self.definition = backup
            QMessageBox.warning(self, "Curved Shell Loading", str(error))

    def accept(self):
        backup = _clone_shell_definition(self.definition)
        self.read_inputs()
        try:
            self.definition.validate()
        except ValueError as error:
            self.definition = backup
            QMessageBox.warning(self, "Curved Shell Loading", str(error))
            return
        super().accept()


class ShellWorkspace(QDialog):
    def __init__(self, parent=None, unit_system="imperial", definition=None):
        super().__init__(parent)
        self.setWindowTitle("Curved Shell Analysis (Experimental)")
        self.resize(1180, 780)
        self.definition = (
            ShellDefinition.from_dict(definition.to_dict())
            if definition is not None
            else ShellDefinition(unit_system=unit_system)
        )
        self.result, self.thread, self.worker, self.path = None, None, None, None
        self.inspector = None
        self.probe_artists = []
        self._preview_cache = (None, None)
        self._last_plot_points = None
        self._last_deform_scale = 0.0
        self.ax = None
        self.pending, self.loading = False, False
        self.saved = self.definition.to_dict()
        self.undo = QUndoStack(self)

        root = QVBoxLayout(self)
        toolbar = QToolBar()
        self.toolbar = toolbar
        root.addWidget(toolbar)
        for text, icon, callback in (
            ("Open shell", QStyle.StandardPixmap.SP_DialogOpenButton, self.open_file),
            ("Save shell", QStyle.StandardPixmap.SP_DialogSaveButton, self.save_file),
        ):
            action = toolbar.addAction(self.style().standardIcon(icon), text)
            action.setToolTip(text)
            action.triggered.connect(callback)
        for text, icon, action in (
            ("Undo", QStyle.StandardPixmap.SP_ArrowBack, self.undo.createUndoAction(self, "Undo")),
            ("Redo", QStyle.StandardPixmap.SP_ArrowForward, self.undo.createRedoAction(self, "Redo")),
        ):
            action.setIcon(self.style().standardIcon(icon))
            action.setToolTip(text)
            toolbar.addAction(action)
        self.export_action = toolbar.addAction("Export Nodes CSV", self.export_csv)
        self.export_action.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DialogSaveButton))
        self.export_action.setEnabled(False)
        self.inspect_action = toolbar.addAction("Inspect Results…", self.inspect_results)
        self.inspect_action.setEnabled(False)
        self.loads_action = toolbar.addAction("Load Cases / Combinations…", self.configure_loading)

        splitter = QSplitter()
        root.addWidget(splitter, 1)

        self.controls = QWidget()
        form = QFormLayout(self.controls)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.form = form

        self.units_box = QComboBox()
        self.units_box.setObjectName("shell_units")
        for key in ("imperial", "si", "si_mm", "imperial_ft"):
            self.units_box.addItem(UNIT_SYSTEMS[key].label, key)
        if self.definition.unit_system not in ("imperial", "si", "si_mm", "imperial_ft"):
            self.units_box.addItem(UNIT_SYSTEMS[self.definition.unit_system].label, self.definition.unit_system)
        form.addRow("Units", self.units_box)

        self.shape_box = QComboBox()
        self.shape_box.setObjectName("shell_shape")
        for shape in SHELL_SHAPES:
            self.shape_box.addItem(SHELL_SHAPE_LABELS[shape], shape)
        form.addRow("Shell shape", self.shape_box)

        self.axis_box = QComboBox()
        self.axis_box.setObjectName("shell_axis")
        self.axis_box.addItems(["X", "Y", "Z"])
        form.addRow("Revolution axis", self.axis_box)

        self.param_widget = QWidget()
        self.param_form = QFormLayout(self.param_widget)
        self.param_form.setContentsMargins(0, 0, 0, 0)
        self.param_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.addRow(self.param_widget)
        self.parameter_fields = {}

        from .app import number

        self.fields = {}
        for key in ("mesh_size", "thickness", "E", "nu", "rho", "kx_mod", "ky_mod", "load_factor"):
            widget = number(0.0, -1e12, 1e12, 8)
            widget.setObjectName("shell_" + key)
            self.fields[key] = widget
            form.addRow(key, widget)
            widget.valueChanged.connect(self.mark_pending)
        self.fields["rho"].setToolTip(
            "Material weight per unit volume (force/length³). Enable vertical self-weight (-Y) in Load Cases / Combinations."
        )
        self.fields["load_factor"].setToolTip(
            "Factor for the primary-case Shell combination. Named combinations have their own factors."
        )

        self.case = QLineEdit()
        self.case.setObjectName("shell_load_case")
        self.case.setToolTip("Primary pressure case. Renaming updates named combination and self-weight references.")
        form.addRow("Primary load case", self.case)
        self.case.textChanged.connect(self.mark_pending)

        self.loading_summary = QLabel()
        self.loading_summary.setWordWrap(True)
        form.addRow("Load program", self.loading_summary)

        self.supports_widget = QWidget()
        self.supports_form = QFormLayout(self.supports_widget)
        self.supports_form.setContentsMargins(0, 0, 0, 0)
        self.supports_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.addRow(self.supports_widget)
        self.supports = {}

        self.normal_label = QLabel()
        self.normal_label.setWordWrap(True)
        form.addRow("Positive pressure", self.normal_label)

        self.apply_button = QPushButton("Apply / Preview Mesh")
        self.apply_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload))
        self.apply_button.clicked.connect(self.apply)
        form.addRow(self.apply_button)

        self.run_button = QPushButton("Analyze")
        self.run_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay))
        self.run_button.clicked.connect(self.run_analysis)
        form.addRow(self.run_button)

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserStop))
        self.cancel_button.clicked.connect(lambda: self.worker.cancel() if self.worker else None)
        self.cancel_button.setEnabled(False)

        self.control_scroll = QScrollArea()
        self.control_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.control_scroll.setWidgetResizable(True)
        self.control_scroll.setWidget(self.controls)
        splitter.addWidget(self.control_scroll)

        display = QWidget()
        layout = QVBoxLayout(display)
        top_row = QHBoxLayout()
        self.combination = QComboBox()
        self.combination.setObjectName("shell_result_combination")
        self.combination.setAccessibleName("Solved shell combination")
        self.combination.currentTextChanged.connect(self.select_result_combination)
        top_row.addWidget(QLabel("Combination"))
        top_row.addWidget(self.combination, 1)

        self.view_mode = QComboBox()
        self.view_mode.setObjectName("shell_view_mode")
        self.view_mode.setAccessibleName("Shell display view mode")
        self.view_mode.addItem("3D Shell Contour", "3d")
        self.view_mode.addItem("2D Meridional Profile", "2d")
        self.view_mode.currentIndexChanged.connect(self.draw)
        top_row.addWidget(QLabel("View"))
        top_row.addWidget(self.view_mode)

        self.deform_check = QCheckBox("Deformed")
        self.deform_check.setObjectName("shell_deformed_overlay")
        self.deform_check.setToolTip("Overlay scaled deformed 3D shell geometry over the undeformed wireframe")
        self.deform_check.toggled.connect(self.draw)
        top_row.addWidget(self.deform_check)

        self.deform_scale = number(0.0, 0.0, 1e6, 2)
        self.deform_scale.setObjectName("shell_deform_scale")
        self.deform_scale.setSpecialValueText("Auto")
        self.deform_scale.setToolTip("Deformed overlay magnification (Auto scales peak displacement to 12% of shell span)")
        self.deform_scale.valueChanged.connect(self.draw)
        top_row.addWidget(self.deform_scale)
        layout.addLayout(top_row)

        self.component = QComboBox()
        self.component.setObjectName("shell_component")
        self.component.setAccessibleName("Shell result component")
        for label, key, _ in SHELL_COMPONENTS:
            self.component.addItem(label, key)
        shear_idx = self.component.findData("shear_unavailable")
        self.component.model().item(shear_idx).setEnabled(False)
        self.component.setItemData(shear_idx, QUAD_SHEAR_LIMITATION, Qt.ItemDataRole.ToolTipRole)
        self.component.setToolTip(
            "Local x is circumferential (hoop) on cylinders/frustums; local y is meridional/radial. "
            "Moments and membrane stresses are element-centred; raw Quad3D transverse shear is withheld."
        )
        self.component.currentIndexChanged.connect(self.draw)
        layout.addWidget(self.component)

        self.recovery_note = QLabel(QUAD_SHEAR_LIMITATION)
        self.recovery_note.setWordWrap(True)
        layout.addWidget(self.recovery_note)

        self.figure = Figure()
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.plot_toolbar = SnapshotPlotToolbar(self.canvas, self, self.plot_metadata)
        layout.addWidget(self.plot_toolbar)
        layout.addWidget(self.canvas, 1)
        splitter.addWidget(display)
        splitter.setSizes([350, 830])

        self.status = QLabel()
        self.status.setWordWrap(True)
        root.addWidget(self.status)
        root.addWidget(self.cancel_button)

        self.units_box.currentIndexChanged.connect(self.change_units)
        self.shape_box.currentIndexChanged.connect(self.change_shape)
        self.axis_box.currentTextChanged.connect(self.mark_pending)
        self.install(self.definition.to_dict())

    def plot_metadata(self):
        return {
            "application": f"Brecon {__version__}",
            "source": Path(self.path).name if self.path else "unsaved.pyniteshell",
            "snapshot_id": self.result["snapshot_id"] if self.result else "preview",
            "analyzed_at": self.result["analyzed_at"] if self.result else "",
            "model_signature": self.result["model_signature"] if self.result else shell_signature(self.definition),
            "analysis_method": "Curved shell (Quad3D)",
            "combinations": [self.result["combination"]] if self.result else ["Shell"],
            "units": self.definition.units.summary,
            "plot": f"{self.view_mode.currentText()} — {self.component.currentText()}",
        }

    @staticmethod
    def quantity(key, units):
        if key in COUNT_KEYS or key in ("nu", "kx_mod", "ky_mod", "load_factor"):
            return 1.0, ""
        if key == "E":
            return units.factor("stress"), units.stress
        if key == "rho":
            return units.factor("density"), units.density
        return units.length_factor, units.length

    @staticmethod
    def _clear_form(form):
        while form.rowCount():
            row = form.takeRow(0)
            if row.labelItem and row.labelItem.widget() is not None:
                row.labelItem.widget().hide()
                row.labelItem.widget().deleteLater()
            if row.fieldItem and row.fieldItem.widget() is not None:
                row.fieldItem.widget().hide()
                row.fieldItem.widget().deleteLater()

    def _set_scalar(self, widget, key, value):
        if isinstance(widget, QSpinBox):
            widget.setValue(int(value))
            widget.setProperty("canonical", int(value))
            widget.setProperty("initial", int(widget.value()))
        else:
            factor, _ = self.quantity(key, self.definition.units)
            widget.setValue(value * factor)
            widget.setProperty("canonical", value)
            widget.setProperty("initial", widget.value())

    def _get_scalar(self, widget, key):
        widget.interpretText()
        if isinstance(widget, QSpinBox):
            return int(widget.value())
        if widget.value() == widget.property("initial"):
            return widget.property("canonical")
        factor, _ = self.quantity(key, self.definition.units)
        return widget.value() / factor

    def _preview_geometry(self):
        sig = shell_signature(self.definition)
        if self._preview_cache[0] == sig and self._preview_cache[1] is not None:
            return self._preview_cache[1]
        model = build_shell(self.definition)
        _, points, cells, _, element_parts, normals = shell_geometry(model, self.definition)
        meta = getattr(model, "_pynitegui_shell_meta", {})
        rollers = meta.get("radial_rollers", {})
        support_pts = np.array(
            [
                (n.X, n.Y, n.Z)
                for n in model.nodes.values()
                if (
                    n.support_DX
                    or n.support_DY
                    or n.support_DZ
                    or n.support_RX
                    or n.support_RY
                    or n.support_RZ
                    or n.name in rollers
                )
            ],
            dtype=float,
        ).reshape(-1, 3)
        packed = (points, cells, element_parts, normals, support_pts)
        self._preview_cache = (sig, packed)
        return packed

    def install(self, data, preserve_results=False):
        previous = self.result
        component = self.component.currentIndex()
        self.definition = ShellDefinition.from_dict(data)
        keep = (
            preserve_results
            and previous is not None
            and previous["model_signature"] == shell_signature(self.definition)
        )
        self.loading = True
        units = self.definition.units

        if self.units_box.findData(units.key) < 0:
            self.units_box.addItem(units.label, units.key)
        self.units_box.setCurrentIndex(self.units_box.findData(units.key))
        self.shape_box.setCurrentIndex(max(0, self.shape_box.findData(self.definition.shape)))
        self.axis_box.setCurrentText(self.definition.axis)

        # Rebuild dynamic shape parameter fields
        self._clear_form(self.param_form)
        self.parameter_fields = {}
        from .app import number

        for key, value in self.definition.parameters.items():
            if key in COUNT_KEYS:
                widget = QSpinBox()
                automatic = key == "num_elements" and self.definition.shape == "cylinder"
                widget.setRange(0 if automatic else 3, MAX_SHELL_ELEMENTS)
                if automatic:
                    widget.setSpecialValueText("Automatic")
                widget.setKeyboardTracking(False)
            else:
                widget = number(0.0, -1e12, 1e12, 8)
            widget.setObjectName("shell_param_" + key)
            self._set_scalar(widget, key, value)
            widget.valueChanged.connect(self.mark_pending)
            _, unit_label = self.quantity(key, units)
            title = _PARAMETER_LABELS.get(key, key.replace("_", " ").capitalize())
            self.param_form.addRow(title + (f" ({unit_label})" if unit_label else ""), widget)
            self.parameter_fields[key] = widget

        labels = {
            "mesh_size": "Mesh size",
            "thickness": "Thickness",
            "E": "Elastic modulus",
            "nu": "Poisson ratio",
            "rho": "Weight density",
            "kx_mod": "Local x stiffness modifier",
            "ky_mod": "Local y stiffness modifier",
            "load_factor": "Shell factor",
        }
        for key, widget in self.fields.items():
            value = getattr(self.definition.material, key) if key in ("E", "nu", "rho") else getattr(self.definition, key)
            self._set_scalar(widget, key, value)
            _, unit_label = self.quantity(key, units)
            self.form.labelForField(widget).setText(labels[key] + (f" ({unit_label})" if unit_label else ""))
        self.fields["mesh_size"].setEnabled(self.definition.shape not in _RING_ONLY_SHAPES)

        self.case.setText(self.definition.load_case)
        self.loading_summary.setText(_primary_pressure_summary(self.definition))

        # Rebuild dynamic ring support combos
        self._clear_form(self.supports_form)
        self.supports = {}
        for ring in SHAPE_RINGS[self.definition.shape]:
            box = QComboBox()
            box.setObjectName("shell_support_" + ring.lower().replace(" ", "_"))
            for stype in RING_SUPPORT_TYPES:
                box.addItem(stype)
                idx = box.count() - 1
                box.setItemData(idx, RING_SUPPORT_DESCRIPTIONS[stype], Qt.ItemDataRole.ToolTipRole)
            box.setCurrentText(self.definition.supports[ring])
            box.currentTextChanged.connect(self.mark_pending)
            self.supports_form.addRow(ring, box)
            self.supports[ring] = box

        self.normal_label.setText(self.definition.positive_pressure_direction)
        self.pending, self.loading, self.result = False, False, previous if keep else None
        self.export_action.setEnabled(keep)
        self.inspect_action.setEnabled(keep)
        self.update_combination_choices()
        self.component.blockSignals(True)
        self.component.setCurrentIndex(component if keep else 0)
        self.component.blockSignals(False)
        self.draw()

    def mark_pending(self, *_):
        if self.loading:
            return
        self.pending, self.result = True, None
        self.update_combination_choices()
        self.export_action.setEnabled(False)
        self.inspect_action.setEnabled(False)
        self.component.blockSignals(True)
        self.component.setCurrentIndex(0)
        self.component.blockSignals(False)
        self.draw()
        self.status.setText("Unapplied changes | Results cleared")

    def candidate(self, *, allow_pending_loading=False):
        definition = ShellDefinition.from_dict(self.definition.to_dict())
        definition.parameters = {
            key: self._get_scalar(widget, key) for key, widget in self.parameter_fields.items()
        }
        for key, widget in self.fields.items():
            value = self._get_scalar(widget, key)
            if key in ("E", "nu", "rho"):
                if value != getattr(definition.material, key):
                    definition.material.preset = None
                setattr(definition.material, key, value)
            else:
                setattr(definition, key, value)
        definition.axis = self.axis_box.currentText()
        if self.case.text() != definition.load_case:
            definition.rename_case(definition.load_case, self.case.text())
        definition.supports = {ring: box.currentText() for ring, box in self.supports.items()}
        if allow_pending_loading:
            saved_weight_case = definition.self_weight_case
            if definition.axis != "Y" and definition.self_weight_case is not None:
                definition.self_weight_case = None
            definition.validate()
            definition.self_weight_case = saved_weight_case
        else:
            definition.validate()
        return definition

    def apply(self):
        try:
            candidate = self.candidate()
            build_shell(candidate)
            before, after = self.definition.to_dict(), candidate.to_dict()
            if before != after:
                self.undo.push(ShellEdit(self, before, after))
            else:
                self.pending = False
                self.draw()
            return True
        except ValueError as error:
            QMessageBox.warning(self, "Invalid Curved Shell", str(error))
            return False

    def change_shape(self, *_):
        if self.loading:
            return
        shape = self.shape_box.currentData()
        try:
            candidate = self.candidate()
            candidate.shape = shape
            candidate.parameters = dict(SHELL_PARAMETERS[shape])
            candidate.supports = default_supports(shape)
            try:
                candidate.validate()
            except ValueError as err:
                if "mesh" in str(err).lower() or "elements" in str(err).lower() or "divisions" in str(err).lower():
                    candidate.mesh_size = 15.0
                    candidate.validate()
                else:
                    raise
            build_shell(candidate)
            before, after = self.definition.to_dict(), candidate.to_dict()
            if before != after:
                self.undo.push(ShellEdit(self, before, after))
        except ValueError as error:
            QMessageBox.warning(self, "Invalid Curved Shell", str(error))
            self.loading = True
            self.shape_box.setCurrentIndex(max(0, self.shape_box.findData(self.definition.shape)))
            self.loading = False

    def change_units(self, *_):
        if self.loading:
            return
        key = self.units_box.currentData()
        if not self.apply():
            self.loading = True
            self.units_box.setCurrentIndex(max(0, self.units_box.findData(self.definition.unit_system)))
            self.loading = False
            return
        before = self.definition.to_dict()
        after = {**before, "unit_system": key}
        if before != after:
            self.undo.push(ShellEdit(self, before, after))

    def _draw_3d(self, comp_key, comp_label, qty, units, palette):
        ax = self.figure.add_subplot(111, projection="3d")
        self.ax = ax
        lf = units.length_factor

        if self.result is not None:
            points = np.asarray(self.result["points"], dtype=float)
            cells = np.asarray(self.result["cells"], dtype=int)
            element_parts = self.result["element_parts"]
            normals = np.asarray(self.result["normals"], dtype=float)
            support_pts = None
            if comp_key == "mesh":
                _, _, _, _, support_pts = self._preview_geometry()
        else:
            points, cells, element_parts, normals, support_pts = self._preview_geometry()

        pts_disp = points * lf
        deformed = self.result is not None and self.deform_check.isChecked()
        deform_scale = 0.0
        if deformed:
            disp_disp = np.asarray(self.result["displacements"], dtype=float) * lf
            if self.deform_scale.value() <= 0.0:
                max_u = float(np.max(np.linalg.norm(disp_disp, axis=1)))
                span = max(float(np.max(np.ptp(pts_disp, axis=0))), 1e-6)
                deform_scale = (0.12 * span / max_u) if max_u > 1e-15 else 1.0
            else:
                deform_scale = float(self.deform_scale.value())
            plot_pts = pts_disp + deform_scale * disp_disp
            wire = Poly3DCollection(
                pts_disp[cells],
                facecolors="none",
                edgecolors=palette["muted"],
                linewidths=0.25,
                alpha=0.28,
            )
            ax.add_collection3d(wire)
            pts_bounds = np.vstack((pts_disp, plot_pts))
        else:
            plot_pts = pts_disp
            pts_bounds = pts_disp

        self._last_plot_points = plot_pts
        self._last_deform_scale = deform_scale
        polygons = plot_pts[cells]

        values = None
        if comp_key == "pressure" and self.result is None:
            centres = points[cells].mean(axis=1)
            bounds = shell_axial_bounds(self.definition)
            factors = self.definition.load_combinations["Shell"]
            raw = np.array(
                [shell_target_pressure(self.definition, factors, c, bounds, normal=n) for c, n in zip(centres, normals)],
                dtype=float,
            )
            factor, unit_label = _quantity_unit(units, "pressure")
            values = raw * factor
            cmap = "coolwarm"
            peak = max(float(np.max(np.abs(values))), 1e-15)
            vmin, vmax = -peak, peak
        elif self.result is not None and comp_key != "mesh":
            factor, unit_label = _quantity_unit(units, qty)
            if comp_key == "u_mag":
                values = np.asarray(self.result["displacement_mag"], dtype=float)[cells].mean(axis=1) * factor
                cmap = "viridis"
                vmin, vmax = 0.0, max(float(np.max(values)), 1e-15)
            elif comp_key == "u_r":
                values = np.asarray(self.result["radial_displacement"], dtype=float)[cells].mean(axis=1) * factor
                cmap = "coolwarm"
                peak = max(float(np.max(np.abs(values))), 1e-15)
                vmin, vmax = -peak, peak
            elif comp_key == "u_s":
                values = np.asarray(self.result["axial_displacement"], dtype=float)[cells].mean(axis=1) * factor
                cmap = "coolwarm"
                peak = max(float(np.max(np.abs(values))), 1e-15)
                vmin, vmax = -peak, peak
            elif comp_key in ("Sx", "Sy", "Txy"):
                col = ("Sx", "Sy", "Txy").index(comp_key)
                values = np.asarray(self.result["membrane"], dtype=float)[:, col] * factor
                cmap = "coolwarm"
                peak = max(float(np.max(np.abs(values))), 1e-15)
                vmin, vmax = -peak, peak
            elif comp_key in ("Mx", "My", "Mxy"):
                col = ("Mx", "My", "Mxy").index(comp_key)
                values = np.asarray(self.result["moments"], dtype=float)[:, col] * factor
                cmap = "coolwarm"
                peak = max(float(np.max(np.abs(values))), 1e-15)
                vmin, vmax = -peak, peak
            else:  # pressure
                values = np.asarray(self.result["element_pressures"], dtype=float) * factor
                cmap = "coolwarm"
                peak = max(float(np.max(np.abs(values))), 1e-15)
                vmin, vmax = -peak, peak

        if values is not None:
            coll = Poly3DCollection(polygons, cmap=cmap, edgecolors=palette["muted"], linewidths=0.25)
            coll.set_array(values)
            coll.set_clim(vmin, vmax)
            ax.add_collection3d(coll)
            cbar = self.figure.colorbar(coll, ax=ax, shrink=0.72, pad=0.08, label=unit_label)
            style_axes(cbar.ax)
        else:
            unique_parts = list(dict.fromkeys(element_parts))
            part_colors = {
                part: palette["selection"] if i % 2 == 0 else palette["panel"]
                for i, part in enumerate(unique_parts)
            }
            facecolors = [part_colors[part] for part in element_parts]
            coll = Poly3DCollection(
                polygons,
                facecolors=facecolors,
                edgecolors=palette["muted"],
                linewidths=0.45,
                alpha=0.92,
            )
            ax.add_collection3d(coll)
            if support_pts is not None and len(support_pts):
                sup = support_pts * lf
                ax.scatter(sup[:, 0], sup[:, 1], sup[:, 2], color=palette["support"], s=18, depthshade=False)

        mins = pts_bounds.min(axis=0)
        maxs = pts_bounds.max(axis=0)
        spans = maxs - mins
        max_span = max(float(np.max(spans)), 1e-3)
        box_spans = np.maximum(spans, 0.1 * max_span)
        centers = 0.5 * (mins + maxs)
        half = 0.5 * box_spans + 0.05 * max_span
        ax.set_xlim(centers[0] - half[0], centers[0] + half[0])
        ax.set_ylim(centers[1] - half[1], centers[1] + half[1])
        ax.set_zlim(centers[2] - half[2], centers[2] + half[2])
        ax.set_box_aspect(tuple(box_spans))
        vertical_axis = self.definition.axis.lower() if self.definition.axis in ("Y", "Z") else "y"
        ax.view_init(elev=22, azim=-55, vertical_axis=vertical_axis)
        ax.set_xlabel(f"X ({units.length})")
        ax.set_ylabel(f"Y ({units.length})")
        ax.set_zlabel(f"Z ({units.length})")

        title = f"{comp_label} | {SHELL_SHAPE_LABELS[self.definition.shape]}"
        if self.result is not None:
            title += f"\n{self.result['combination']} | Snapshot {self.result['snapshot_id']}"
            if deformed:
                title += f" | Deformed ×{deform_scale:.4g}"
        elif comp_key == "pressure":
            title += "\nShell combination pressure preview"
        ax.set_title(title)

        style_axes(ax)
        ax.tick_params(axis="z", colors=palette["label"])
        ax.zaxis.label.set_color(palette["text"])
        ax.zaxis.get_offset_text().set_color(palette["text"])
        for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
            pane.set_facecolor(palette["canvas"])
            pane.set_edgecolor(palette["axis"])

    def _draw_2d_meridional(self, comp_key, units, palette):
        ax = self.figure.add_subplot(111)
        self.ax = ax
        self._last_plot_points = None
        self._last_deform_scale = 0.0

        if self.result is None:
            ax.text(
                0.5,
                0.5,
                "Run curved shell analysis to view 2D meridional profiles.",
                ha="center",
                va="center",
                transform=ax.transAxes,
                color=palette["muted"],
            )
            ax.set_title(f"2D Meridional Profile | {SHELL_SHAPE_LABELS[self.definition.shape]}")
            style_axes(ax)
            self.figure.tight_layout()
            return

        qty_key = comp_key if comp_key in PROFILE_QUANTITIES else "u_r"
        qty_label, qty_unit_kind, domain = PROFILE_QUANTITIES[qty_key]
        factor, unit_label = _quantity_unit(units, qty_unit_kind)
        axial_s, raw_values, part_labels = meridional_profile(self.result, qty_key)
        values = raw_values * factor
        lf = units.length_factor

        is_flat = self.definition.shape in ANNULAR_SHAPES or float(np.ptp(axial_s)) < 1e-9
        if is_flat:
            origin = np.asarray(self.result["definition"]["origin"], dtype=float)
            ax_idx = "XYZ".index(self.result["definition"]["axis"])
            coords = np.asarray(
                self.result["points"] if domain == "node" else self.result["element_centres"],
                dtype=float,
            ) - origin
            perp = coords.copy()
            perp[:, ax_idx] = 0.0
            x_disp = np.linalg.norm(perp, axis=1) * lf
            xlabel = f"Radius r ({units.length}) [flat annulus, axial s = 0]"
        else:
            x_disp = axial_s * lf
            xlabel = f"Axial coordinate s ({units.length}) along {self.definition.axis}"

        part_palette = (palette["axial"], palette["moment"], palette["accent"], palette["support"])
        unique_parts = list(dict.fromkeys(part_labels))
        part_arr = np.asarray(part_labels, dtype=object)
        for p_idx, part in enumerate(unique_parts):
            mask = part_arr == part
            px = x_disp[mask]
            py = values[mask]
            if not len(px):
                continue
            bins = {}
            for x_val, y_val in zip(px, py):
                bins.setdefault(round(float(x_val), 6), []).append(float(y_val))
            xs = np.array(sorted(bins), dtype=float)
            ys_mean = np.array([float(np.mean(bins[k])) for k in xs], dtype=float)
            ys_min = np.array([float(np.min(bins[k])) for k in xs], dtype=float)
            ys_max = np.array([float(np.max(bins[k])) for k in xs], dtype=float)
            color = part_palette[p_idx % len(part_palette)]
            ax.plot(xs, ys_mean, marker="o", markersize=3.5, linewidth=1.8, color=color, label=part)
            if float(np.max(ys_max - ys_min)) > 1e-9 * max(float(np.max(np.abs(ys_mean))), 1.0):
                ax.fill_between(xs, ys_min, ys_max, color=color, alpha=0.18)

        ax.axhline(0.0, color=palette["axis"], linewidth=0.8, linestyle="--")
        ax.set_xlabel(xlabel)
        ax.set_ylabel(f"{qty_label} ({unit_label})")
        ax.set_title(
            f"Meridional Profile: {qty_label}\n"
            f"{self.result['combination']} | Snapshot {self.result['snapshot_id']}"
        )
        if unique_parts:
            ax.legend(loc="best")
        style_axes(ax)
        self.figure.tight_layout()

    def draw(self, *_):
        if not hasattr(self, "canvas"):
            return
        shear_idx = self.component.findData("shear_unavailable")
        self.component.model().item(shear_idx).setEnabled(False)
        self.component.setItemData(shear_idx, QUAD_SHEAR_LIMITATION, Qt.ItemDataRole.ToolTipRole)
        if self.component.currentData() == "shear_unavailable":
            self.component.blockSignals(True)
            self.component.setCurrentIndex(1 if self.result is not None else 0)
            self.component.blockSignals(False)

        mode = self.view_mode.currentData()
        self.deform_check.setEnabled(mode == "3d" and self.result is not None)
        self.deform_scale.setEnabled(mode == "3d" and self.result is not None and self.deform_check.isChecked())

        comp_idx = self.component.currentIndex()
        comp_label, comp_key, qty = SHELL_COMPONENTS[comp_idx]
        units = self.definition.units
        palette = colors()

        self.figure.clear()
        self.probe_artists = []
        if mode == "2d":
            self._draw_2d_meridional(comp_key, units, palette)
        else:
            self._draw_3d(comp_key, comp_label, qty, units, palette)

        self.inspect_action.setEnabled(self.result is not None)
        if self.inspector is not None:
            self.inspector.set_snapshot(self.result, units)
            self.draw_probe()
        self.canvas.draw_idle()

        if self.result is None:
            points, cells, _, _, _ = self._preview_geometry()
            self.status.setText(
                f"{len(points)} nodes | {len(cells)} Quad elements | "
                f"{SHELL_SHAPE_LABELS[self.definition.shape]} (axis {self.definition.axis}) | "
                "Geometry preview (not solved)"
            )
        else:
            lf = units.length_factor
            ff = units.force_factor
            n_nodes = len(self.result["node_names"])
            n_elems = len(self.result["element_names"])
            peak_umag = float(np.max(self.result["displacement_mag"])) * lf
            ur_arr = np.asarray(self.result["radial_displacement"], dtype=float)
            peak_ur = float(ur_arr[int(np.argmax(np.abs(ur_arr)))]) * lf
            ax_idx = "XYZ".index(self.definition.axis)
            rxn_axial = float(self.result["reaction_sum"][ax_idx]) * ff
            rxn_radial = float(self.result["radial_reaction_sum"]) * ff
            combo_factors = "; ".join(f"{case} x {factor:g}" for case, factor in self.result["factors"].items())
            self.status.setText(
                f"{n_nodes} nodes | {n_elems} Quad elements | "
                f"Max |u| {peak_umag:.6g} {units.length} | Peak u_r {peak_ur:+.6g} {units.length} | "
                f"Sum RxnF{self.definition.axis} {rxn_axial:+.6g} {units.force} | "
                f"Radial Rxn sum {rxn_radial:+.6g} {units.force} | "
                f"{self.result['combination']}: {combo_factors} | Force/moment equilibrium passed"
            )

    def inspect_results(self):
        if self.result is None:
            return
        if self.inspector is None:
            from .shell_inspection_dialog import ShellInspector

            self.inspector = ShellInspector(self)
            self.inspector.probe_changed.connect(self.draw_probe)
            self.inspector.finished.connect(self.draw_probe)
        self.inspector.set_snapshot(self.result, self.definition.units)
        self.inspector.show()
        self.inspector.raise_()
        self.draw_probe()

    def draw_probe(self, *_):
        for artist in self.probe_artists:
            try:
                artist.remove()
            except (ValueError, NotImplementedError):
                pass
        self.probe_artists = []
        if (
            self.result is not None
            and self.inspector is not None
            and self.inspector.isVisible()
            and self.inspector.probe_data is not None
            and self.ax is not None
        ):
            probe = self.inspector.probe_data
            units = self.definition.units
            lf = units.length_factor
            highlight = colors()["highlight"]
            if self.view_mode.currentData() == "3d" and self._last_plot_points is not None:
                idx = self.result["element_names"].index(probe["element"])
                poly = self._last_plot_points[self.result["cells"][idx]]
                outline = Poly3DCollection([poly], facecolors="none", edgecolors=highlight, linewidths=2.5)
                self.ax.add_collection3d(outline)
                pt = np.asarray(probe["global_position"], dtype=float) * lf
                if self.deform_check.isChecked() and self._last_deform_scale:
                    pt = pt + self._last_deform_scale * (np.asarray(probe["displacement"], dtype=float) * lf)
                marker = self.ax.scatter([pt[0]], [pt[1]], [pt[2]], color=highlight, s=55, marker="P", depthshade=False)
                self.probe_artists.extend((outline, marker))
            elif self.view_mode.currentData() == "2d":
                comp_key = SHELL_COMPONENTS[self.component.currentIndex()][1]
                qty_key = comp_key if comp_key in PROFILE_QUANTITIES else "u_r"
                _, qty_unit_kind, _ = PROFILE_QUANTITIES[qty_key]
                factor, _ = _quantity_unit(units, qty_unit_kind)
                is_flat = self.definition.shape in ANNULAR_SHAPES
                x_val = (probe["radius"] if is_flat else probe["axial"]) * lf
                if qty_key == "u_r":
                    y_val = probe["radial_displacement"] * factor
                elif qty_key == "u_s":
                    ax_idx = "XYZ".index(self.definition.axis)
                    y_val = probe["displacement"][ax_idx] * factor
                elif qty_key == "u_mag":
                    y_val = float(np.linalg.norm(probe["displacement"])) * factor
                elif qty_key == "pressure":
                    y_val = probe["applied_pressure"] * factor
                else:
                    y_val = probe[qty_key] * factor
                marker, = self.ax.plot(
                    [x_val],
                    [y_val],
                    marker="+",
                    markersize=12,
                    markeredgewidth=2.2,
                    color=highlight,
                    linestyle="none",
                    zorder=10,
                )
                self.probe_artists.append(marker)
        self.canvas.draw_idle()

    def configure_loading(self):
        if self.thread is not None:
            return
        pending_weight_axis = self.axis_box.currentText() != "Y" and self.definition.self_weight_case is not None
        if pending_weight_axis:
            try:
                draft = self.candidate(allow_pending_loading=True)
            except ValueError as error:
                QMessageBox.warning(self, "Invalid Curved Shell", str(error))
                return
        else:
            if not self.apply():
                return
            draft = self.definition
        dialog = ShellLoadsDialog(self, draft)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            before, after = self.definition.to_dict(), dialog.definition.to_dict()
            if before != after:
                self.undo.push(ShellEdit(self, before, after))
        dialog.deleteLater()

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
        self.result = select_shell_combination(self.result, name)
        self.draw()

    def run_analysis(self):
        if self.thread is not None or not self.apply():
            return
        self.result = None
        self.export_action.setEnabled(False)
        self.inspect_action.setEnabled(False)
        self.update_combination_choices()
        self.component.blockSignals(True)
        self.component.setCurrentIndex(0)
        self.component.blockSignals(False)
        self.draw()
        self.thread = QThread(self)
        self.worker = ShellWorker(ShellDefinition.from_dict(self.definition.to_dict()))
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
        self.inspect_action.setEnabled(result is not None)
        if error:
            self.status.setText(error)
            if error != CANCELLED:
                QMessageBox.warning(self, "Curved Shell Analysis", error)
        else:
            self.component.blockSignals(True)
            self.component.setCurrentIndex(1)
            self.component.blockSignals(False)
            self.draw()

    def analysis_stopped(self):
        # finished precedes deferred worker cleanup; avoid a blocking destructor.
        if self.thread is None:
            return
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
            return (
                QMessageBox.question(
                    self,
                    "Unsaved Curved Shell",
                    "Discard unsaved curved shell changes?",
                    QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Cancel,
                )
                == QMessageBox.StandardButton.Discard
            )
        return True

    def open_file(self):
        if self.thread is not None or not self.confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Open Curved Shell", "", "Curved Shell (*.pyniteshell)")
        if not path:
            return
        try:
            definition = ShellDefinition.open(path)
            self.install(definition.to_dict())
            self.undo.clear()
            self.path, self.saved = path, definition.to_dict()
        except (ValueError, OSError) as error:
            QMessageBox.warning(self, "Open Curved Shell", str(error))

    def save_file(self):
        if self.thread is not None or not self.apply():
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Curved Shell",
            self.path or "shell.pyniteshell",
            "Curved Shell (*.pyniteshell)",
        )
        if not path:
            return
        if not path.endswith(".pyniteshell"):
            path += ".pyniteshell"
        data = json.dumps(self.definition.to_dict(), indent=2, allow_nan=False).encode()
        file = QSaveFile(path)
        if not file.open(QIODevice.OpenModeFlag.WriteOnly) or file.write(data) != len(data) or not file.commit():
            QMessageBox.warning(self, "Save Curved Shell", file.errorString())
            return
        self.path, self.saved = path, self.definition.to_dict()

    def export_csv(self):
        if self.result is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export Shell Nodes", "shell-nodes.csv", "CSV (*.csv)")
        if not path:
            return
        try:
            write_shell_nodes_csv(path, self.result, self.definition.units)
        except (ValueError, OSError) as error:
            QMessageBox.warning(self, "Export Shell Nodes", str(error))

    def apply_theme(self):
        self.draw()

    def reject(self):
        if self.thread is not None:
            self.worker.cancel()
            self.status.setText("Cancelling curved shell analysis; close again after it stops")
            return
        if self.confirm_discard():
            if self.inspector is not None:
                self.inspector.reject()
            super().reject()

    def closeEvent(self, event):
        event.ignore()
        self.reject()
