"""Snapshot-only plate probes; no solver objects, interpolation across elements or solves."""
import csv
import math
from numbers import Real

import numpy as np

from .plate_model import PLANES
from .plate_recovery import polynomial_resultants


def inspect_plate(result, element, xi=0., eta=0.):
    for value in (xi, eta):
        if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value) or not -1 <= value <= 1:
            raise ValueError("Plate probe xi and eta must be finite numbers between -1 and 1.")
    if element not in result["element_names"]:
        raise ValueError("Choose an element belonging to the solved plate snapshot.")
    index = result["element_names"].index(element)
    polygon = result["points"][result["cells"][index]]
    weights = np.array(((1-xi)*(1-eta), (1+xi)*(1-eta), (1+xi)*(1+eta), (1-xi)*(1+eta)))/4
    point = weights @ polygon
    definition = result["definition"]
    if definition["element_type"] == "Rect":
        a, b = np.linalg.norm(polygon[1]-polygon[0]), np.linalg.norm(polygon[3]-polygon[0])
        mat = definition["material"]
        moments, shears = polynomial_resultants(result["inspection"][index], a, b, mat["E"], mat["nu"],
                                                definition["thickness"], xi, eta)
    else:
        moments, shears = weights @ result["inspection"][index], None
    if np.shape(moments) != (3,) or not np.isfinite(moments).all() or (
            shears is not None and (np.shape(shears) != (2,) or not np.isfinite(shears).all())):
        raise ValueError("Plate recovery returned nonfinite or incompatible local values.")
    u, v, _, _ = PLANES[definition["plane"]]
    axes = np.eye(3)[[u, v]]
    axes = np.vstack((axes, np.cross(*axes)))
    global_point = np.array(definition["origin"], dtype=float)
    global_point[[u, v]] += point
    q,gx,gy=result['pressure_coefficients']
    applied,target=float(result['element_pressures'][index]),float(q+gx*point[0]+gy*point[1])
    bearing=float(weights @ np.asarray(result['nodal_bearing_pressure'],dtype=float)[result['cells'][index]]) if 'nodal_bearing_pressure' in result else 0.
    disp_u=float(weights @ np.asarray(result['displacement_u'],dtype=float)[result['cells'][index]]) if 'displacement_u' in result else 0.
    disp_v=float(weights @ np.asarray(result['displacement_v'],dtype=float)[result['cells'][index]]) if 'displacement_v' in result else 0.
    membrane=weights @ np.asarray(result['membrane_inspection'][index],dtype=float) if 'membrane_inspection' in result else np.zeros(3)
    if np.shape(membrane)!=(3,) or not np.isfinite(membrane).all() or not all(math.isfinite(value) for value in (applied,target,bearing,disp_u,disp_v)):
        raise ValueError('Plate pressure recovery returned nonfinite values.')
    from .quad_shear_snapshot import probe
    recovered=probe(result['recovered_shear'],index,xi,eta) if definition['element_type']=='Quad' else {}
    return dict(**recovered,applied_pressure=applied,target_pressure=target,soil_bearing_pressure=bearing,
        displacement_u=disp_u,displacement_v=disp_v,
        element=element, xi=float(xi), eta=float(eta), position=point.tolist(),
        global_position=global_point.tolist(), axes=axes.tolist(),
        **dict(zip(("Mx", "My", "Mxy"), moments.tolist())),
        **dict(zip(("Sx", "Sy", "Txy"), membrane.tolist())),
        **({} if shears is None else dict(zip(("Qx", "Qy"), shears.tolist()))))


def plate_probe_table(result, units, probes=None):
    """All element centres by default; explicit probes retain their own xi/eta."""
    probes = probes if probes is not None else [inspect_plate(result, name) for name in result["element_names"]]
    rect = result["definition"]["element_type"] == "Rect"
    has_subgrade = result["definition"].get("subgrade_modulus", 0.) > 0
    is_wall = result["definition"].get("analysis_mode", "transverse") == "shear_wall"
    headers = ["Element", "xi", "eta", *(f"Local {axis} ({units.length})" for axis in ("x", "y")),
        *(f"Global {axis} ({units.length})" for axis in "XYZ"),
        *(f"{key} ({units.moment}/{units.length})" for key in ("Mx", "My", "Mxy"))]
    if rect:
        headers += [f"{key} ({units.intensity})" for key in ("Qx", "Qy")]
    if not rect:headers += [f'Recovered {key} ({units.intensity})' for key in ('Qx','Qy')]+['Recovered shear status','Recovered fit']
    if not is_wall:
        headers += [f'Applied element pressure ({units.pressure})',f'Target profile pressure ({units.pressure})']
    if has_subgrade:
        headers += [f'Soil bearing pressure ({units.pressure})']
    if is_wall:
        headers += [f'{key} ({units.stress})' for key in ('Sx', 'Sy', 'Txy')]
    rows = [[row["element"], row["xi"], row["eta"],
        *(value*units.length_factor for value in (*row["position"], *row["global_position"])),
        *(row[key]*units.force_factor for key in ("Mx", "My", "Mxy")),
        *([row[key]*units.factor("intensity") for key in ("Qx", "Qy")] if rect else []),
        *([None if row[key] is None else row[key]*units.factor('intensity') for key in ('recovered_Qx','recovered_Qy')] + [row['shear_status'],row['shear_fit_method']] if not rect else []),
        *([row[key]*units.factor('pressure') for key in ('applied_pressure','target_pressure')] if not is_wall else []),
        *([row['soil_bearing_pressure']*units.factor('pressure')] if has_subgrade else []),
        *([row[key]*units.factor('stress') for key in ('Sx', 'Sy', 'Txy')] if is_wall else [])] for row in probes]
    return headers, rows


def write_plate_probes(path, result, units, probes=None):
    headers, rows = plate_probe_table(result, units, probes)
    definition = result["definition"]
    u, v, n, sign = PLANES[definition["plane"]]
    axes = np.eye(3)[[u, v]].tolist()+[(np.eye(3)[n]*sign).tolist()]
    context = [result["combination"], "; ".join(f"{case}: {factor:g}" for case, factor in result["factors"].items()),
        result["snapshot_id"], result["analyzed_at"], result["model_signature"], definition["element_type"],
        "Corrected Rect polynomial" if definition["element_type"] == "Rect" else "Quad bilinear moments; raw Qx/Qy unavailable; recovered centre Q is a separate masked fit",
        *(str(axis) for axis in axes),result["pressure_representation"]]
    if definition['element_type']=='Quad':
        context[6]+=' | '+result['recovered_shear']['method']+' | '+result['recovered_shear']['description']+' | '+result['recovered_shear']['reason']
    with open(path, "w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(headers+["Combination", "Case factors", "Snapshot", "Analyzed UTC", "Model signature",
                                 "Element family", "Recovery", "Local x global vector", "Local y global vector", "Local z global vector", "Pressure representation"])
        writer.writerows([*row, *context] for row in rows)
