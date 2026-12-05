"""Modeless local curved-shell inspection, refreshed by its owning workspace snapshot."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from .results_panel import ResultDelegate, ResultsPanel
from .shell_inspection import inspect_shell, shell_probe_table, write_shell_probes_csv
from .surface_results import QUAD_SHEAR_LIMITATION


class ShellInspector(QDialog):
    probe_changed = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Curved Shell Result Inspection")
        self.resize(1080, 640)
        self.result, self.units, self.probe_data = None, None, None
        self.key, self.loading = object(), False

        layout = QVBoxLayout(self)
        self.context = QLabel()
        self.context.setWordWrap(True)
        self.context.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.context)

        self.tools = QWidget()
        tools = QHBoxLayout(self.tools)
        tools.setContentsMargins(0, 0, 0, 0)
        self.element = QComboBox()
        self.element.setObjectName("shell_probe_element")
        self.element.setAccessibleName("Shell probe element")
        tools.addWidget(QLabel("Element"))
        tools.addWidget(self.element, 1)

        self.xi, self.eta = QDoubleSpinBox(), QDoubleSpinBox()
        for label, control in (("xi", self.xi), ("eta", self.eta)):
            control.setObjectName("shell_probe_" + label)
            control.setRange(-1.0, 1.0)
            control.setDecimals(6)
            control.setSingleStep(0.1)
            control.setKeyboardTracking(False)
            control.setAccessibleName("Shell probe " + label)
            tools.addWidget(QLabel(label))
            tools.addWidget(control)
            control.valueChanged.connect(self.update_probe)
        layout.addWidget(self.tools)
        self.element.currentTextChanged.connect(self.update_probe)

        self.note_label = QLabel(
            "Select an element centre row or choose an element and natural coordinates xi, eta in [-1, +1]; "
            "(0, 0) is the element centre. Moments and membrane stresses are recovered locally on the selected "
            "element without nodal averaging. " + QUAD_SHEAR_LIMITATION
        )
        self.note_label.setWordWrap(True)
        layout.addWidget(self.note_label)

        self.probe = QLabel()
        self.probe.setWordWrap(True)
        self.probe.setTextFormat(Qt.TextFormat.PlainText)
        self.probe.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.probe)

        self.table = QTableWidget()
        self.table.setObjectName("shell_element_results")
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setItemDelegate(ResultDelegate(self.table))
        self.table.setSortingEnabled(True)
        self.table.itemSelectionChanged.connect(self.choose_row)
        layout.addWidget(self.table, 1)

        row = QHBoxLayout()
        self.export_centres = QPushButton("Export Element Centres CSV…")
        self.export_probe = QPushButton("Export Probe CSV…")
        for button in (self.export_centres, self.export_probe):
            button.setAutoDefault(False)
        self.export_centres.clicked.connect(lambda: self.export_csv(False))
        self.export_probe.clicked.connect(lambda: self.export_csv(True))
        row.addWidget(self.export_centres)
        row.addWidget(self.export_probe)
        row.addStretch()

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        for button in buttons.buttons():
            button.setAutoDefault(False)
        buttons.rejected.connect(self.reject)
        row.addWidget(buttons)
        layout.addLayout(row)

        self.set_snapshot(None, None)

    def set_snapshot(self, result, units):
        key = (result["snapshot_id"], result["combination"], units.key) if result else None
        if key == self.key:
            return
        old_element = (
            self.element.currentText()
            if result and self.result and result["snapshot_id"] == self.result["snapshot_id"]
            else ""
        )
        self.key, self.result, self.units, self.loading = key, result, units, True
        self.probe_data = None
        self.element.clear()
        self.tools.setEnabled(result is not None)
        self.export_centres.setEnabled(result is not None)
        self.export_probe.setEnabled(False)
        if result is None:
            self.table.setRowCount(0)
            self.context.setText("Run curved shell analysis to inspect results.")
            self.probe.setText("No current curved shell snapshot.")
        else:
            self.context.setText(
                f"{result['combination']} | Snapshot {result['snapshot_id']} | {result['analyzed_at']}\n"
                + "; ".join(f"{case} × {factor:g}" for case, factor in result["factors"].items())
            )
            try:
                headers, rows = shell_probe_table(result, units)
                ResultsPanel.populate(self.table, headers, rows)
                self.element.addItems(result["element_names"])
                self.element.setCurrentIndex(max(0, self.element.findText(old_element)))
                if not old_element:
                    self.xi.setValue(0.0)
                    self.eta.setValue(0.0)
            except ValueError as error:
                self.result, self.key = None, object()
                self.table.setRowCount(0)
                self.tools.setEnabled(False)
                self.export_centres.setEnabled(False)
                self.probe.setText(f"Curved shell inspection unavailable: {error}")
        self.loading = False
        if self.result is not None:
            self.update_probe(notify=False)

    def update_probe(self, *_, notify=True):
        if self.loading or self.result is None or not self.element.currentText():
            return
        try:
            data = inspect_shell(self.result, self.element.currentText(), self.xi.value(), self.eta.value())
            self.probe_data = data
            units = self.units
            lf = units.length_factor
            mf = units.force_factor
            sf = units.factor("stress")
            pf = units.factor("pressure")
            moments = " | ".join(
                f"{key} {data[key] * mf:.7g} {units.moment}/{units.length}" for key in ("Mx", "My", "Mxy")
            )
            membrane = " | ".join(
                f"{key} {data[key] * sf:.7g} {units.stress}" for key in ("Sx", "Sy", "Txy")
            )
            axes_text = "; ".join(
                f"{axis}=({vec[0]:.6g}, {vec[1]:.6g}, {vec[2]:.6g})"
                for axis, vec in zip("xyz", data["axes"])
            )
            xyz_text = ", ".join(f"{v * lf:.7g}" for v in data["global_position"])
            disp_text = ", ".join(f"{v * lf:.7g}" for v in data["displacement"])
            self.probe.setText(
                f"{data['element']} ({data['part']}) | xi {data['xi']:g}, eta {data['eta']:g}\n"
                f"Global XYZ: {xyz_text} {units.length} | "
                f"Radius r: {data['radius'] * lf:.7g} {units.length} | "
                f"Axial s: {data['axial'] * lf:.7g} {units.length}\n"
                f"Displacement u: ({disp_text}) {units.length} | "
                f"Radial u_r: {data['radial_displacement'] * lf:.7g} {units.length}\n"
                f"{moments}\n"
                f"{membrane}\n"
                f"Applied element pressure: {data['applied_pressure'] * pf:.7g} {units.pressure} | "
                f"Target pressure: {data['target_pressure'] * pf:.7g} {units.pressure}\n"
                f"Local unit axes: {axes_text}\n"
                f"Transverse shear: {data['shear_note']}"
            )
            self.export_probe.setEnabled(True)
        except ValueError as error:
            self.probe_data = None
            self.export_probe.setEnabled(False)
            self.probe.setText(str(error))
        if notify:
            self.probe_changed.emit()

    def choose_row(self):
        rows = self.table.selectionModel().selectedRows()
        if rows:
            item = self.table.item(rows[0].row(), 0)
            if item is not None:
                self.select_probe(item.text(), 0.0, 0.0)

    def select_probe(self, element, xi, eta):
        if self.result is None or element not in self.result["element_names"]:
            return
        self.loading = True
        self.element.setCurrentText(element)
        self.xi.setValue(xi)
        self.eta.setValue(eta)
        self.loading = False
        self.update_probe()

    def export_csv(self, single):
        if self.result is None or (single and self.probe_data is None):
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Shell Probe" if single else "Export Shell Element Centres",
            "shell-probe.csv" if single else "shell-elements.csv",
            "CSV (*.csv)",
        )
        if path:
            try:
                write_shell_probes_csv(path, self.result, self.units, [self.probe_data] if single else None)
            except (ValueError, OSError) as error:
                QMessageBox.warning(self, "Export Shell Results", str(error))
