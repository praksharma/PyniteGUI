"""Independent transverse plate checks and bounded mesh/persistence contracts."""
from dataclasses import replace
import math
import unittest

import numpy as np

from pynitegui.qt.plate_model import PlateDefinition, PLANES, build_plate, plate_geometry, analyze_plate
from pynitegui.qt.model import Material


class PlateModelTests(unittest.TestCase):
    def test_roundtrip_and_regeneration(self):
        definition = PlateDefinition()
        self.assertEqual(PlateDefinition.from_dict(definition.to_dict()), definition)
        coarse = build_plate(definition)
        fine = build_plate(replace(definition, mesh_size=7.5))
        self.assertEqual(len(coarse.quads), 64)
        self.assertEqual(len(fine.quads), 256)
        self.assertEqual(definition.edges, dict.fromkeys(definition.edges, "Simply supported"))
        self.assertEqual(definition.to_dict(), PlateDefinition().to_dict())
        for model in (coarse, fine):
            self.assertTrue(all(node.support_DZ for node in model.nodes.values() if node.X == 0))

    def test_mesh_planes_and_local_winding(self):
        for plane in PLANES:
            definition = PlateDefinition(plane=plane, width=60, height=90, mesh_size=30)
            model = build_plate(definition)
            _, points, cells = plate_geometry(model, definition)
            self.assertEqual(len(cells), 6)
            np.testing.assert_allclose(points.max(axis=0), [60, 90])
            for quad in model.quads.values():
                np.testing.assert_allclose(quad.T()[2, :3], definition.normal)

    def test_invalid_inputs(self):
        for changes in ({"mesh_size": 0}, {"mesh_size": .001}, {"pressure": math.nan},
                        {"thickness": -1}, {"width": True}, {"plane": "ZX"},
                        {"unit_system": "invalid"}, {"load_factor": math.inf},
                        {"edges": {}}, {"load_case": ""}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(PlateDefinition(), **changes).validate()
        for changes in ({"version": 7}, {"version": True}, {"nodes": {}}, {"units": "m-N"}):
            with self.assertRaises(ValueError):
                PlateDefinition.from_dict({**PlateDefinition().to_dict(), **changes})
        # Control lines that subdivide a high-aspect rectangle into bounded cells are valid.
        controlled = PlateDefinition(width=100., height=4., mesh_size=100., x_control=[20., 40., 60., 80.])
        controlled.validate()
        with self.assertRaisesRegex(ValueError, "aspect ratio"):
            PlateDefinition(width=100., height=4., mesh_size=100.).validate()

    def test_unstable_supports_rejected(self):
        for edges in (dict.fromkeys(PlateDefinition().edges, "Free"),
                      {**dict.fromkeys(PlateDefinition().edges, "Free"), "Left": "Simply supported"}):
            with self.assertRaisesRegex(ValueError, "Unstable"):
                analyze_plate(PlateDefinition(edges=edges, mesh_size=30))

    def test_navier_square_plate_convergence_and_equilibrium(self):
        definition = PlateDefinition(mesh_size=30)
        coarse = analyze_plate(definition)
        fine = analyze_plate(replace(definition, mesh_size=15))
        # Navier sine-series solution for a uniformly loaded simply supported
        # square: w_center = 16*q*a^4/(pi^6*D) * alternating odd-term sum.
        series = sum(math.sin(m*math.pi/2)*math.sin(n*math.pi/2) /
                     (m*n*(m*m+n*n)**2) for m in range(1, 80, 2) for n in range(1, 80, 2))
        rigidity = definition.material.E*definition.thickness**3/(12*(1-definition.material.nu**2))
        expected = 16*definition.pressure*definition.width**4*series/(math.pi**6*rigidity)
        coarse_peak, fine_peak = min(coarse["displacement"]), min(fine["displacement"])
        self.assertLess(abs(fine_peak-expected), abs(coarse_peak-expected))
        self.assertAlmostEqual(fine_peak/expected, 1, delta=.025)
        self.assertAlmostEqual(fine["reactions"].sum(), -fine["applied"], places=7)
        self.assertTrue(np.isfinite(fine["moments"]).all())

    def test_plane_invariance_pressure_sign_and_load_factor(self):
        baseline = analyze_plate(PlateDefinition(mesh_size=30))
        for plane in PLANES:
            result = analyze_plate(PlateDefinition(mesh_size=30, plane=plane, load_factor=-2))
            np.testing.assert_allclose(result["displacement"], -2*baseline["displacement"], atol=1e-9)
            np.testing.assert_allclose(result["reactions"], -2*baseline["reactions"], atol=1e-9)

    def test_clamped_edge_stable_and_stiffer(self):
        simple = analyze_plate(PlateDefinition(mesh_size=30))
        clamped = analyze_plate(PlateDefinition(mesh_size=30, edges=dict.fromkeys(PlateDefinition().edges, "Clamped")))
        self.assertLess(max(abs(clamped["displacement"])), max(abs(simple["displacement"])))
        cantilever = analyze_plate(PlateDefinition(mesh_size=30,
            edges={**dict.fromkeys(PlateDefinition().edges, "Free"), "Left": "Clamped"}))
        self.assertAlmostEqual(cantilever["reactions"].sum(), -cantilever["applied"], places=6)

    def test_cantilever_strip_closed_form(self):
        definition = PlateDefinition(width=120, height=60, mesh_size=15,
            material=Material("Benchmark", E=3600, nu=0, rho=0),
            edges={"Left": "Clamped", "Right": "Free", "Bottom": "Free", "Top": "Free"})
        result = analyze_plate(definition)
        rigidity = definition.material.E*definition.thickness**3/12
        expected_tip = definition.pressure*definition.width**4/(8*rigidity)
        self.assertAlmostEqual(min(result["displacement"])/expected_tip, 1, delta=.01)
        centres = result["points"][result["cells"]].mean(axis=1)
        expected_moment = -definition.pressure*(definition.width-centres[:, 0])**2/2
        np.testing.assert_allclose(result["moments"][:, 0], expected_moment, rtol=.01, atol=.0003)
        np.testing.assert_allclose(result["moments"][:, 1:], 0, atol=1e-10)

    def test_winkler_subgrade_uniform_settlement_uplift_and_point_load_equilibrium(self):
        from pynitegui.qt.plate_model import select_plate_combination
        # A free-edged mat on Winkler subgrade ks under uniform downward pressure q
        # has exact tributary-weighted mean settlement w_mean = q / ks and mean bearing
        # pressure p_mean = q, with pointwise deviations from consistent boundary FER
        # moments within 3% and decreasing under mesh refinement.
        ks = .05
        q_down = .001
        expected_w = q_down / ks
        for family in ("Quad", "Rect"):
            for mode in ("compression_only", "bilateral"):
                definition = PlateDefinition(
                    width=120., height=80., thickness=6., mesh_size=20., plane="XZ",
                    element_type=family, pressure=q_down,
                    edges=dict.fromkeys(("Left", "Right", "Bottom", "Top"), "Free"),
                    subgrade_modulus=ks, subgrade_mode=mode,
                    openings=[dict(name="Hole", x_left=40., y_bott=20., width=20., height=20.)])
                result = analyze_plate(definition)
                fine = analyze_plate(replace(definition, mesh_size=10.))
                area = 120.*80. - 20.*20.
                self.assertAlmostEqual(float(result["tributary_areas"].sum()), area, places=8)
                self.assertAlmostEqual(float(result["tributary_areas"] @ result["displacement"]) / area, expected_w, places=11)
                self.assertAlmostEqual(float(result["tributary_areas"] @ result["nodal_bearing_pressure"]) / area, q_down, places=11)
                if family == "Quad":
                    np.testing.assert_allclose(result["displacement"], expected_w, rtol=1e-9, atol=1e-12)
                    np.testing.assert_allclose(result["nodal_bearing_pressure"], q_down, rtol=1e-9, atol=1e-12)
                    np.testing.assert_allclose(result["moments"], 0., atol=1e-9)
                else:
                    np.testing.assert_allclose(result["displacement"], expected_w, rtol=.03)
                    np.testing.assert_allclose(result["nodal_bearing_pressure"], q_down, rtol=.03)
                    self.assertLess(np.max(np.abs(fine["displacement"] - expected_w)),
                                    np.max(np.abs(result["displacement"] - expected_w)))
                self.assertEqual(result["active_soil_springs"], result["total_soil_springs"])
                self.assertEqual(result["uplift_nodes"], [])
        # Eccentric concentrated point force + moment triggers corner uplift under compression_only
        # while bilateral keeps all springs active.
        eccentric = PlateDefinition(
            width=120., height=120., thickness=6., mesh_size=30., plane="XZ",
            pressure=0., load_case="D",
            edges=dict.fromkeys(("Left", "Right", "Bottom", "Top"), "Free"),
            subgrade_modulus=.02, subgrade_mode="compression_only",
            point_loads=[
                dict(case="D", x=30., y=30., direction="FY", magnitude=-12.),
                dict(case="D", x=30., y=30., direction="MZ", magnitude=240.),
            ],
            combinations={"Zero": {"D": 0.}})
        comp = analyze_plate(eccentric)
        bilat = analyze_plate(replace(eccentric, subgrade_mode="bilateral"))
        self.assertLess(comp["active_soil_springs"], comp["total_soil_springs"])
        self.assertGreater(len(comp["uplift_nodes"]), 0)
        self.assertEqual(bilat["active_soil_springs"], bilat["total_soil_springs"])
        self.assertGreater(comp["nodal_bearing_pressure"].max(), bilat["nodal_bearing_pressure"].max())
        self.assertTrue((comp["nodal_bearing_pressure"] >= -1e-12).all())
        self.assertLess(bilat["nodal_bearing_pressure"].min(), 0.)
        zero = select_plate_combination(comp, "Zero")
        np.testing.assert_allclose(zero["displacement"], 0., atol=1e-12)
        np.testing.assert_allclose(zero["nodal_bearing_pressure"], 0., atol=1e-12)
        # Net upward load on a free-edged compression-only mat lifts off completely and fails closed.
        uplift = replace(eccentric, point_loads=[dict(case="D", x=60., y=60., direction="FY", magnitude=10.)])
        with self.assertRaisesRegex(ValueError, "Unstable plate/subgrade supports"):
            analyze_plate(uplift)

    def test_subgrade_and_point_loads_validation_and_v4_migration(self):
        base = PlateDefinition(
            plane="XZ", width=120., height=80., mesh_size=20.,
            openings=[dict(name="Hole", x_left=40., y_bott=20., width=20., height=20.)])
        for bad in (
            {"subgrade_modulus": -0.1},
            {"subgrade_modulus": True},
            {"subgrade_modulus": 1e7},
            {"subgrade_mode": "tension_only"},
            {"point_loads": "not_a_list"},
            {"point_loads": [dict(case="Missing", x=10., y=10., direction="FY", magnitude=-5.)]},
            {"point_loads": [dict(case="Case 1", x=10., y=10., direction="FZ", magnitude=-5.)]},
            {"point_loads": [dict(case="Case 1", x=10., y=10., direction="MY", magnitude=-5.)]},
            {"point_loads": [dict(case="Case 1", x=-1., y=10., direction="FY", magnitude=-5.)]},
            {"point_loads": [dict(case="Case 1", x=50., y=30., direction="FY", magnitude=-5.)]},
            {"point_loads": [dict(case="Case 1", x=10., y=10., direction="FY", magnitude=float("nan"))]},
            {"point_loads": [dict(case="Case 1", x=10., y=10., direction="FY")]},
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                replace(base, **bad).validate()
        # Version 4 files migrate cleanly to version 5 defaults.
        v4 = base.to_dict()
        v4["version"] = 4
        for key in ("subgrade_modulus", "subgrade_mode", "point_loads",
                    "analysis_mode", "wall_supports", "wall_stories", "wall_loads"):
            v4.pop(key)
        self.assertEqual(PlateDefinition.from_dict(v4), base)
        # Renaming a load case updates point_loads case references.
        loaded = replace(base, point_loads=[dict(case="Case 1", x=17., y=23., direction="FY", magnitude=-5.)])
        loaded.rename_case("Case 1", "Permanent")
        self.assertEqual(loaded.point_loads[0]["case"], "Permanent")
        loaded.validate()

    def test_shear_wall_validation_instability_and_pier_beam_equilibrium(self):
        from pynitegui.qt.plate_model import select_plate_combination
        from pynitegui.qt.plate_inspection import inspect_plate
        wall = PlateDefinition(
            width=120., height=90., thickness=8., mesh_size=15., plane="XY",
            pressure=0., load_case="E", additional_pressures={"D": 0.},
            edges=dict.fromkeys(("Left", "Right", "Bottom", "Top"), "Free"),
            openings=[dict(name="O1", x_left=30., y_bott=0., width=60., height=60.)],
            analysis_mode="shear_wall",
            wall_supports=[dict(elevation=0., x_start=0., x_end=120.)],
            wall_stories=[dict(name="Roof", elevation=90., x_start=0., x_end=120.)],
            wall_loads=[
                dict(story="Roof", case="E", kind="shear", magnitude=60.),
                dict(story="Roof", case="D", kind="axial", magnitude=40.),
            ],
            combinations={"Combo": {"D": 1.2, "E": 1.0}, "ReverseE": {"E": -2.0}, "Zero": {"E": 0.0}})
        wall.validate()
        for bad in (
            {"analysis_mode": "unknown"},
            {"element_type": "Rect"},
            {"subgrade_modulus": 0.1},
            {"self_weight_case": "D"},
            {"wall_supports": []},
            {"wall_supports": [dict(elevation=-1., x_start=0., x_end=120.)]},
            {"wall_supports": [dict(elevation=0., x_start=60., x_end=60.)]},
            {"wall_stories": [dict(name="", elevation=90., x_start=0., x_end=120.)]},
            {"wall_stories": [
                dict(name="Roof", elevation=90., x_start=0., x_end=60.),
                dict(name="Roof", elevation=90., x_start=60., x_end=120.),
            ]},
            {"wall_loads": [dict(story="Missing", case="E", kind="shear", magnitude=10.)]},
            {"wall_loads": [dict(story="Roof", case="Missing", kind="shear", magnitude=10.)]},
            {"wall_loads": [dict(story="Roof", case="E", kind="torsion", magnitude=10.)]},
            {"wall_loads": [dict(story="Roof", case="E", kind="shear", magnitude=float("nan"))]},
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                replace(wall, **bad).validate()
        with self.assertRaises(ValueError):
            replace(PlateDefinition(), wall_supports=wall.wall_supports).validate()
        # A support segment lying entirely inside the opening captures 0 nodes and fails closed.
        unstable = replace(wall, wall_supports=[dict(elevation=30., x_start=45., x_end=75.)])
        with self.assertRaisesRegex(ValueError, "Unstable shear wall supports"):
            analyze_plate(unstable)
        # Rename load case updates wall_loads references.
        renamed = PlateDefinition.from_dict(wall.to_dict())
        renamed.rename_case("E", "Seismic")
        self.assertEqual(renamed.wall_loads[0]["case"], "Seismic")
        renamed.validate()
        # Solve across planes and verify combination linearity, equilibrium, piers/beams, and probes.
        for plane in PLANES:
            solved = analyze_plate(replace(wall, plane=plane))
            e_only = select_plate_combination(solved, "Plate")
            rev_e = select_plate_combination(solved, "ReverseE")
            zero = select_plate_combination(solved, "Zero")
            combo = select_plate_combination(solved, "Combo")
            for key in ("displacement", "displacement_u", "displacement_v", "reactions",
                        "reactions_u", "reactions_v", "membrane_stresses"):
                np.testing.assert_allclose(rev_e[key], -2.0 * e_only[key], rtol=1e-9, atol=1e-12)
                np.testing.assert_allclose(zero[key], 0.0, atol=1e-12)
            self.assertAlmostEqual(e_only["applied"], 60.0, places=9)
            self.assertAlmostEqual(e_only["reactions_u"].sum(), -60.0, places=8)
            self.assertAlmostEqual(combo["reactions_v"].sum(), 48.0, places=8)
            self.assertGreater(e_only["story_stiffnesses"]["Roof"], 0.0)
            self.assertEqual([p["name"] for p in combo["piers"]], ["P1", "P2", "P3"])
            self.assertEqual([b["name"] for b in combo["coupling_beams"]], ["B1"])
            p1, p2, p3 = combo["piers"]
            self.assertAlmostEqual(p1["V"] + p3["V"], -60.0, places=6)
            self.assertAlmostEqual(p1["P"] + p3["P"], -48.0, places=6)
            self.assertAlmostEqual(p2["V"], -60.0, places=6)
            probe = inspect_plate(combo, combo["element_names"][0], 0.25, -0.5)
            self.assertTrue(all(math.isfinite(probe[k]) for k in ("Sx", "Sy", "Txy", "displacement_u", "displacement_v")))

    def test_v5_mat_foundation_migration_and_v6_schema(self):
        from pynitegui.qt.official_plate import example_definition
        mat = example_definition("official_mat_foundation")
        saved = mat.to_dict()
        self.assertEqual(saved["version"], 6)
        v5_master = {k: v for k, v in saved.items()
                     if k not in ("analysis_mode", "wall_supports", "wall_stories", "wall_loads")}
        v5_master["version"] = 5
        restored = PlateDefinition.from_dict(v5_master)
        self.assertEqual(restored, mat)
        self.assertEqual(restored.analysis_mode, "transverse")
        self.assertEqual(restored.wall_supports, [])
        # v5 must still reject v6-only fields and missing v5 fields.
        with self.assertRaises(ValueError):
            PlateDefinition.from_dict({**saved, "version": 5})
        bad_v5 = dict(v5_master)
        bad_v5.pop("point_loads")
        with self.assertRaises(ValueError):
            PlateDefinition.from_dict(bad_v5)

    def test_subgrade_sign_consistency_across_all_planes(self):
        ks, q = 0.1, 0.001
        for plane in PLANES:
            for mode in ("compression_only", "bilateral"):
                with self.subTest(plane=plane, mode=mode):
                    definition = PlateDefinition(
                        width=120., height=120., thickness=12., mesh_size=30., plane=plane,
                        pressure=q, edges=dict.fromkeys(("Left", "Right", "Bottom", "Top"), "Free"),
                        subgrade_modulus=ks, subgrade_mode=mode)
                    result = analyze_plate(definition)
                    np.testing.assert_allclose(result["displacement"], q / ks, rtol=1e-9, atol=1e-12)
                    np.testing.assert_allclose(result["nodal_bearing_pressure"], q, rtol=1e-9, atol=1e-12)
                    self.assertEqual(result["active_soil_springs"], result["total_soil_springs"])
            uplift = PlateDefinition(
                width=120., height=120., thickness=12., mesh_size=30., plane=plane,
                pressure=-q, edges=dict.fromkeys(("Left", "Right", "Bottom", "Top"), "Free"),
                subgrade_modulus=ks, subgrade_mode="compression_only")
            with self.assertRaisesRegex(ValueError, "Unstable plate/subgrade supports"):
                analyze_plate(uplift)

    def test_edge_and_corner_opening_point_loads_and_stories_inside_openings_rejected(self):
        from pynitegui.qt.official_plate import example_definition
        # Bottom edge-opening rim point load rejected in validate().
        wall = example_definition("official_shear_wall_basic")
        with self.assertRaisesRegex(ValueError, "opening"):
            replace(wall, point_loads=[dict(case="E", x=48., y=0., direction="FX", magnitude=10.)]).validate()
        # Corner-opening point load at (0, 0) rejected in validate().
        corner = PlateDefinition(
            width=120., height=120., mesh_size=20.,
            openings=[dict(name="Cut", x_left=0., y_bott=0., width=40., height=40.)],
            point_loads=[dict(case="Case 1", x=0., y=0., direction="FZ", magnitude=-5.)])
        with self.assertRaisesRegex(ValueError, "opening"):
            corner.validate()
        # Solid jamb corner (24, 0) next to Door 1 remains valid and builds cleanly.
        jamb = replace(wall, point_loads=[dict(case="E", x=24., y=0., direction="FX", magnitude=10.)])
        jamb.validate()
        build_plate(jamb)
        # Wall story completely inside an opening rejected in validate().
        bad_story = replace(wall, wall_stories=[*wall.wall_stories, dict(name="Bad", elevation=60., x_start=30., x_end=60.)])
        with self.assertRaisesRegex(ValueError, "opening"):
            bad_story.validate()

    def test_auto_merged_point_loads_and_stories_exceeding_32_controls(self):
        points = [dict(case="Case 1", x=2.0 * (i + 1), y=60., direction="FZ", magnitude=-1.) for i in range(40)]
        loaded = PlateDefinition(width=120., height=120., mesh_size=20., point_loads=points)
        loaded.validate()
        self.assertGreater(len(build_plate(loaded).quads), 0)
        stories = [dict(name=f"S{i + 1}", elevation=3.0 * (i + 1), x_start=0., x_end=120.) for i in range(32)]
        tall = PlateDefinition(
            width=120., height=120., mesh_size=20., plane="XY", pressure=0.,
            edges=dict.fromkeys(("Left", "Right", "Bottom", "Top"), "Free"),
            analysis_mode="shear_wall",
            wall_supports=[dict(elevation=0., x_start=0., x_end=120.), dict(elevation=1.5, x_start=0., x_end=120.)],
            wall_stories=stories,
            wall_loads=[dict(story="S32", case="Case 1", kind="shear", magnitude=10.)])
        tall.validate()
        self.assertGreater(len(build_plate(tall).quads), 0)
        # User-entered manual control lines stay capped at 32.
        with self.assertRaisesRegex(ValueError, "32"):
            PlateDefinition(width=120., height=120., mesh_size=20., x_control=[2.0 * (i + 1) for i in range(33)]).validate()

    def test_shear_wall_zero_shear_ratio_left_edge_cutout_and_unapplied_pressure(self):
        # Eccentric axial load (physically zero shear) must not blow up M_VL.
        axial_wall = PlateDefinition(
            width=120., height=120., thickness=12., mesh_size=20., plane="XY",
            pressure=-0.05, load_case="D", load_factor=1.,
            edges=dict.fromkeys(("Left", "Right", "Bottom", "Top"), "Simply supported"),
            analysis_mode="shear_wall",
            wall_supports=[dict(elevation=0., x_start=0., x_end=120.)],
            wall_stories=[dict(name="Top", elevation=120., x_start=0., x_end=60.)],
            wall_loads=[dict(story="Top", case="D", kind="axial", magnitude=100.)])
        res = analyze_plate(axial_wall)
        self.assertEqual(res["piers"][0]["M_VL"], 0.0)
        # Unapplied transverse pressure is zeroed in shear_wall snapshots.
        np.testing.assert_allclose(res["element_pressures"], 0.0, atol=1e-15)
        np.testing.assert_allclose(res["pressure_coefficients"], [0.0, 0.0, 0.0], atol=1e-15)
        # Mirror-image left-edge vs right-edge bottom cutouts recover matching cantilever moments.
        beams = {}
        for side, x_left in (("left", 0.), ("right", 80.)):
            d = PlateDefinition(
                width=120., height=120., thickness=12., mesh_size=20., plane="XY",
                pressure=0., load_case="D", load_factor=1.,
                edges=dict.fromkeys(("Left", "Right", "Bottom", "Top"), "Free"),
                openings=[dict(name="Cut", x_left=x_left, y_bott=0., width=40., height=60.)],
                analysis_mode="shear_wall",
                wall_supports=[dict(elevation=0., x_start=0., x_end=120.)],
                wall_stories=[dict(name="Top", elevation=120., x_start=0., x_end=120.)],
                wall_loads=[dict(story="Top", case="D", kind="axial", magnitude=70.)])
            beams[side] = analyze_plate(d)["coupling_beams"][0]
        self.assertAlmostEqual(beams["left"]["M"], 600.0, places=6)
        self.assertAlmostEqual(beams["right"]["M"], 600.0, places=6)
        self.assertAlmostEqual(beams["left"]["V"], -20.0, places=6)
        self.assertAlmostEqual(beams["right"]["V"], 20.0, places=6)
        self.assertAlmostEqual(abs(beams["left"]["M_VH"]), abs(beams["right"]["M_VH"]), places=6)


if __name__ == "__main__":
    unittest.main()
