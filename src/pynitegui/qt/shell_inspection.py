"""Snapshot-only curved shell inspection, meridional profiles, and CSV exports."""
import csv
import math
from numbers import Real

import numpy as np

from .shell_model import shell_target_pressure
from .surface_results import QUAD_SHEAR_LIMITATION


PROFILE_QUANTITIES = {
    "u_r": ("Radial displacement u_r", "length", "node"),
    "u_s": ("Axial displacement u_s", "length", "node"),
    "u_mag": ("Displacement magnitude |u|", "length", "node"),
    "Mx": ("Local bending Mx", "surface_moment", "element"),
    "My": ("Local bending My", "surface_moment", "element"),
    "Mxy": ("Local twisting Mxy", "surface_moment", "element"),
    "Sx": ("Membrane stress Sx", "stress", "element"),
    "Sy": ("Membrane stress Sy", "stress", "element"),
    "Txy": ("Membrane shear Txy", "stress", "element"),
    "pressure": ("Applied normal pressure", "pressure", "element"),
}


def _csv_text(value):
    """Neutralize spreadsheet formula prefixes on text; numbers stay numeric."""
    if isinstance(value, str) and (value.startswith(("\t", "\r")) or value.lstrip().startswith(("=", "+", "-", "@"))):
        return "'" + value
    return value


def inspect_shell(result, element, xi=0.0, eta=0.0):
    """Evaluate bilinear natural-coordinate probe on one solved shell element snapshot."""
    for value in (xi, eta):
        if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value) or not -1.0 <= value <= 1.0:
            raise ValueError("Shell probe xi and eta must be finite numbers between -1 and 1.")
    if element not in result["element_names"]:
        raise ValueError("Choose an element belonging to the solved shell snapshot.")
    index = result["element_names"].index(element)
    cell = result["cells"][index]
    polygon = result["points"][cell]
    weights = np.array(
        ((1.0 - xi) * (1.0 - eta), (1.0 + xi) * (1.0 - eta), (1.0 + xi) * (1.0 + eta), (1.0 - xi) * (1.0 + eta)),
        dtype=float,
    ) / 4.0
    global_position = weights @ polygon
    definition = result["definition"]
    origin = np.asarray(definition["origin"], dtype=float)
    axis_idx = "XYZ".index(definition["axis"])
    rel = global_position - origin
    axial = float(rel[axis_idx])
    perp = [float(rel[i]) for i in range(3) if i != axis_idx]
    radius = float(math.hypot(*perp))
    axes = np.asarray(result["element_axes"][index], dtype=float)
    moments = weights @ np.asarray(result["moment_inspection"][index], dtype=float)
    membrane = weights @ np.asarray(result["membrane_inspection"][index], dtype=float)
    displacement = weights @ np.asarray(result["displacements"][cell], dtype=float)
    radial_displacement = float(weights @ np.asarray(result["radial_displacement"][cell], dtype=float))
    applied_pressure = float(result["element_pressures"][index])
    target_pressure = float(
        shell_target_pressure(definition, result["factors"], global_position, result["axial_bounds"], normal=axes[2])
    )
    if (moments.shape != (3,) or membrane.shape != (3,) or axes.shape != (3, 3)
            or not np.isfinite(moments).all() or not np.isfinite(membrane).all()
            or not np.isfinite(global_position).all()
            or not all(math.isfinite(v) for v in (applied_pressure, target_pressure, radial_displacement))):
        raise ValueError("Shell probe recovery returned nonfinite or incompatible local values.")
    return {
        "element": element,
        "part": result["element_parts"][index],
        "xi": float(xi),
        "eta": float(eta),
        "global_position": global_position.tolist(),
        "radius": radius,
        "axial": axial,
        "axes": axes.tolist(),
        "Mx": float(moments[0]),
        "My": float(moments[1]),
        "Mxy": float(moments[2]),
        "Sx": float(membrane[0]),
        "Sy": float(membrane[1]),
        "Txy": float(membrane[2]),
        "applied_pressure": applied_pressure,
        "target_pressure": target_pressure,
        "displacement": displacement.tolist(),
        "radial_displacement": radial_displacement,
        "shear_note": result.get("shear_limitation", QUAD_SHEAR_LIMITATION),
    }


def shell_probe_table(result, units, probes=None):
    """Return unit-converted element centre rows by default, or explicit probe rows."""
    probes = probes if probes is not None else [inspect_shell(result, name) for name in result["element_names"]]
    moment_factor = units.force_factor
    stress_factor = units.factor("stress")
    pressure_factor = units.factor("pressure")
    length_factor = units.length_factor
    headers = [
        "Element",
        "Part",
        "xi",
        "eta",
        *(f"Global {axis} ({units.length})" for axis in "XYZ"),
        f"Radius r ({units.length})",
        f"Axial s ({units.length})",
        *(f"{key} ({units.moment}/{units.length})" for key in ("Mx", "My", "Mxy")),
        *(f"{key} ({units.stress})" for key in ("Sx", "Sy", "Txy")),
        f"Applied pressure ({units.pressure})",
        f"Target pressure ({units.pressure})",
    ]
    rows = [
        [
            row["element"],
            row["part"],
            row["xi"],
            row["eta"],
            *(value * length_factor for value in row["global_position"]),
            row["radius"] * length_factor,
            row["axial"] * length_factor,
            *(row[key] * moment_factor for key in ("Mx", "My", "Mxy")),
            *(row[key] * stress_factor for key in ("Sx", "Sy", "Txy")),
            row["applied_pressure"] * pressure_factor,
            row["target_pressure"] * pressure_factor,
        ]
        for row in probes
    ]
    return headers, rows


def write_shell_probes_csv(path, result, units, probes=None):
    """Export element-centre or single-probe shell resultants with snapshot provenance."""
    probes = probes if probes is not None else [inspect_shell(result, name) for name in result["element_names"]]
    headers, rows = shell_probe_table(result, units, probes)
    factors_str = "; ".join(f"{case}: {factor:g}" for case, factor in result["factors"].items())
    extra_headers = [
        "Combination",
        "Case factors",
        "Snapshot",
        "Analyzed UTC",
        "Model signature",
        "Local x global vector",
        "Local y global vector",
        "Local z global vector",
        "Shear note",
    ]
    with open(path, "w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow([_csv_text(col) for col in (*headers, *extra_headers)])
        for probe_row, table_row in zip(probes, rows):
            axes = probe_row["axes"]
            context = [
                result["combination"],
                factors_str,
                result["snapshot_id"],
                result["analyzed_at"],
                result["model_signature"],
                *(str(axis) for axis in axes),
                probe_row["shear_note"],
            ]
            writer.writerow([_csv_text(cell) for cell in (*table_row, *context)])


def write_shell_nodes_csv(path, result, units):
    """Export nodal 3D displacements, radial/axial components, and 6-DOF reactions."""
    definition = result["definition"]
    origin = np.asarray(definition["origin"], dtype=float)
    axis_idx = "XYZ".index(definition["axis"])
    points = np.asarray(result["points"], dtype=float)
    rel = points - origin
    perp = rel.copy()
    perp[:, axis_idx] = 0.0
    radii = np.linalg.norm(perp, axis=1)
    axials = rel[:, axis_idx]
    lf, ff, mf = units.length_factor, units.force_factor, units.factor("moment")
    factors_str = "; ".join(f"{case}: {factor:g}" for case, factor in result["factors"].items())
    headers = [
        "Node",
        *(f"Global {axis} ({units.length})" for axis in "XYZ"),
        f"Radius r ({units.length})",
        f"Axial s ({units.length})",
        *(f"D{axis} ({units.length})" for axis in "XYZ"),
        f"Radial u_r ({units.length})",
        f"Axial u_s ({units.length})",
        f"|u| ({units.length})",
        *(f"RxnF{axis} ({units.force})" for axis in "XYZ"),
        *(f"RxnM{axis} ({units.moment})" for axis in "XYZ"),
        "Combination",
        "Case factors",
        "Snapshot",
        "Analyzed UTC",
        "Model signature",
    ]
    context = [
        result["combination"],
        factors_str,
        result["snapshot_id"],
        result["analyzed_at"],
        result["model_signature"],
    ]
    with open(path, "w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow([_csv_text(col) for col in headers])
        for name, pt, rad, ax, disp, ur, us, umag, rxn in zip(
            result["node_names"],
            points,
            radii,
            axials,
            result["displacements"],
            result["radial_displacement"],
            result["axial_displacement"],
            result["displacement_mag"],
            result["reactions"],
        ):
            row = [
                name,
                *(pt * lf),
                float(rad) * lf,
                float(ax) * lf,
                *(disp * lf),
                float(ur) * lf,
                float(us) * lf,
                float(umag) * lf,
                *(rxn[:3] * ff),
                *(rxn[3:] * mf),
                *context,
            ]
            writer.writerow([_csv_text(cell) for cell in row])


def meridional_profile(result, quantity):
    """Return (axial_s, values, part_labels) in canonical inch-kip units for 2D meridional plots."""
    if quantity not in PROFILE_QUANTITIES:
        raise ValueError(
            f"Unsupported meridional profile quantity {quantity!r}. "
            f"Choose one of: {', '.join(PROFILE_QUANTITIES)}."
        )
    definition = result["definition"]
    origin = np.asarray(definition["origin"], dtype=float)
    axis_idx = "XYZ".index(definition["axis"])
    _, _, domain = PROFILE_QUANTITIES[quantity]

    if domain == "node":
        axial_s = np.asarray(result["points"], dtype=float)[:, axis_idx] - float(origin[axis_idx])
        if quantity == "u_r":
            values = np.asarray(result["radial_displacement"], dtype=float).copy()
        elif quantity == "u_s":
            values = np.asarray(result["axial_displacement"], dtype=float).copy()
        else:
            values = np.asarray(result["displacement_mag"], dtype=float).copy()
        if definition["shape"] == "bin_hopper":
            part_labels = ["Frustum" if s <= 1e-9 else "Cylinder" for s in axial_s]
        else:
            fallback = result["element_parts"][0]
            part_labels = [fallback] * len(axial_s)
        return axial_s, values, part_labels

    centres = np.asarray(result["element_centres"], dtype=float)
    axial_s = centres[:, axis_idx] - float(origin[axis_idx])
    part_labels = list(result["element_parts"])
    if quantity in ("Mx", "My", "Mxy"):
        col = ("Mx", "My", "Mxy").index(quantity)
        values = np.asarray(result["moments"], dtype=float)[:, col].copy()
    elif quantity in ("Sx", "Sy", "Txy"):
        col = ("Sx", "Sy", "Txy").index(quantity)
        values = np.asarray(result["membrane"], dtype=float)[:, col].copy()
    else:
        values = np.asarray(result["element_pressures"], dtype=float).copy()
    return axial_s, values, part_labels
