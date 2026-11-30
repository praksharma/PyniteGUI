"""Member queries and extrema use solved local values, not screen interpolation."""
import contextlib
import io
import os
import unittest
from types import SimpleNamespace
import numpy as np
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from pynitegui.qt.analysis import analyze
from pynitegui.qt.diagrams import DiagramDialog, member_values, member_result_rows
from pynitegui.qt.model import Project, Load


def example():
    project = Project()
    project.add_member((0, 0), (240, 0))
    project.nodes["N1"].support = "pin"
    project.nodes["N2"].support = "roller"
    project.loads["L1"] = Load("L1", "M1", "FY", -10)
    project.set_combination("Double", {"Case 1": 2})
    with contextlib.redirect_stdout(io.StringIO()):
        result = analyze(project)
    return project, result


class InspectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_jump_sides_and_exact_interior_value(self):
        project, result = example()
        left = member_values(project, result, "M1", 120, "left")
        right = member_values(project, result, "M1", 120, "right")
        self.assertAlmostEqual(left[1], 5)
        self.assertAlmostEqual(right[1], -5)
        self.assertAlmostEqual(left[2], -600, places=4)
        self.assertAlmostEqual(right[2], -600, places=4)
        self.assertAlmostEqual(member_values(project, result, "M1", 60)[2], -300)
        with self.assertRaises(ValueError):
            member_values(project, result, "M1", 241)

    def test_near_coincident_load_breaks_keep_the_one_sided_jump(self):
        from pynitegui.qt.diagrams import member_breaks, sample_member
        from pynitegui.qt.spatial_model import SpatialLoad, SpatialMember, SpatialNode, SpatialProject
        from pynitegui.qt.spatial_results import inspect_member, member_breaks as spatial_breaks, sampled_member
        project = Project()
        project.add_member((0, 0), (120, 0))
        project.nodes["N1"].support = "pin"
        project.nodes["N2"].support = "roller"
        project.loads["L1"] = Load("L1", "M1", "FY", -20., .5)
        project.loads["L2"] = Load("L2", "M1", "FY", -.1, .5 + 1e-12, "distributed", -.1, 1.)
        with contextlib.redirect_stdout(io.StringIO()):
            result = analyze(project)
        self.assertEqual(member_breaks(project, "M1")[1], [0., 60., 120.])
        left, right = (member_values(project, result, "M1", 60., side)[1] for side in ("left", "right"))
        self.assertAlmostEqual(left - right, 20., places=5)
        data = sample_member(project, result, "M1")
        index = np.where(np.diff(data["x"]) == 0)[0][0]
        self.assertAlmostEqual(data["shear"][index] - data["shear"][index + 1], 20., places=5)
        spatial = SpatialProject()
        spatial.nodes["N1"] = SpatialNode("N1", 0, 0, z=0, support="fixed")
        spatial.nodes["N2"] = SpatialNode("N2", 120, 0, z=0, support="fixed")
        spatial.members["M1"] = SpatialMember("M1", "N1", "N2")
        spatial.loads["L1"] = SpatialLoad("L1", "M1", "FY", -20., .5)
        spatial.loads["L2"] = SpatialLoad("L2", "M1", "FY", -.1, .5 + 1e-12, "distributed", -.1, 1.)
        with contextlib.redirect_stdout(io.StringIO()):
            spatial_result = analyze(spatial)
        self.assertEqual(spatial_breaks(spatial, "M1", spatial_result)[1], [0., 60., 120.])
        left, right = (inspect_member(spatial, spatial_result, "M1", 60., side)[1] for side in ("left", "right"))
        self.assertAlmostEqual(left - right, 20., places=5)
        xs, values, _ = sampled_member(spatial, spatial_result, "M1")
        index = np.where(np.diff(xs) == 0)[0][0]
        self.assertAlmostEqual(values[index, 1] - values[index + 1, 1], 20., places=5)

    def test_end_and_extrema_rows(self):
        project, result = example()
        rows = member_result_rows(project, result)
        self.assertEqual([row[1] for row in rows], ["Start", "End", "Minimum", "Maximum"])
        self.assertEqual(rows[0][2], 0)
        self.assertEqual(rows[1][2], 240)
        self.assertIsNone(rows[2][2])
        self.assertAlmostEqual(rows[2][5], -600)
        self.assertAlmostEqual(rows[3][4], 5)
        self.assertAlmostEqual(rows[2][4], -5)
        self.assertLess(rows[2][6], 0)

    def test_dialog_query_units_combination_and_click(self):
        project, result = example()
        dialog = DiagramDialog(None, project, result)
        dialog.distance.setValue(120)
        self.assertAlmostEqual(float(dialog.inspection_values.item(0, 1).text()), -5)
        dialog.inspection_side.setCurrentText("Left side")
        self.assertAlmostEqual(float(dialog.inspection_values.item(0, 1).text()), 5)
        dialog.set_unit_system("si")
        self.assertAlmostEqual(dialog.distance.value(), 3.048)
        self.assertAlmostEqual(float(dialog.inspection_values.item(0, 1).text()), 22.2411, places=4)
        self.assertEqual(dialog.member_results.horizontalHeaderItem(5).text(), "Mz (kN-m)")
        self.assertAlmostEqual(float(dialog.member_results.item(2, 5).text()), -600 * 4.4482216152605 * 0.0254, places=3)
        dialog.select_combination("Double")
        self.assertAlmostEqual(float(dialog.inspection_values.item(0, 1).text()), 44.4822, places=4)
        dialog.inspect_click(SimpleNamespace(button=1, inaxes=dialog.member_figure.axes[0], xdata=1.524))
        self.assertAlmostEqual(dialog.inspection_x, 60)
        self.assertEqual(len(dialog.probes), 4)
        dialog.close()
        self.app.processEvents()


if __name__ == "__main__":
    unittest.main()
