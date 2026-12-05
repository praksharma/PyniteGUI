"""Curved shell solver mechanics, strict v1 schema, equilibrium, probes, and CSV tests."""
import ast
import copy
import csv
import json
import math
from multiprocessing import Pipe
from pathlib import Path
import tempfile
import unittest

import numpy as np

from pynitegui.qt.mesh_model import GENERATORS, MAX_MESH_ELEMENTS, MeshDefinition
from pynitegui.qt.model import Material
from pynitegui.qt.shell_inspection import (
    PROFILE_QUANTITIES,
    inspect_shell,
    meridional_profile,
    shell_probe_table,
    write_shell_nodes_csv,
    write_shell_probes_csv,
)
from pynitegui.qt.shell_model import (
    MAX_SHELL_ELEMENTS,
    RING_SUPPORT_TYPES,
    SHELL_PARAMETERS,
    SHELL_SHAPES,
    ShellDefinition,
    _quad_metrics,
    _solve_shell,
    analyze_shell,
    build_shell,
    default_supports,
    select_shell_combination,
    shell_analysis_child,
    shell_equilibrium,
    shell_signature,
    transfer_curved_mesh,
)
from pynitegui.qt.surface_results import QUAD_SHEAR_LIMITATION
from pynitegui.qt.units import UNIT_SYSTEMS


class ShellModelTests(unittest.TestCase):
    def test_zero_qt_or_matplotlib_imports_in_pure_shell_modules(self):
        root = Path(__file__).resolve().parents[1] / "src/pynitegui/qt"
        for filename in ("shell_model.py", "shell_inspection.py", "official_shell.py"):
            tree = ast.parse((root / filename).read_text(encoding="utf-8"))
            imported = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imported.update(alias.name.split(".")[0] for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imported.add(node.module.split(".")[0])
            self.assertFalse({"PySide6", "matplotlib"} & imported, f"Unexpected UI import in {filename}: {imported}")
        self.assertEqual(MAX_MESH_ELEMENTS, 1600)
        self.assertEqual(MAX_SHELL_ELEMENTS, 6000)

    def test_all_seven_shapes_all_axes_origins_and_modifiers(self):
        test_params = {
            "cylinder": {"radius": 40.0, "height": 60.0, "num_elements": 12},
            "cylinder_ring": {"radius": 40.0, "height": 20.0, "num_elements": 12},
            "frustum": {"large_radius": 50.0, "small_radius": 25.0, "height": 40.0},
            "annulus": {"outer_radius": 50.0, "inner_radius": 20.0},
            "annulus_ring": {"outer_radius": 50.0, "inner_radius": 25.0, "num_quads": 12},
            "annulus_transition": {"outer_radius": 50.0, "inner_radius": 25.0, "num_inner_quads": 6},
            "bin_hopper": {"radius": 48.0, "hopper_radius": 16.0, "shell_height": 64.0, "hopper_height": 40.0},
        }
        for shape in SHELL_SHAPES:
            peaks = []
            for axis in ("X", "Y", "Z"):
                with self.subTest(shape=shape, axis=axis):
                    origin = [17.0, -23.0, 41.0] if axis == "Z" else [0.0, 0.0, 0.0]
                    definition = ShellDefinition(
                        shape=shape,
                        parameters=dict(test_params[shape]),
                        mesh_size=16.0,
                        thickness=0.5,
                        kx_mod=0.35,
                        ky_mod=0.70,
                        origin=origin,
                        axis=axis,
                        supports=default_supports(shape),
                        load_case="P",
                        pressure_cases={"P": {"kind": "uniform", "pressure": 0.005}},
                    )
                    model = build_shell(definition)
                    for quad in model.quads.values():
                        self.assertEqual((quad.kx_mod, quad.ky_mod), (0.35, 0.70))
                    result = analyze_shell(definition)
                    self.assertIsNone(result["shears"])
                    self.assertEqual(result["shear_limitation"], QUAD_SHEAR_LIMITATION)
                    self.assertEqual(len(result["equilibrium"]), 6)
                    peaks.append(float(result["displacement_mag"].max()))
                    self.assertGreater(peaks[-1], 0.0)
            np.testing.assert_allclose(peaks, peaks[0], rtol=1e-9, atol=1e-12)

    def test_hydrostatic_clip_zero_linear_axial_self_weight_and_superposition(self):
        # 1. Partial-fill hydrostatic pressure with clip_zero=True vs clip_zero=False
        base = dict(
            shape="cylinder",
            parameters={"radius": 40.0, "height": 100.0, "num_elements": 16},
            mesh_size=25.0,
            thickness=0.5,
            supports={"Bottom": "Pinned", "Top": "Free"},
            load_case="H",
            combinations={"Neg": {"H": -1.5}, "Zero": {"H": 0.0}},
        )
        clipped = analyze_shell(
            ShellDefinition(**base, pressure_cases={"H": {"kind": "hydrostatic", "fluid_density": 1e-4, "fill_level": 50.0, "clip_zero": True}})
        )
        # Top half (Y > 50) must have strictly zero applied pressure when clipped.
        centres = clipped["element_centres"]
        self.assertTrue(np.all(clipped["element_pressures"][centres[:, 1] > 50.0] == 0.0))
        self.assertTrue(np.all(clipped["element_pressures"][centres[:, 1] < 50.0] > 0.0))
        neg = select_shell_combination(clipped, "Neg")
        np.testing.assert_allclose(neg["displacements"], -1.5 * clipped["displacements"], atol=1e-12)
        zero = select_shell_combination(clipped, "Zero")
        np.testing.assert_allclose(zero["displacements"], 0.0, atol=1e-14)

        unclipped = analyze_shell(
            ShellDefinition(**base, pressure_cases={"H": {"kind": "hydrostatic", "fluid_density": 1e-4, "fill_level": 50.0, "clip_zero": False}})
        )
        self.assertTrue(np.all(unclipped["element_pressures"][centres[:, 1] > 50.0] < 0.0))

        # 2. Linear axial pressure + vertical -Y self-weight on bin_hopper
        rho = 0.49 / 12**3
        t = 0.5
        bin_def = ShellDefinition(
            shape="bin_hopper",
            parameters={"radius": 48.0, "hopper_radius": 16.0, "shell_height": 64.0, "hopper_height": 40.0},
            mesh_size=16.0,
            thickness=t,
            material=Material("Steel", E=29000.0, nu=0.3, rho=rho),
            axis="Y",
            supports={"Springline": "Pinned", "Top rim": "Free", "Hopper outlet": "Free"},
            load_case="Lin",
            load_factor=1.0,
            pressure_cases={
                "Lin": {"kind": "linear_axial", "start_pressure": 0.004, "end_pressure": 0.001},
                "DL": {"kind": "uniform", "pressure": 0.0},
            },
            combinations={"DL_only": {"DL": 1.2}},
            self_weight_case="DL",
            self_weight_factor=1.0,
        )
        res = analyze_shell(bin_def)
        dl = select_shell_combination(res, "DL_only")
        model = build_shell(bin_def)
        total_area = sum(_quad_metrics(q)[0] for q in model.quads.values())
        expected_weight = 1.2 * rho * t * total_area
        self.assertAlmostEqual(dl["reaction_sum"][1], expected_weight, places=9)

        # 3. Case renaming updates load_case, pressure_cases, combinations, self_weight_case
        renamed = copy.deepcopy(bin_def)
        renamed.rename_case("DL", "Dead")
        self.assertEqual(renamed.self_weight_case, "Dead")
        self.assertIn("Dead", renamed.pressure_cases)
        self.assertEqual(renamed.combinations["DL_only"], {"Dead": 1.2})
        renamed.rename_case("Lin", "Linear")
        self.assertEqual(renamed.load_case, "Linear")
        self.assertNotEqual(shell_signature(bin_def), shell_signature(renamed))

    def test_strict_v1_schema_validation_and_rejections(self):
        definition = ShellDefinition()
        data = definition.to_dict()
        self.assertEqual(data["format"], "pynitegui-curved-shell")
        self.assertEqual(data["version"], 1)
        self.assertEqual(data["units"], "in-kip")
        self.assertEqual(ShellDefinition.from_dict(data).to_dict(), data)

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.pyniteshell"
            path.write_text(json.dumps(data), encoding="utf-8")
            self.assertEqual(ShellDefinition.open(path).to_dict(), data)
            bad_dup = '{"format": "pynitegui-curved-shell", "format": "pynitegui-curved-shell"}'
            path.write_text(bad_dup, encoding="utf-8")
            with self.assertRaises(ValueError):
                ShellDefinition.open(path)

        for override in (
            {"format": "pynitegui-rectangular-plate"},
            {"version": 2},
            {"version": True},
            {"units": "m-N"},
            {"extra": 1},
        ):
            with self.subTest(override=override), self.assertRaises(ValueError):
                ShellDefinition.from_dict({**data, **override})

        for bad_mat in (
            Material("S", E=29000.0, nu=0.3, shear_modulus=11200.0),
            Material("S", E=29000.0, nu=0.3, fy=50.0),
        ):
            with self.assertRaises(ValueError):
                ShellDefinition(material=bad_mat).validate()

        for bad_mat_dict in (
            {**data["material"], "fy": None},
            {**data["material"], "shear_modulus": None},
            {k: v for k, v in data["material"].items() if k != "preset"},
        ):
            with self.assertRaises(ValueError):
                ShellDefinition.from_dict({**data, "material": bad_mat_dict})

        # Non-vertical self-weight MUST be rejected
        for axis in ("X", "Z"):
            with self.assertRaisesRegex(ValueError, "axis 'Y'"):
                ShellDefinition(axis=axis, self_weight_case="Hydrostatic").validate()

        # Linear axial on flat annulus rejected
        with self.assertRaisesRegex(ValueError, "axial shell height"):
            ShellDefinition(
                shape="annulus",
                parameters=dict(SHELL_PARAMETERS["annulus"]),
                supports=default_supports("annulus"),
                pressure_cases={"Hydrostatic": {"kind": "linear_axial", "start_pressure": 0.0, "end_pressure": 0.01}},
            ).validate()

        # Invalid dimensions, oversized budget, and duplicate/Shell combinations
        with self.assertRaises(ValueError):
            ShellDefinition(shape="frustum", parameters={"large_radius": 20.0, "small_radius": 20.0, "height": 40.0}, supports=default_supports("frustum")).validate()
        with self.assertRaises(ValueError):
            ShellDefinition(shape="bin_hopper", parameters={"radius": 20.0, "hopper_radius": 25.0, "shell_height": 40.0, "hopper_height": 20.0}, supports=default_supports("bin_hopper")).validate()
        with self.assertRaisesRegex(ValueError, "6000"):
            ShellDefinition(shape="cylinder", parameters={"radius": 60.0, "height": 120.0, "num_elements": 6000}, mesh_size=10.0).validate()
        with self.assertRaises(ValueError):
            ShellDefinition(combinations={"Shell": {"Hydrostatic": 2.0}}).validate()

    def test_ring_supports_stability_and_weak_drilling_rejection(self):
        # All 5 RING_SUPPORT_TYPES work in valid combinations
        self.assertEqual(RING_SUPPORT_TYPES, ("Free", "Pinned", "Clamped", "Radial roller", "Axial roller"))
        for bot, top in (
            ("Pinned", "Free"),
            ("Clamped", "Free"),
            ("Radial roller", "Axial roller"),
            ("Pinned", "Axial roller"),
            ("Clamped", "Clamped"),
        ):
            d = ShellDefinition(
                shape="cylinder_ring",
                parameters={"radius": 40.0, "height": 20.0, "num_elements": 12},
                supports={"Bottom": bot, "Top": top},
                pressure_cases={"Hydrostatic": {"kind": "uniform", "pressure": 0.005}},
            )
            res = analyze_shell(d)
            self.assertEqual(len(res["equilibrium"]), 6)

        # Unstable combinations (including Axial roller without axial fixity) must fail rigid-body check
        for bot, top in (("Free", "Free"), ("Axial roller", "Free"), ("Axial roller", "Axial roller")):
            d = ShellDefinition(
                shape="cylinder_ring",
                parameters={"radius": 40.0, "height": 20.0, "num_elements": 12},
                supports={"Bottom": bot, "Top": top},
            )
            with self.assertRaisesRegex(ValueError, "Unstable shell supports"):
                analyze_shell(d)

        # Weak-drilling regression: asymmetric cos(theta) wind pressure MUST fail 6-component equilibrium
        d_wind = ShellDefinition(
            shape="cylinder",
            parameters={"radius": 60.0, "height": 120.0, "num_elements": 24},
            mesh_size=15.0,
            thickness=0.5,
            supports={"Bottom": "Pinned", "Top": "Free"},
            load_case="Wind",
            pressure_cases={"Wind": {"kind": "uniform", "pressure": 0.01}},
        )
        m_wind = build_shell(d_wind)
        wind_pressures = np.empty(len(m_wind.quads), dtype=float)
        for idx, quad in enumerate(m_wind.quads.values()):
            quad.pressures.clear()
            _, c, _, _ = _quad_metrics(quad)
            p_val = 0.01 * c[0] / math.hypot(c[0], c[2])
            wind_pressures[idx] = p_val
            m_wind.add_quad_surface_pressure(quad.name, p_val, "Wind")
        _solve_shell(m_wind, d_wind, lambda _: None)
        with self.assertRaisesRegex(ValueError, r"equilibrium failed for Shell: MZ residual"):
            shell_equilibrium(m_wind, d_wind, "Shell", element_pressures=wind_pressures)

        # Tampered reaction fail-closed check
        d_ok = ShellDefinition(
            shape="cylinder_ring",
            parameters={"radius": 40.0, "height": 20.0, "num_elements": 12},
            supports={"Bottom": "Pinned", "Top": "Free"},
        )
        m_ok = build_shell(d_ok)
        _solve_shell(m_ok, d_ok, lambda _: None)
        shell_equilibrium(m_ok, d_ok, "Shell")
        first_node = next(iter(m_ok.nodes.values()))
        first_node.RxnFY["Shell"] += 1e-4
        with self.assertRaisesRegex(ValueError, r"equilibrium failed for Shell: FY residual"):
            shell_equilibrium(m_ok, d_ok, "Shell")

    def test_probes_profiles_csv_formula_escaping_transfer_and_child_process(self):
        d = ShellDefinition(
            shape="bin_hopper",
            parameters={"radius": 48.0, "hopper_radius": 16.0, "shell_height": 64.0, "hopper_height": 40.0},
            mesh_size=16.0,
            thickness=0.5,
            supports=default_supports("bin_hopper"),
            load_case="=SUM(1,2)",
            pressure_cases={"=SUM(1,2)": {"kind": "hydrostatic", "fluid_density": 4e-5, "fill_level": 64.0, "clip_zero": False}},
            combinations={"+COMBO": {"=SUM(1,2)": 2.0}},
        )
        res = select_shell_combination(analyze_shell(d), "+COMBO")
        probe = inspect_shell(res, res["element_names"][0], xi=0.3, eta=-0.4)
        self.assertIn(QUAD_SHEAR_LIMITATION[:30], probe["shear_note"])
        self.assertAlmostEqual(probe["xi"], 0.3)
        self.assertAlmostEqual(probe["eta"], -0.4)
        for bad_xi, bad_eta in ((1.1, 0.0), (0.0, -1.1), (True, 0.0), (math.nan, 0.0)):
            with self.assertRaises(ValueError):
                inspect_shell(res, res["element_names"][0], xi=bad_xi, eta=bad_eta)
        with self.assertRaises(ValueError):
            inspect_shell(res, "NONEXISTENT")

        for qty in PROFILE_QUANTITIES:
            s_vals, vals, parts = meridional_profile(res, qty)
            self.assertEqual(len(s_vals), len(vals))
            self.assertEqual(len(vals), len(parts))
            self.assertTrue(np.isfinite(vals).all())
        with self.assertRaises(ValueError):
            meridional_profile(res, "Qx")

        si = UNIT_SYSTEMS["si"]
        headers, rows = shell_probe_table(res, si)
        self.assertEqual(len(rows), len(res["element_names"]))
        self.assertIn("kN-m/m", headers[9])
        with tempfile.TemporaryDirectory() as tmp:
            p_csv = Path(tmp) / "probes.csv"
            n_csv = Path(tmp) / "nodes.csv"
            write_shell_probes_csv(p_csv, res, si, probes=[probe])
            write_shell_nodes_csv(n_csv, res, si)
            with p_csv.open(encoding="utf-8") as stream:
                p_rows = list(csv.DictReader(stream))
            with n_csv.open(encoding="utf-8") as stream:
                n_rows = list(csv.DictReader(stream))
            self.assertEqual(len(p_rows), 1)
            self.assertEqual(len(n_rows), len(res["node_names"]))
            self.assertEqual(p_rows[0]["Combination"], "'+COMBO")
            self.assertTrue(p_rows[0]["Case factors"].startswith("'"))

        # transfer_curved_mesh from all non-rectangular MeshDefinitions
        for gen_key, (_, params) in GENERATORS.items():
            if gen_key == "rectangle":
                with self.assertRaises(ValueError):
                    transfer_curved_mesh(MeshDefinition(generator="rectangle", parameters=dict(params)))
            else:
                mesh_def = MeshDefinition(generator=gen_key, parameters=dict(params), kx_mod=0.5, ky_mod=0.8, axis="Z")
                transferred = transfer_curved_mesh(mesh_def)
                self.assertEqual(transferred.shape, gen_key)
                self.assertEqual(transferred.axis, "Z")
                self.assertEqual((transferred.kx_mod, transferred.ky_mod), (0.5, 0.8))
        with self.assertRaises(ValueError):
            transfer_curved_mesh(MeshDefinition(generator="cylinder", parameters=dict(GENERATORS["cylinder"][1]), element_type="Rect"))

        # Failed transfer_curved_mesh must not mutate an existing ShellDefinition
        existing = ShellDefinition(axis="Y", self_weight_case="Hydrostatic")
        before_existing = existing.to_dict()
        bad_mesh = MeshDefinition(generator="cylinder", parameters=dict(GENERATORS["cylinder"][1]), axis="X")
        with self.assertRaisesRegex(ValueError, "axis 'Y'"):
            transfer_curved_mesh(bad_mesh, existing)
        self.assertEqual(existing.to_dict(), before_existing)

        # Self-weight target_pressure includes normal gravity component matching applied_pressure
        sw_ann = analyze_shell(
            ShellDefinition(
                shape="annulus",
                parameters={"outer_radius": 60.0, "inner_radius": 20.0},
                mesh_size=15.0,
                thickness=1.0,
                material=Material("Concrete", E=3600.0, nu=0.2, rho=150.0 / 1000.0 / 12.0**3),
                axis="Y",
                supports={"Outer rim": "Clamped", "Inner rim": "Free"},
                load_case="DL",
                pressure_cases={"DL": {"kind": "uniform", "pressure": 0.0}},
                self_weight_case="DL",
            )
        )
        sw_probe = inspect_shell(sw_ann, sw_ann["element_names"][0], xi=0.0, eta=0.0)
        self.assertGreater(sw_probe["applied_pressure"], 0.0)
        self.assertAlmostEqual(sw_probe["target_pressure"], sw_probe["applied_pressure"], places=12)

        # Worker child pipe protocol
        rx, tx = Pipe(duplex=False)
        shell_analysis_child(tx, ShellDefinition(shape="cylinder_ring", parameters={"radius": 30.0, "height": 20.0, "num_elements": 12}))
        msgs = []
        while rx.poll(0.1):
            try:
                msgs.append(rx.recv())
            except EOFError:
                break
        rx.close()
        self.assertEqual(msgs[-1][0], "finished")
        self.assertEqual(msgs[-1][2], "")
        self.assertIsNotNone(msgs[-1][1])


if __name__ == "__main__":
    unittest.main()
