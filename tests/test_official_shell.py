"""Official Circular Bin with Conical Hopper and analytical curved shell benchmarks."""
import contextlib
import io
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from Pynite import FEModel3D

from pynitegui.qt.model import Material
from pynitegui.qt.official_shell import (
    SHELL_CATEGORY,
    SHELL_EXAMPLES,
    SHELL_NOTES,
    shell_example_definition,
    shell_loading_summary,
    shell_preview_project,
)
from pynitegui.qt.shell_inspection import inspect_shell
from pynitegui.qt.shell_model import (
    ShellDefinition,
    analyze_shell,
    select_shell_combination,
)
from pynitegui.qt.units import UNIT_SYSTEMS


class OfficialShellTests(unittest.TestCase):
    def test_circular_bin_upstream_parity_and_hydrostatic_equilibrium(self):
        definition = shell_example_definition("official_circular_bin")
        with contextlib.redirect_stdout(io.StringIO()):
            result = select_shell_combination(analyze_shell(definition), "1.4F")

            # Exact pinned upstream PyNite script in original ft/lb units
            # (using ke/Ke caching only for runtime; spike verified 8e-15 ft parity with stock).
            t = 0.25 / 12.0
            E = 29000.0 * 1000.0 * 12.0**2
            G = 11200.0 * 1000.0 * 12.0**2
            model = FEModel3D()
            model.add_material("Steel", E, G, 0.3, 490.0)
            model.add_frustrum_mesh("MSH1", 0.5, 7.5, 1.5, 10.0, t, "Steel", 1, 1, [0, 0, 0], "Y")
            model.meshes["MSH1"].generate()
            n_hopper = model.meshes["MSH1"].num_quads_outer
            model.add_cylinder_mesh("MSH2", 0.5, 7.5, 20.0, t, "Steel", 1, 1, [0, 0, 0], "Y", num_elements=n_hopper, element_type="Quad")
            model.merge_duplicate_nodes()
            for element in model.quads.values():
                y_avg = (element.i_node.Y + element.j_node.Y + element.m_node.Y + element.n_node.Y) / 4.0
                model.add_quad_surface_pressure(element.name, 62.4 * (20.0 - y_avg), case="Hydrostatic")
            for node in model.nodes.values():
                if round(node.Y, 10) == 0:
                    model.def_support(node.name, True, True, True, False, False, False)
            model.add_load_combo("1.4F", {"Hydrostatic": 1.4})
            for q in model.quads.values():
                kl = q.ke()
                q.ke = lambda kl=kl: kl
                kg = q.Ke()
                q.Ke = lambda kg=kg: kg
            model.analyze_linear(log=False, check_statics=False)

        self.assertEqual(len(result["cells"]), 2610)
        self.assertEqual(len(result["node_names"]), 2646)
        self.assertEqual(result["element_parts"].count("Frustum"), 450)
        self.assertEqual(result["element_parts"].count("Cylinder"), 2160)
        self.assertEqual(sum(1 for r in result["reactions"] if np.any(r != 0.0)), 54)

        up_nodes = list(model.nodes.values())
        np.testing.assert_allclose(result["points"], [(n.X * 12.0, n.Y * 12.0, n.Z * 12.0) for n in up_nodes], atol=1e-9)
        up_disp = np.array([(n.DX["1.4F"] * 12.0, n.DY["1.4F"] * 12.0, n.DZ["1.4F"] * 12.0) for n in up_nodes])
        np.testing.assert_allclose(result["displacements"], up_disp, rtol=1e-8, atol=1e-11)
        up_rxn = np.array([(n.RxnFX["1.4F"] / 1000.0, n.RxnFY["1.4F"] / 1000.0, n.RxnFZ["1.4F"] / 1000.0) for n in up_nodes])
        np.testing.assert_allclose(result["reactions"][:, :3], up_rxn, rtol=1e-8, atol=1e-9)

        self.assertAlmostEqual(float(result["displacement_mag"].max()), 1.60381763e-02, places=8)
        self.assertAlmostEqual(float(result["radial_displacement"].max()), 1.37116961e-02, places=8)
        self.assertGreaterEqual(float(result["radial_displacement"].min()), -1e-12)
        self.assertAlmostEqual(float(result["reaction_sum"][1]), 353.3976269, places=5)
        self.assertAlmostEqual(result["radial_reaction_sum"], 157.41354716, places=5)

        # Continuous analytical open-bottom hydrostatic fluid weight check
        R, r_h, H_c, H_h = 7.5, 1.5, 20.0, 10.0
        V_cyl_ann = math.pi * (R**2 - r_h**2) * H_c
        V_hop_ann = 2.0 * math.pi * H_h / (R - r_h) * (R * (R**2 - r_h**2) / 2.0 - (R**3 - r_h**3) / 3.0)
        W_14F_kip = 1.4 * 62.4 * (V_cyl_ann + V_hop_ann) / 1000.0
        self.assertAlmostEqual(W_14F_kip, 354.039899, places=5)
        self.assertAlmostEqual(result["reaction_sum"][1] / W_14F_kip, 0.99818588, places=6)

        # Centre and off-centre moment/membrane parity against upstream Quad3D
        up_quads = list(model.quads.values())
        for idx in (0, 220, 449, 450, 1200, 2609):
            ename = result["element_names"][idx]
            for xi, eta in ((0.0, 0.0), (0.35, -0.45)):
                probe = inspect_shell(result, ename, xi, eta)
                up_mom = up_quads[idx].moment(xi, eta, combo_name="1.4F").ravel() / 1000.0  # lb-ft/ft -> kip-in/in
                up_mem = up_quads[idx].membrane(xi, eta, combo_name="1.4F").ravel() / 1000.0 / 144.0  # psf -> ksi
                np.testing.assert_allclose([probe["Mx"], probe["My"], probe["Mxy"]], up_mom, rtol=1e-7, atol=1e-10)
                np.testing.assert_allclose([probe["Sx"], probe["Sy"], probe["Txy"]], up_mem, rtol=1e-7, atol=1e-9)

        self.assertIsNone(result["shears"])

    def test_barlow_pressurized_cylinder_closed_form_and_refinement(self):
        # Test official Barlow example + refinement sequence (including odd count 27)
        R, H, t, E, nu, p = 60.0, 120.0, 0.5, 29000.0, 0.3, 0.01
        w_exact = p * R**2 / (E * t)
        sig_theta_exact = p * R / t
        u_axial_exact = -nu * p * R * H / (E * t)

        ex_res = analyze_shell(shell_example_definition("shell_barlow_cylinder"))
        self.assertAlmostEqual(float(ex_res["radial_displacement"].mean()), 2.47080346e-03, places=9)
        self.assertAlmostEqual(float(ex_res["membrane"][:, 0].mean()), 1.194222, places=5)

        prev_err = 1.0
        for n_circ in (16, 32, 64):
            d = ShellDefinition(
                shape="cylinder",
                parameters={"radius": R, "height": H, "num_elements": n_circ},
                mesh_size=30.0,
                thickness=t,
                material=Material("Steel", E=E, nu=nu, rho=0.0),
                supports={"Bottom": "Radial roller", "Top": "Free"},
                load_case="P",
                pressure_cases={"P": {"kind": "uniform", "pressure": p}},
            )
            res = analyze_shell(d)
            ur_mean = float(res["radial_displacement"].mean())
            sx_mean = float(res["membrane"][:, 0].mean())
            sy_mean = float(res["membrane"][:, 1].mean())
            err = abs(ur_mean - w_exact) / w_exact
            self.assertLess(err, prev_err)
            prev_err = err
            self.assertAlmostEqual(ur_mean, w_exact * (1.0 - err), delta=1e-7)
            self.assertAlmostEqual(sx_mean / sig_theta_exact, ur_mean / w_exact, places=8)
            self.assertAlmostEqual(sy_mean, 0.0, places=9)
            top_mask = np.isclose(res["points"][:, 1], H, atol=1e-6)
            u_ax = float(res["axial_displacement"][top_mask].mean())
            self.assertAlmostEqual(u_ax / u_axial_exact, ur_mean / w_exact, places=6)
        self.assertLess(prev_err, 0.002)

        # Odd circumferential division works cleanly with Radial roller (no axis-aligned nodes needed)
        odd_res = analyze_shell(
            ShellDefinition(
                shape="cylinder",
                parameters={"radius": R, "height": H, "num_elements": 27},
                mesh_size=30.0,
                thickness=t,
                material=Material("Steel", E=E, nu=nu, rho=0.0),
                supports={"Bottom": "Radial roller", "Top": "Free"},
                load_case="P",
                pressure_cases={"P": {"kind": "uniform", "pressure": p}},
            )
        )
        self.assertLess(abs(float(odd_res["radial_displacement"].mean()) - w_exact) / w_exact, 0.01)

    def test_roark_annular_plate_closed_form_and_refinement(self):
        a, b, t, E, nu, q = 60.0, 20.0, 1.0, 3600.0, 0.3, 0.001
        D = E * t**3 / (12.0 * (1.0 - nu**2))
        C1 = -q * b**2 / (8.0 * D)
        A_mat = np.array([[2.0 * (1.0 + nu), -(1.0 - nu) / b**2], [2.0 * a, 1.0 / a]])
        rhs = np.array([
            -(q * b**2 * (3.0 + nu) / (16.0 * D) + C1 * (2.0 * (1.0 + nu) * math.log(b) + 3.0 + nu)),
            -(q * a**3 / (16.0 * D) + C1 * (2.0 * a * math.log(a) + a)),
        ])
        C2, C3 = np.linalg.solve(A_mat, rhs)
        C4 = -(q * a**4 / (64.0 * D) + C1 * a**2 * math.log(a) + C2 * a**2 + C3 * math.log(a))
        w_b_exact = q * b**4 / (64.0 * D) + C1 * b**2 * math.log(b) + C2 * b**2 + C3 * math.log(b) + C4
        F_exact = q * math.pi * (a**2 - b**2)

        ex_res = analyze_shell(shell_example_definition("shell_annular_plate"))
        self.assertEqual(len(ex_res["cells"]), 200)
        radii_ex = np.hypot(ex_res["points"][:, 0], ex_res["points"][:, 2])
        w_inner_ex = float(ex_res["axial_displacement"][np.isclose(radii_ex, b, atol=1e-5)].mean())
        self.assertAlmostEqual(abs(w_inner_ex), w_b_exact * 1.006606, places=5)

        prev_err = 1.0
        for ms in (10.0, 5.0, 3.0):
            d = ShellDefinition(
                shape="annulus",
                parameters={"outer_radius": a, "inner_radius": b},
                mesh_size=ms,
                thickness=t,
                material=Material("Concrete", E=E, nu=nu, rho=0.0),
                supports={"Outer rim": "Clamped", "Inner rim": "Free"},
                load_case="P",
                pressure_cases={"P": {"kind": "uniform", "pressure": q}},
            )
            res = analyze_shell(d)
            radii = np.hypot(res["points"][:, 0], res["points"][:, 2])
            w_inner = abs(float(res["axial_displacement"][np.isclose(radii, b, atol=1e-5)].mean()))
            err = abs(w_inner - w_b_exact) / w_b_exact
            self.assertLess(err, prev_err)
            prev_err = err
            self.assertLess(abs(abs(float(res["reaction_sum"][1])) - F_exact) / F_exact, 0.05)
        self.assertLess(prev_err, 0.005)

    def test_conical_frustum_vertical_resultant_and_membrane_convergence(self):
        R2, R1, H, t, E, nu, p = 60.0, 20.0, 60.0, 0.25, 29000.0, 0.3, 0.01
        hypot_len = math.hypot(R2 - R1, H)
        cos_a, sin_a = H / hypot_len, (R2 - R1) / hypot_len
        F_exact = p * math.pi * (R2**2 - R1**2)

        prev_f_err = 1.0
        for ms in (12.0, 6.0, 4.0):
            d = ShellDefinition(
                shape="frustum",
                parameters={"large_radius": R2, "small_radius": R1, "height": H},
                mesh_size=ms,
                thickness=t,
                material=Material("Steel", E=E, nu=nu, rho=0.0),
                supports={"Top rim": "Pinned", "Bottom rim": "Free"},
                load_case="P",
                pressure_cases={"P": {"kind": "uniform", "pressure": p}},
            )
            res = analyze_shell(d)
            f_err = abs(float(res["reaction_sum"][1]) - F_exact) / F_exact
            self.assertLess(f_err, prev_f_err)
            prev_f_err = f_err

            sig_s_errs, sig_t_errs = [], []
            for idx, centre in enumerate(res["element_centres"]):
                r_c = math.hypot(centre[0], centre[2])
                if 35.0 <= r_c <= 45.0:
                    r_u = np.array([centre[0], 0.0, centre[2]]) / r_c
                    e_s = np.array([sin_a * r_u[0], cos_a, sin_a * r_u[2]])
                    e_t = np.cross(np.array([0.0, 1.0, 0.0]), r_u)
                    mem = res["membrane"][idx]
                    T = res["element_axes"][idx]
                    S_loc = np.array([[mem[0], mem[2], 0.0], [mem[2], mem[1], 0.0], [0.0, 0.0, 0.0]])
                    S_glob = T.T @ S_loc @ T
                    sig_s_fe = float(e_s @ S_glob @ e_s)
                    sig_t_fe = float(e_t @ S_glob @ e_t)
                    sig_s_ex = p * (r_c**2 - R1**2) / (2.0 * r_c * cos_a * t)
                    sig_t_ex = p * r_c / (cos_a * t)
                    sig_s_errs.append(abs(sig_s_fe - sig_s_ex) / sig_s_ex)
                    sig_t_errs.append(abs(sig_t_fe - sig_t_ex) / sig_t_ex)
            self.assertLess(np.mean(sig_s_errs), 0.01)
            self.assertLess(np.mean(sig_t_errs), 0.08 if ms == 12.0 else 0.015)
        self.assertLess(prev_f_err, 0.01)

    def test_official_examples_all_units_preview_and_summaries(self):
        self.assertEqual(SHELL_CATEGORY, "Curved Shells (Experimental)")
        self.assertEqual(set(SHELL_NOTES), set(SHELL_EXAMPLES))
        for key in SHELL_EXAMPLES:
            for unit_key, unit_obj in UNIT_SYSTEMS.items():
                d = shell_example_definition(key, unit_system=unit_key)
                with tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / f"{key}.pyniteshell"
                    path.write_text(json.dumps(d.to_dict()), encoding="utf-8")
                    self.assertEqual(ShellDefinition.open(path).to_dict(), d.to_dict())
                with patch("pynitegui.qt.shell_model.analyze_shell", side_effect=AssertionError("Preview must not solve")):
                    preview = shell_preview_project(d)
                self.assertGreater(len(preview.surfaces), 0)
                for surf in preview.surfaces.values():
                    self.assertLessEqual(surf.validate(), 1600)
                summary = shell_loading_summary(d)
                self.assertIn(unit_obj.summary, summary)
                self.assertIn("Combinations", summary)
            d_mut = shell_example_definition(key)
            first_ring = d_mut.ring_names[0]
            d_mut.supports[first_ring] = "Clamped" if d_mut.supports[first_ring] != "Clamped" else "Pinned"
            self.assertNotEqual(d_mut.supports[first_ring], shell_example_definition(key).supports[first_ring])
        with self.assertRaises(ValueError):
            shell_example_definition("unknown_shell")


if __name__ == "__main__":
    unittest.main()
