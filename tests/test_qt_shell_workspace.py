"""Qt tests for Curved Shell workspace, staged loading, inspection dialog, and official UI hooks."""
import csv
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("PYNITEGUI_NO_WEBENGINE", "1")
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox, QSpinBox

from pynitegui.qt.model import Material
from pynitegui.qt.official_plate import PLATE_CATEGORY
from pynitegui.qt.official_shell import (
    SHELL_CATEGORY,
    SHELL_EXAMPLES,
    SHELL_NOTES,
    shell_example_definition,
)
from pynitegui.qt.shell_model import (
    COUNT_KEYS,
    MAX_SHELL_ELEMENTS,
    SHAPE_RINGS,
    SHELL_PARAMETERS,
    SHELL_SHAPES,
    ShellDefinition,
    analyze_shell,
)
from pynitegui.qt.shell_workspace import SHELL_COMPONENTS, ShellLoadsDialog, ShellWorkspace
from pynitegui.qt.surface_results import QUAD_SHEAR_LIMITATION
from pynitegui.qt.theme import configure_theme


class ShellWorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = ShellWorkspace()

    def tearDown(self):
        if self.window.thread is not None:
            self.window.worker.cancel()
            self.wait_until(lambda: self.window.thread is None)
        if self.window.inspector is not None:
            self.window.inspector.reject()
            self.window.inspector.deleteLater()
        self.window.pending = False
        self.window.saved = self.window.definition.to_dict()
        self.window.reject()
        self.window.deleteLater()
        configure_theme(self.app, "light")
        self.app.processEvents()

    def wait_until(self, predicate, timeout=30.0):
        deadline = time.monotonic() + timeout
        while not predicate() and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.005)
        self.assertTrue(predicate())

    def test_edit_shapes_dynamic_controls_apply_undo_redo(self):
        before = self.window.definition.to_dict()
        self.window.fields["mesh_size"].setValue(30.0)
        self.assertTrue(self.window.pending)
        self.assertTrue(self.window.apply())
        self.assertEqual(self.window.definition.mesh_size, 30.0)
        self.assertEqual(self.window.undo.count(), 1)
        self.window.undo.undo()
        self.assertEqual(self.window.definition.to_dict(), before)
        self.window.undo.redo()
        self.assertEqual(self.window.definition.mesh_size, 30.0)

        for shape in SHELL_SHAPES:
            with self.subTest(shape=shape):
                self.window.shape_box.setCurrentIndex(self.window.shape_box.findData(shape))
                self.assertEqual(self.window.definition.shape, shape)
                self.assertEqual(set(self.window.parameter_fields), set(SHELL_PARAMETERS[shape]))
                self.assertEqual(set(self.window.supports), set(SHAPE_RINGS[shape]))
                for key, widget in self.window.parameter_fields.items():
                    if key in COUNT_KEYS:
                        self.assertIsInstance(widget, QSpinBox)
                        self.assertEqual(widget.maximum(), MAX_SHELL_ELEMENTS)
                self.assertEqual(
                    self.window.normal_label.text(),
                    self.window.definition.positive_pressure_direction,
                )
                self.assertTrue(self.window.apply())

        while self.window.undo.canUndo():
            self.window.undo.undo()
        self.assertEqual(self.window.definition.to_dict(), before)

    def test_invalid_edit_is_atomic(self):
        before = self.window.definition.to_dict()
        self.window.fields["thickness"].setValue(-1.0)
        with patch("pynitegui.qt.shell_workspace.QMessageBox.warning") as warning:
            self.assertFalse(self.window.apply())
        warning.assert_called_once()
        self.assertEqual(self.window.definition.to_dict(), before)
        self.assertEqual(self.window.undo.count(), 0)

    def test_display_units_roundtrip_preserves_geometry_and_snapshot(self):
        definition = ShellDefinition(
            shape="cylinder",
            parameters={"radius": 60.0, "height": 120.0, "num_elements": 16},
            mesh_size=30.0,
            thickness=0.5,
            supports={"Bottom": "Radial roller", "Top": "Free"},
            load_case="Internal",
            pressure_cases={"Internal": {"kind": "uniform", "pressure": 0.01}},
            combinations={"Double": {"Internal": 2.0}},
        )
        self.window.install(definition.to_dict())
        self.window.run_analysis()
        self.wait_until(lambda: self.window.thread is None)
        self.assertIsNotNone(self.window.result)
        self.window.combination.setCurrentText("Double")
        self.window.component.setCurrentIndex(4)  # Membrane Sx
        snapshot_id = self.window.result["snapshot_id"]
        before = self.window.definition.to_dict()

        for key in ("si", "si_mm", "imperial_ft", "imperial"):
            self.window.units_box.setCurrentIndex(self.window.units_box.findData(key))
            self.assertEqual(self.window.definition.to_dict(), {**before, "unit_system": key})
            self.assertIsNotNone(self.window.result)
            self.assertEqual(self.window.result["snapshot_id"], snapshot_id)
            self.assertEqual(self.window.result["combination"], "Double")
            self.assertEqual(self.window.component.currentIndex(), 4)
            self.assertTrue(self.window.apply())

        self.window.undo.undo()
        self.assertEqual(self.window.definition.unit_system, "imperial_ft")
        self.assertEqual(self.window.result["snapshot_id"], snapshot_id)
        self.window.undo.redo()
        self.assertEqual(self.window.definition.unit_system, "imperial")
        self.assertEqual(self.window.result["snapshot_id"], snapshot_id)

    def test_file_save_open_unknown_format_and_discard_prompt(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "vessel.pyniteshell")
            with patch("pynitegui.qt.shell_workspace.QFileDialog.getSaveFileName", return_value=(path, "")):
                self.window.save_file()
            saved = ShellDefinition.open(path).to_dict()
            self.assertEqual(saved, self.window.definition.to_dict())

            self.window.parameter_fields["radius"].setValue(80.0)
            self.window.apply()
            with patch(
                "pynitegui.qt.shell_workspace.QMessageBox.question",
                return_value=QMessageBox.StandardButton.Cancel,
            ) as question:
                self.assertFalse(self.window.confirm_discard())
            question.assert_called_once()
            with patch.object(self.window, "confirm_discard", return_value=True), patch(
                "pynitegui.qt.shell_workspace.QFileDialog.getOpenFileName", return_value=(path, "")
            ):
                self.window.open_file()
            self.assertEqual(self.window.definition.to_dict(), saved)
            self.assertEqual(self.window.undo.count(), 0)

            Path(path).write_text('{"format": "pynitegui-plate", "version": 1}')
            with patch("pynitegui.qt.shell_workspace.QFileDialog.getOpenFileName", return_value=(path, "")), patch(
                "pynitegui.qt.shell_workspace.QMessageBox.warning"
            ) as warning:
                self.window.open_file()
            warning.assert_called_once()
            self.assertEqual(self.window.definition.to_dict(), saved)

    def test_loading_dialog_staged_pressure_kinds_combinations_and_self_weight(self):
        from pynitegui.qt.load_cases import CombinationEditor

        definition = ShellDefinition(
            shape="cylinder",
            parameters={"radius": 60.0, "height": 120.0, "num_elements": 12},
            mesh_size=30.0,
            material=Material("Steel", E=29000.0, nu=0.3, rho=490.0 / 1000.0 / 12.0**3),
            axis="Y",
            load_case="Hydro",
            pressure_cases={
                "Hydro": {"kind": "uniform", "pressure": 0.01},
                "AxialRamp": {"kind": "linear_axial", "start_pressure": 0.02, "end_pressure": 0.0},
            },
            combinations={"Service": {"Hydro": 1.0, "AxialRamp": 0.5}},
        )
        window = self.window
        window.install(definition.to_dict())
        before = window.definition.to_dict()

        dialog = ShellLoadsDialog(window, window.definition)
        try:
            # Switch primary case kind from uniform -> hydrostatic with clip_zero=True
            kind_box = dialog.cases.cellWidget(0, 2)
            kind_box.setCurrentIndex(kind_box.findData("hydrostatic"))
            dialog.cases.cellWidget(0, 3).setValue(0.000036)
            dialog.cases.cellWidget(0, 4).setValue(100.0)
            dialog.cases.cellWidget(0, 5).setChecked(True)

            # Enable vertical self-weight on primary case
            dialog.weight_case.setCurrentIndex(dialog.weight_case.findData("Hydro"))
            dialog.weight_factor.setValue(1.2)

            # Rename primary case Hydro -> Fluid
            dialog.cases.selectRow(0)
            with patch("pynitegui.qt.shell_workspace.QInputDialog.getText", return_value=("Fluid", True)):
                dialog.perform("cases", "edit")
            self.assertEqual(dialog.definition.load_case, "Fluid")
            self.assertEqual(dialog.definition.self_weight_case, "Fluid")
            self.assertEqual(dialog.definition.combinations["Service"], {"Fluid": 1.0, "AxialRamp": 0.5})

            # Cannot delete referenced case AxialRamp
            dialog.cases.selectRow(1)
            with patch("pynitegui.qt.shell_workspace.QMessageBox.warning") as warning:
                dialog.perform("cases", "delete")
            warning.assert_called_once()

            # Add new named combination via CombinationEditor
            editor = CombinationEditor(dialog, dialog.definition, "Ultimate", {"Fluid": 1.4, "AxialRamp": 1.2})
            editor.accept()
            with patch("pynitegui.qt.load_cases.CombinationEditor", return_value=editor), patch.object(
                editor, "exec", return_value=editor.DialogCode.Accepted
            ):
                dialog.perform("combinations", "add")
            editor.deleteLater()

            # Parent remains untouched while staged and if rejected
            self.assertEqual(window.definition.to_dict(), before)
            with patch("pynitegui.qt.shell_workspace.ShellLoadsDialog", return_value=dialog), patch.object(
                dialog, "exec", return_value=dialog.DialogCode.Rejected
            ):
                window.configure_loading()
            self.assertEqual(window.definition.to_dict(), before)
            self.assertEqual(window.undo.count(), 0)

            # Accepting commits as a single undoable ShellEdit
            dialog.accept()
            with patch("pynitegui.qt.shell_workspace.ShellLoadsDialog", return_value=dialog), patch.object(
                dialog, "exec", return_value=dialog.DialogCode.Accepted
            ):
                window.configure_loading()
            self.assertEqual(window.undo.count(), 1)
            self.assertEqual(window.definition.load_case, "Fluid")
            self.assertEqual(window.definition.pressure_cases["Fluid"]["kind"], "hydrostatic")
            self.assertTrue(window.definition.pressure_cases["Fluid"]["clip_zero"])
            self.assertEqual(window.definition.self_weight_case, "Fluid")
            self.assertEqual(window.definition.self_weight_factor, 1.2)
            self.assertEqual(window.definition.combinations["Ultimate"], {"Fluid": 1.4, "AxialRamp": 1.2})

            window.undo.undo()
            self.assertEqual(window.definition.to_dict(), before)
            window.undo.redo()
            self.assertEqual(window.definition.load_case, "Fluid")
        finally:
            dialog.deleteLater()

        # Switching axis away from Y allows opening Load Cases dialog to disable self-weight
        window.axis_box.setCurrentText("X")
        orig_init = ShellLoadsDialog.__init__

        def init_and_disable_weight(dlg, parent, draft):
            orig_init(dlg, parent, draft)
            self.assertTrue(dlg.weight_case.isEnabled())
            dlg.weight_case.setCurrentIndex(dlg.weight_case.findData(None))
            dlg.read_inputs()

        with patch.object(ShellLoadsDialog, "__init__", init_and_disable_weight), patch.object(
            ShellLoadsDialog, "exec", return_value=ShellLoadsDialog.DialogCode.Accepted
        ):
            window.configure_loading()
        self.assertEqual(window.definition.axis, "X")
        self.assertIsNone(window.definition.self_weight_case)

    def test_background_worker_analysis_cancellation_and_stale_clear(self):
        definition = ShellDefinition(
            shape="cylinder",
            parameters={"radius": 60.0, "height": 120.0, "num_elements": 16},
            mesh_size=30.0,
            supports={"Bottom": "Radial roller", "Top": "Free"},
            load_case="Internal",
            pressure_cases={"Internal": {"kind": "uniform", "pressure": 0.01}},
        )
        self.window.install(definition.to_dict())
        self.window.run_analysis()
        self.assertFalse(self.window.toolbar.isEnabled())
        self.assertTrue(self.window.cancel_button.isEnabled())
        self.wait_until(lambda: self.window.thread is None)
        self.assertIsNotNone(self.window.result)
        self.assertTrue(self.window.toolbar.isEnabled())
        self.assertTrue(self.window.export_action.isEnabled())
        self.assertTrue(self.window.inspect_action.isEnabled())
        self.assertEqual(self.window.component.currentIndex(), 1)
        self.assertIn("Force/moment equilibrium passed", self.window.status.text())
        self.assertIn("Max |u|", self.window.status.text())
        self.assertIn("Peak u_r", self.window.status.text())
        self.assertIn("Radial Rxn sum", self.window.status.text())

        previous = self.window.result
        self.assertTrue(self.window.apply())
        self.assertIs(self.window.result, previous)

        # Engineering edit clears results immediately
        self.window.fields["thickness"].setValue(0.75)
        self.assertIsNone(self.window.result)
        self.assertFalse(self.window.export_action.isEnabled())
        self.assertFalse(self.window.inspect_action.isEnabled())
        self.assertEqual(self.window.component.currentIndex(), 0)

        # Cancellation on larger mesh (bin_hopper) cleans up without freezing
        bin_def = shell_example_definition("official_circular_bin")
        self.window.install(bin_def.to_dict())
        self.window.run_analysis()
        self.window.cancel_button.click()
        self.wait_until(lambda: self.window.thread is None)
        self.assertIsNone(self.window.result)
        self.assertIn("cancelled", self.window.status.text().lower())

    def test_3d_contours_deformed_overlay_2d_meridional_quad_shear_and_csv(self):
        # Coarsened bin_hopper for fast full-component rendering of multi-part shell (Frustum + Cylinder)
        gamma_w = 62.4 / 1000.0 / 12.0**3
        bin_def = ShellDefinition(
            shape="bin_hopper",
            parameters={"radius": 90.0, "hopper_radius": 18.0, "shell_height": 180.0, "hopper_height": 90.0},
            mesh_size=24.0,
            thickness=0.25,
            unit_system="si",
            supports={"Springline": "Pinned", "Top rim": "Free", "Hopper outlet": "Free"},
            load_case="Hydrostatic",
            load_factor=1.4,
            pressure_cases={
                "Hydrostatic": {
                    "kind": "hydrostatic",
                    "fluid_density": gamma_w,
                    "fill_level": 180.0,
                    "clip_zero": False,
                }
            },
            combinations={"1.0F": {"Hydrostatic": 1.0}},
        )
        self.window.install(bin_def.to_dict())
        result = analyze_shell(bin_def)
        self.window.analysis_finished(result, "")
        self.assertEqual(self.window.combination.count(), 2)

        # Quad shear component is disabled with QUAD_SHEAR_LIMITATION note
        shear_idx = self.window.component.findData("shear_unavailable")
        self.assertFalse(self.window.component.model().item(shear_idx).isEnabled())
        self.assertEqual(self.window.component.itemData(shear_idx, Qt.ItemDataRole.ToolTipRole), QUAD_SHEAR_LIMITATION)
        self.assertEqual(self.window.recovery_note.text(), QUAD_SHEAR_LIMITATION)
        self.window.component.setCurrentIndex(shear_idx)
        self.assertNotEqual(self.window.component.currentIndex(), shear_idx)

        # Render every enabled component in 3D mode (including deformed overlay) AND 2D meridional mode
        for view in ("3d", "2d"):
            self.window.view_mode.setCurrentIndex(self.window.view_mode.findData(view))
            for idx in range(len(SHELL_COMPONENTS)):
                if SHELL_COMPONENTS[idx][1] == "shear_unavailable":
                    continue
                with self.subTest(view=view, component=SHELL_COMPONENTS[idx][0]):
                    self.window.component.setCurrentIndex(idx)
                    self.window.canvas.draw()
                    if view == "3d":
                        self.assertTrue(self.window.ax.collections)
                        if idx > 0:
                            self.assertEqual(len(self.window.figure.axes), 2)
                    else:
                        # Two parts (Frustum + Cylinder) plotted + zero line
                        self.assertGreaterEqual(len(self.window.ax.lines), 3)

        # Deformed overlay renders cleanly in 3D mode
        self.window.view_mode.setCurrentIndex(self.window.view_mode.findData("3d"))
        self.window.component.setCurrentIndex(2)  # u_r
        self.window.deform_check.setChecked(True)
        self.window.canvas.draw()
        self.assertGreaterEqual(len(self.window.ax.collections), 2)
        self.assertIn("Deformed", self.window.ax.get_title())
        self.window.deform_check.setChecked(False)

        # Flat annular plate renders cleanly in both 3D and 2D modes
        ann_def = ShellDefinition(
            shape="annulus",
            parameters={"outer_radius": 60.0, "inner_radius": 20.0},
            mesh_size=15.0,
            thickness=1.0,
            supports={"Outer rim": "Clamped", "Inner rim": "Free"},
            load_case="P",
            pressure_cases={"P": {"kind": "uniform", "pressure": 0.001}},
        )
        self.window.install(ann_def.to_dict())
        self.window.analysis_finished(analyze_shell(ann_def), "")
        self.window.view_mode.setCurrentIndex(self.window.view_mode.findData("2d"))
        self.window.component.setCurrentIndex(3)  # u_s
        self.window.canvas.draw()
        self.assertIn("Radius r", self.window.ax.get_xlabel())

        # Export Nodes CSV in SI units
        self.window.install(bin_def.to_dict())
        self.window.analysis_finished(result, "")
        self.window.combination.setCurrentText("1.0F")
        with tempfile.TemporaryDirectory() as directory:
            csv_path = str(Path(directory) / "shell-nodes.csv")
            with patch("pynitegui.qt.shell_workspace.QFileDialog.getSaveFileName", return_value=(csv_path, "")):
                self.window.export_csv()
            with open(csv_path, newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), len(result["node_names"]))
            self.assertIn("RxnFY (kN)", rows[0])
            self.assertEqual(rows[0]["Combination"], "1.0F")
            self.assertEqual(rows[0]["Snapshot"], result["snapshot_id"])

    def test_shell_inspector_probes_table_csv_units_and_stale_clear(self):
        definition = ShellDefinition(
            shape="cylinder",
            parameters={"radius": 60.0, "height": 120.0, "num_elements": 16},
            mesh_size=30.0,
            thickness=0.5,
            supports={"Bottom": "Radial roller", "Top": "Free"},
            load_case="Internal",
            pressure_cases={"Internal": {"kind": "uniform", "pressure": 0.01}},
            combinations={"Reversed": {"Internal": -2.0}},
        )
        window = self.window
        window.install(definition.to_dict())
        self.assertFalse(window.inspect_action.isEnabled())
        result = analyze_shell(definition)
        window.analysis_finished(result, "")
        self.assertTrue(window.inspect_action.isEnabled())

        window.inspect_results()
        inspector = window.inspector
        self.app.processEvents()
        self.assertEqual(inspector.table.rowCount(), len(result["element_names"]))
        self.assertIn("Global XYZ", inspector.probe.text())
        self.assertIn("Radius r", inspector.probe.text())
        self.assertIn("Axial s", inspector.probe.text())
        self.assertIn("Local unit axes", inspector.probe.text())
        self.assertIn(QUAD_SHEAR_LIMITATION, inspector.probe.text())
        self.assertTrue(window.probe_artists)

        # Selecting an element + off-centre xi/eta updates probe and Return does not trigger CSV export
        target_el = result["element_names"][3]
        inspector.select_probe(target_el, 0.4, -0.6)
        self.assertEqual(inspector.element.currentText(), target_el)
        self.assertAlmostEqual(inspector.xi.value(), 0.4)
        self.assertAlmostEqual(inspector.eta.value(), -0.6)
        with patch("pynitegui.qt.shell_inspection_dialog.QFileDialog.getSaveFileName") as picker:
            inspector.xi.setFocus()
            QTest.keyClick(inspector.xi, Qt.Key.Key_Return)
        picker.assert_not_called()
        self.assertTrue(inspector.isVisible())

        # Combination switch updates probe values without re-solving and keeps xi/eta
        sx_before = inspector.probe_data["Sx"]
        snapshot = window.result["snapshot_id"]
        window.combination.setCurrentText("Reversed")
        self.assertEqual(window.result["snapshot_id"], snapshot)
        self.assertAlmostEqual(inspector.probe_data["Sx"], -2.0 * sx_before, places=9)
        self.assertAlmostEqual(inspector.xi.value(), 0.4)

        # Display unit switch keeps snapshot and updates readout units
        window.units_box.setCurrentIndex(window.units_box.findData("si"))
        self.assertEqual(window.result["snapshot_id"], snapshot)
        self.assertIn("kN-m/m", inspector.probe.text())
        self.assertIn("MPa", inspector.probe.text())

        # Export Probe CSV and Element Centres CSV
        with tempfile.TemporaryDirectory() as directory:
            for single in (True, False):
                path = str(Path(directory) / ("probe.csv" if single else "centres.csv"))
                with patch("pynitegui.qt.shell_inspection_dialog.QFileDialog.getSaveFileName", return_value=(path, "")):
                    inspector.export_csv(single)
                with open(path, newline="", encoding="utf-8") as stream:
                    rows = list(csv.DictReader(stream))
                self.assertEqual(len(rows), 1 if single else len(result["element_names"]))
                self.assertEqual(rows[0]["Snapshot"], snapshot)
                self.assertEqual(rows[0]["Combination"], "Reversed")
                self.assertEqual(rows[0]["Shear note"], QUAD_SHEAR_LIMITATION)
                if single:
                    self.assertAlmostEqual(float(rows[0]["xi"]), 0.4)
                    self.assertAlmostEqual(float(rows[0]["eta"]), -0.6)

        # Table row selection syncs probe to centre (0, 0)
        inspector.table.selectRow(0)
        self.assertEqual(inspector.xi.value(), 0.0)
        self.assertEqual(inspector.eta.value(), 0.0)

        # Recovery failure clears table cleanly and recovers on retry
        with patch("pynitegui.qt.shell_inspection_dialog.shell_probe_table", side_effect=ValueError("Bad probe")):
            inspector.key = object()
            window.draw()
        self.assertIsNone(inspector.result)
        self.assertEqual(inspector.table.rowCount(), 0)
        self.assertFalse(inspector.export_probe.isEnabled())
        self.assertIn("Bad probe", inspector.probe.text())
        window.draw()
        self.assertEqual(inspector.table.rowCount(), len(result["element_names"]))
        self.assertTrue(inspector.export_probe.isEnabled())

        # Closing inspector clears probe highlight; reopening reuses inspector
        inspector.reject()
        self.assertEqual(window.probe_artists, [])
        window.inspect_results()
        self.assertIs(window.inspector, inspector)

        # Engineering edit clears stale inspector state completely
        window.fields["thickness"].setValue(0.8 * window.definition.units.length_factor)
        self.assertIsNone(window.result)
        self.assertIsNone(inspector.result)
        self.assertIsNone(inspector.probe_data)
        self.assertEqual(inspector.table.rowCount(), 0)
        self.assertFalse(inspector.export_probe.isEnabled())
        self.assertFalse(inspector.export_centres.isEnabled())
        self.assertFalse(window.inspect_action.isEnabled())
        self.assertEqual(window.probe_artists, [])


class OfficialShellUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_tools_menu_examples_menu_browser_and_mcp_mode(self):
        from pynitegui.qt.app import MainWindow
        from pynitegui.qt.example_browser import ExampleBrowser

        window = MainWindow()
        window.project.unit_system = "si"
        browser = ExampleBrowser(window)
        before = (window.project.to_dict(), window.revision, window.saved, window.undo.count())
        captured = []

        def capture_exec(dialog):
            captured.append((dialog.windowTitle(), dialog.definition.to_dict()))
            self.assertIsNone(dialog.result)
            return QDialog.DialogCode.Rejected

        try:
            # 1. ExampleBrowser shows Curved Shells category, preview, notes, and summary without solving
            self.assertGreaterEqual(browser.category.findData(SHELL_CATEGORY), 0)
            browser.search.setText("circular bin")
            self.assertEqual(browser.selected_key, "official_circular_bin")
            details = browser.details.toPlainText()
            self.assertIn("Separate curved shell workspace", details)
            self.assertIn(SHELL_NOTES["official_circular_bin"][0], details)
            self.assertIn(SHELL_NOTES["official_circular_bin"][1], details)
            self.assertFalse(browser.preview.grab().isNull())

            # 2. PLATE_CATEGORY remains unrenamed alongside SHELL_CATEGORY in File > Examples
            example_cats = [a.text() for a in window.examples_menu.actions()]
            self.assertIn(PLATE_CATEGORY, example_cats)
            self.assertIn(SHELL_CATEGORY, example_cats)
            shell_menu = next(a.menu() for a in window.examples_menu.actions() if a.text() == SHELL_CATEGORY)
            self.assertEqual([a.data() for a in shell_menu.actions()], list(SHELL_EXAMPLES))

            # 3. Tools > Curved Shell Analysis (Experimental)... opens standalone workspace
            tools_action = next(
                a for a in window.tools_menu.actions() if "Curved Shell Analysis (Experimental)" in a.text()
            )
            with patch.object(ShellWorkspace, "exec", capture_exec), patch.object(
                window, "confirm_discard"
            ) as discard:
                tools_action.trigger()
                shell_menu.actions()[0].trigger()

                def accept_bin(dlg):
                    dlg.search.setText("circular bin")
                    dlg.accept()
                    return QDialog.DialogCode.Accepted

                with patch.object(ExampleBrowser, "exec", accept_bin):
                    window.browse_examples()
                discard.assert_not_called()

            self.assertEqual(len(captured), 3)
            # Tools menu opens default cylinder in current SI units
            self.assertEqual(captured[0][1]["unit_system"], "si")
            self.assertEqual(captured[0][1]["shape"], "cylinder")
            # Examples menu & ExampleBrowser open official_circular_bin in SI units
            expected_bin = shell_example_definition("official_circular_bin", unit_system="si").to_dict()
            self.assertEqual(captured[1][1], expected_bin)
            self.assertEqual(captured[2][1], expected_bin)
            self.assertIn("Circular Bin", captured[1][0])
            # Main frame model & unsaved work remain untouched
            self.assertEqual(before, (window.project.to_dict(), window.revision, window.saved, window.undo.count()))

            # 4. mcp_mode suppresses modal dialogs for both example() and show_shell_workspace()
            window.mcp_mode = True
            with patch.object(ShellWorkspace, "exec") as exec_mock:
                window.example("official_circular_bin")
                window.show_shell_workspace()
                exec_mock.assert_not_called()
            window.mcp_mode = False
        finally:
            browser.reject()
            browser.deleteLater()
            window.saved = window.project.to_dict()
            window.close()
            window.deleteLater()
            self.app.processEvents()


if __name__ == "__main__":
    unittest.main()
