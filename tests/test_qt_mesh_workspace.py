"""Native meshing controls, table edits, persistence, transfer and units."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("PYNITEGUI_NO_WEBENGINE", "1")
from PySide6.QtWidgets import QApplication
from pynitegui.qt.mesh_model import GENERATORS, MeshDefinition, mesh_geometry
from pynitegui.qt.mesh_workspace import MeshWorkspace, transfer_rectangle
from pynitegui.qt.plate_model import PlateDefinition


class MeshWorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = MeshWorkspace()

    def tearDown(self):
        self.window.pending = False
        self.window.saved = self.window.definition.to_dict()
        self.window.reject()
        self.window.deleteLater()
        self.app.processEvents()

    def test_all_generators_dynamic_options_and_undo(self):
        before = self.window.definition.to_dict()
        for generator in GENERATORS:
            self.window.generator.setCurrentIndex(self.window.generator.findData(generator))
            self.assertEqual(self.window.definition.generator, generator)
            self.assertEqual(set(self.window.parameter_fields), set(GENERATORS[generator][1]))
            self.assertTrue(self.window.apply())
            self.assertEqual(self.window.tabs.isTabEnabled(3), generator == "rectangle")
            self.assertEqual(self.window.analyze_action.isEnabled(), generator == "rectangle")
            self.assertEqual(self.window.analyze_shell_action.isEnabled(), generator != "rectangle")
            self.assertEqual(len(self.window.preview.payload["surfaces"]), len(self.window.model.meshes["Surface"].elements))
        while self.window.undo.canUndo():
            self.window.undo.undo()
        self.assertEqual(self.window.definition.to_dict(), before)

    def test_units_roundtrip_preserves_dimensions_and_modifiers(self):
        before = self.window.definition.to_dict()
        for key in ("si", "si_mm", "imperial_ft", "imperial"):
            self.window.units.setCurrentIndex(self.window.units.findData(key))
            self.assertEqual(self.window.definition.to_dict(), {**before, "unit_system": key})
            self.assertTrue(self.window.apply())

    def test_control_and_opening_tables_and_rect_transfer(self):
        self.window.add_control(axis="x", coordinate=20)
        self.window.add_opening()
        self.assertTrue(self.window.apply())
        self.assertEqual(self.window.definition.x_control, [20])
        self.assertEqual(len(self.window.definition.openings), 1)
        self.window.element_type.setCurrentText("Rect")
        self.assertTrue(self.window.apply())
        plate = PlateDefinition(pressure=-.0002)
        transfer_rectangle(self.window.definition, plate)
        self.assertEqual(plate.element_type, "Rect")
        self.assertEqual(plate.pressure, -.0002)
        self.assertEqual(plate.openings, self.window.definition.openings)
        self.assertEqual(plate.mesh_definition(), self.window.definition)

    def test_invalid_change_keeps_valid_model(self):
        before = self.window.definition.to_dict()
        self.window.parameter_fields["width"].setValue(-1)
        with patch("pynitegui.qt.mesh_workspace.QMessageBox.warning"):
            self.assertFalse(self.window.apply())
        self.assertEqual(self.window.definition.to_dict(), before)
        self.assertEqual(self.window.undo.count(), 0)

    def test_recipe_save_open_and_generated_export(self):
        with tempfile.TemporaryDirectory() as directory:
            recipe, export = (str(Path(directory)/name) for name in ("mesh.pynitemesh", "mesh.json"))
            with patch("pynitegui.qt.mesh_workspace.QFileDialog.getSaveFileName", return_value=(recipe, "")):
                self.window.save_file()
            self.assertEqual(MeshDefinition.open(recipe), self.window.definition)
            with patch("pynitegui.qt.mesh_workspace.QFileDialog.getSaveFileName", return_value=(export, "")):
                self.window.export_mesh()
            data = json.loads(Path(export).read_text())
            self.assertEqual(len(data["nodes"]), len(self.window.model.nodes))
            self.assertTrue(all(set(element["nodes"]) <= data["nodes"].keys() for element in data["elements"].values()))
            self.window.parameter_fields["width"].setValue(150)
            self.window.apply()
            with patch.object(self.window, "confirm_discard", return_value=True), patch(
                    "pynitegui.qt.mesh_workspace.QFileDialog.getOpenFileName", return_value=(recipe, "")):
                self.window.open_file()
            self.assertEqual(self.window.definition.parameters["width"], 120)

    def test_selection_only_rejects_nonrectangle_file(self):
        dialog = MeshWorkspace(selection_only=True)
        try:
            self.assertEqual(dialog.generator.count(), 1)
            with tempfile.TemporaryDirectory() as directory:
                path = str(Path(directory)/"annulus.pynitemesh")
                data = MeshDefinition(generator="annulus", parameters=dict(GENERATORS["annulus"][1])).to_dict()
                Path(path).write_text(json.dumps(data))
                with patch("pynitegui.qt.mesh_workspace.QFileDialog.getOpenFileName", return_value=(path, "")), patch(
                        "pynitegui.qt.mesh_workspace.QMessageBox.warning"):
                    dialog.open_file()
                self.assertEqual(dialog.definition.generator, "rectangle")
        finally:
            dialog.reject()
            dialog.deleteLater()

    def test_analyze_rectangle_handles_control_lines_and_warns_on_invalid_plate(self):
        self.window.parameter_fields["width"].setValue(100.)
        self.window.parameter_fields["height"].setValue(4.)
        self.window.common_fields["mesh_size"].setValue(100.)
        with patch("pynitegui.qt.mesh_workspace.QMessageBox.warning") as warning:
            self.window.analyze_rectangle()
        warning.assert_called_once()
        for coord in (20., 40., 60., 80.):
            self.window.add_control(axis="x", coordinate=coord)
        with patch("pynitegui.qt.plate_workspace.PlateWorkspace.exec") as run_plate:
            self.window.analyze_rectangle()
        run_plate.assert_called_once()

    def test_circumferential_division_spinbox_allows_max_mesh_elements(self):
        from pynitegui.qt.mesh_model import MAX_MESH_ELEMENTS
        definition = MeshDefinition(
            generator="annulus_ring",
            parameters={"outer_radius": 60.5, "inner_radius": 60., "num_quads": 1200},
        )
        dialog = MeshWorkspace(definition=definition)
        try:
            spin = dialog.parameter_fields["num_quads"]
            self.assertEqual(spin.maximum(), MAX_MESH_ELEMENTS)
            self.assertEqual(spin.value(), 1200)
        finally:
            dialog.pending = False
            dialog.saved = dialog.definition.to_dict()
            dialog.reject()
            dialog.deleteLater()

    def test_analyze_curved_shell_transfers_cylinder_frustum_and_annulus(self):
        from PySide6.QtWidgets import QDialog
        from pynitegui.qt.shell_workspace import ShellWorkspace

        self.assertFalse(self.window.analyze_shell_action.isEnabled())
        for generator in ("cylinder", "frustum", "annulus"):
            with self.subTest(generator=generator):
                self.window.generator.setCurrentIndex(self.window.generator.findData(generator))
                self.assertTrue(self.window.analyze_shell_action.isEnabled())
                self.assertFalse(self.window.analyze_action.isEnabled())
                captured = []

                def capture_exec(dialog):
                    captured.append(dialog.definition.to_dict())
                    return QDialog.DialogCode.Rejected

                with patch.object(ShellWorkspace, "exec", capture_exec):
                    self.window.analyze_shell_action.trigger()
                self.assertEqual(len(captured), 1)
                self.assertEqual(captured[0]["shape"], generator)
                self.assertEqual(captured[0]["parameters"], self.window.definition.parameters)
                self.assertEqual(captured[0]["mesh_size"], self.window.definition.mesh_size)
                self.assertEqual(captured[0]["thickness"], self.window.definition.thickness)
                self.assertEqual(captured[0]["axis"], self.window.definition.axis)
                self.assertEqual(captured[0]["unit_system"], self.window.definition.unit_system)


if __name__ == "__main__":
    unittest.main()
