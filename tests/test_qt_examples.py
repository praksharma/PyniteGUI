"""Example catalog validity, responses, fresh data, and safe menu loading."""
import contextlib
import io
import math
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("PYNITEGUI_NO_WEBENGINE", "1")
from PySide6.QtWidgets import QApplication
from pynitegui.qt.analysis import analyze
from pynitegui.qt.app import MainWindow
from pynitegui.qt.examples import EXAMPLES, EXAMPLE_GROUPS, example_project


def solve(project):
    with contextlib.redirect_stdout(io.StringIO()):
        return analyze(project)


class ExampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_every_example_valid_and_all_combinations_solve(self):
        for key in EXAMPLES:
            with self.subTest(key=key):
                project = example_project(key)
                self.assertEqual(project.analysis_topology_issues(), [])
                self.assertEqual(project.analysis_release_issues(), [])
                result = solve(project)
                for combination in project.combinations:
                    self.assertTrue(all(math.isfinite(value) for row in result.for_combination(combination).displacements.values()
                                        for value in row if value is not None))

    def test_imperial_and_si_have_same_physical_model(self):
        for key in EXAMPLES:
            imperial, si = example_project(key).to_dict(), example_project(key, "si").to_dict()
            self.assertEqual(si.pop("unit_system"), "si")
            imperial.pop("unit_system")
            for document in (imperial, si):
                for recipe in document.get("surfaces", {}).values():
                    recipe.pop("unit_system")
            self.assertEqual(imperial, si)

    def test_fresh_models_and_unknown_key(self):
        first = example_project("portal")
        first.nodes["N1"].x = 100
        self.assertEqual(example_project("portal").nodes["N1"].x, 0)
        with self.assertRaises(ValueError):
            example_project("missing")

    def test_cantilever_resultants(self):
        result = solve(example_project("cantilever"))
        force_y = 0.015 * 240 * 0.6 + 2 * math.sin(math.radians(60)) + 3
        moment = 0.015 * 144 * 72 + 2 * math.sin(math.radians(60)) * 156 + 3 * 240 + 40
        self.assertAlmostEqual(result.reactions["N1"][0], -1)
        self.assertAlmostEqual(result.reactions["N1"][1], force_y)
        self.assertAlmostEqual(result.reactions["N1"][2], moment)

    def test_groups_cover_each_stable_example_identifier_once(self):
        keys = [key for group in EXAMPLE_GROUPS.values() for key in group]
        self.assertEqual(set(keys), set(EXAMPLES))
        self.assertEqual(len(keys), len(set(keys)))
        self.assertTrue(all(EXAMPLE_GROUPS.values()))

    def test_new_examples_are_fresh_and_round_trip_in_all_unit_presets(self):
        from pynitegui.qt.model import Project
        from pynitegui.qt.official_examples import SOURCES
        from pynitegui.qt.units import UNIT_SYSTEMS
        for key in ("p_delta_column", "3d_multistorey_slabs", "gerber", "three_hinged_arch", *SOURCES):
            for units in UNIT_SYSTEMS:
                project = example_project(key, units)
                before = project.to_dict()
                self.assertEqual(Project.from_dict(before).to_dict(), before)
                project.nodes[next(iter(project.nodes))].x = 99
                if key == "3d_multistorey_slabs":
                    project.surface_pressures["Floor1"]["Dead"] = 99
                    project.surfaces["Floor1"].material.E = 99
                self.assertEqual(example_project(key, units).to_dict(), before)

    def test_menu_loads_each_distinct_example_as_unsaved_in_current_units(self):
        window = MainWindow()
        window.project.unit_system = "si"
        with patch.object(window, "confirm_discard", return_value=True):
            from pynitegui.qt.official_plate import PLATE_CATEGORY
            from pynitegui.qt.official_shell import SHELL_CATEGORY
            self.assertEqual([a.text() for a in window.examples_menu.actions()], [*EXAMPLE_GROUPS, PLATE_CATEGORY, SHELL_CATEGORY])
            # Plate and curved shell entries open independent documents; exercised separately.
            categories = window.examples_menu.actions()[:-2]
            self.assertEqual([action.text() for action in categories], list(EXAMPLE_GROUPS))
            actions = []
            for category in categories:
                submenu = category.menu()
                self.assertIsNotNone(submenu)
                self.assertEqual([action.data() for action in submenu.actions()], list(EXAMPLE_GROUPS[category.text()]))
                actions.extend(submenu.actions())
            self.assertEqual(len(actions), len(EXAMPLES))
            for action in actions:
                key = action.data()
                self.assertEqual(action.text(), EXAMPLES[key])
                action.trigger()
                self.assertEqual(window.project.to_dict(), example_project(key, "si").to_dict())
                self.assertIsNone(window.path)
                self.assertNotEqual(window.project.to_dict(), window.saved)
                self.assertIsNone(window.result)
        window.saved = window.project.to_dict()
        window.close()
        window.deleteLater()
        self.app.processEvents()

    def test_cancelled_example_keeps_active_model(self):
        window = MainWindow()
        before = window.project.to_dict()
        with patch.object(window, "confirm_discard", return_value=False):
            window.example("cantilever")
        self.assertEqual(window.project.to_dict(), before)
        window.close()
        window.deleteLater()
        self.app.processEvents()
