"""Official PyNite circular bin adaptation and closed-form curved shell benchmarks."""
import math

from .mesh_model import MAX_MESH_ELEMENTS, MeshDefinition
from .model import Material
from .shell_model import (
    ANNULAR_SHAPES,
    SHELL_SHAPE_LABELS,
    ShellDefinition,
    _annulus_count_and_outer,
    shell_axial_bounds,
)


SHELL_CATEGORY = "Curved Shells (Experimental)"
SHELL_EXAMPLES = {
    "official_circular_bin": "Official PyNite - Circular Bin with Conical Hopper",
    "shell_barlow_cylinder": "Curved Shell - Pressurized Barlow Cylinder",
    "shell_annular_plate": "Curved Shell - Clamped Annular Plate",
}
SHELL_NOTES = {
    "official_circular_bin": (
        "Official PyNite adaptation: 15 ft diameter steel circular bin (20 ft cylindrical shell + 10 ft conical hopper to 3 ft outlet, t = 0.25 in, 6 in Quad mesh) under 1.4 x hydrostatic water pressure (62.4 pcf) with pinned springline supports.",
        "2,610 Quads (450 frustum + 2,160 cylinder; 2,646 merged nodes); 54 pinned springline nodes; 1.4F Sum RxnFY +353.398 kip (continuous open-bottom fluid resultant 354.040 kip); radial reaction sum +157.414 kip; max |u| 0.0160382 in (outward u_r max 0.0137117 in); cylinder peak hoop stress Sx 4.236 ksi.",
    ),
    "shell_barlow_cylinder": (
        "Thin-walled circular cylinder (R = 60 in, H = 120 in, t = 0.5 in, E = 29,000 ksi, nu = 0.3, 32 circumferential Quads) under 0.01 ksi internal pressure with frictionless Radial roller bottom support.",
        "Barlow membrane benchmark: exact hoop stress Sx = pR/t = 1.2000 ksi (FE 1.1942 ksi, -0.48% chord) and radial expansion u_r = pR^2/(Et) = 0.0024828 in (FE 0.0024708 in, -0.48%); axial stress Sy ~ 0 ksi and six-component equilibrium residuals near zero.",
    ),
    "shell_annular_plate": (
        "Flat circular annular plate (outer radius a = 60 in, inner radius b = 20 in, t = 1.0 in, E = 3,600 ksi, nu = 0.3, mesh 5 in) with Clamped outer rim and Free inner rim under 0.001 ksi uniform normal pressure.",
        "200 Quads; Roark/Timoshenko closed-form inner-rim deflection w(b) = 0.466455 in (FE 0.469536 in, +0.66%), total vertical reaction +9.9476 kip (continuous +10.0531 kip) and six-component equilibrium passed.",
    ),
}


def shell_example_definition(key="official_circular_bin", unit_system="imperial"):
    """Return a fresh, validated ShellDefinition for the requested curved shell example."""
    if key not in SHELL_EXAMPLES:
        raise ValueError(f"Unknown curved shell example: {key}")
    if key == "official_circular_bin":
        gamma_w = 62.4 / 1000.0 / 12.0**3
        definition = ShellDefinition(
            shape="bin_hopper",
            parameters={"radius": 90.0, "hopper_radius": 18.0, "shell_height": 240.0, "hopper_height": 120.0},
            mesh_size=6.0,
            thickness=0.25,
            material=Material("Steel", E=29000.0, nu=0.3, rho=490.0 / 1000.0 / 12.0**3),
            kx_mod=1.0,
            ky_mod=1.0,
            origin=[0.0, 0.0, 0.0],
            axis="Y",
            mesh_name="MSH1",
            unit_system=unit_system,
            supports={"Springline": "Pinned", "Top rim": "Free", "Hopper outlet": "Free"},
            load_case="Hydrostatic",
            load_factor=1.4,
            pressure_cases={
                "Hydrostatic": {
                    "kind": "hydrostatic",
                    "fluid_density": gamma_w,
                    "fill_level": 240.0,
                    "clip_zero": False,
                }
            },
            combinations={"1.4F": {"Hydrostatic": 1.4}},
            self_weight_case=None,
            self_weight_factor=1.0,
        )
    elif key == "shell_barlow_cylinder":
        definition = ShellDefinition(
            shape="cylinder",
            parameters={"radius": 60.0, "height": 120.0, "num_elements": 32},
            mesh_size=30.0,
            thickness=0.5,
            material=Material("Steel", E=29000.0, nu=0.3, rho=490.0 / 1000.0 / 12.0**3),
            kx_mod=1.0,
            ky_mod=1.0,
            origin=[0.0, 0.0, 0.0],
            axis="Y",
            mesh_name="MSH1",
            unit_system=unit_system,
            supports={"Bottom": "Radial roller", "Top": "Free"},
            load_case="Internal",
            load_factor=1.0,
            pressure_cases={"Internal": {"kind": "uniform", "pressure": 0.01}},
            combinations={},
            self_weight_case=None,
            self_weight_factor=1.0,
        )
    else:  # shell_annular_plate
        definition = ShellDefinition(
            shape="annulus",
            parameters={"outer_radius": 60.0, "inner_radius": 20.0},
            mesh_size=5.0,
            thickness=1.0,
            material=Material("Concrete", E=3600.0, nu=0.3, rho=150.0 / 1000.0 / 12.0**3),
            kx_mod=1.0,
            ky_mod=1.0,
            origin=[0.0, 0.0, 0.0],
            axis="Y",
            mesh_name="MSH1",
            unit_system=unit_system,
            supports={"Outer rim": "Clamped", "Inner rim": "Free"},
            load_case="Pressure",
            load_factor=1.0,
            pressure_cases={"Pressure": {"kind": "uniform", "pressure": 0.001}},
            combinations={},
            self_weight_case=None,
            self_weight_factor=1.0,
        )
    definition.validate()
    return definition


def _preview_mesh_size(generator, params, start_size, *, max_elements=MAX_MESH_ELEMENTS):
    """Coarsen preview mesh_size gently if needed to stay within SpatialProject surface limits."""
    size = float(start_size)
    for _ in range(40):
        candidate = MeshDefinition(generator=generator, parameters=dict(params), mesh_size=size)
        try:
            if candidate.validate() <= max_elements:
                return size
        except ValueError as error:
            if "exceeds" not in str(error):
                raise
        size *= 1.25
    raise ValueError("Unable to coarsen preview mesh within SpatialProject limits.")


def shell_preview_project(definition):
    """Lightweight geometry-only SpatialProject for ExampleBrowser; never solves."""
    from .spatial_model import SpatialProject

    project = SpatialProject(unit_system=definition.unit_system)
    mat = Material(
        name=definition.material.name,
        E=definition.material.E,
        nu=definition.material.nu,
        rho=definition.material.rho,
        preset=definition.material.preset,
    )
    p = dict(definition.parameters)
    if definition.shape == "bin_hopper":
        size = float(definition.mesh_size)
        frust_params = {"large_radius": p["radius"], "small_radius": p["hopper_radius"], "height": p["hopper_height"]}
        size = _preview_mesh_size("frustum", frust_params, size, max_elements=MAX_MESH_ELEMENTS)
        frust_size = size
        cyl_size = size
        outer_n = None
        for _ in range(40):
            try:
                f_count, outer_n = _annulus_count_and_outer(p["hopper_radius"], p["radius"], size, max_elements=MAX_MESH_ELEMENTS)
                cyl_params = {"radius": p["radius"], "height": p["shell_height"], "num_elements": outer_n}
                c_count = MeshDefinition(generator="cylinder", parameters=cyl_params, mesh_size=size).validate()
                if f_count <= MAX_MESH_ELEMENTS and c_count <= MAX_MESH_ELEMENTS:
                    frust_size = cyl_size = size
                    break
            except ValueError as error:
                if "inner circumference" in str(error) or "radial width" in str(error):
                    cyl_size = _preview_mesh_size(
                        "cylinder",
                        {"radius": p["radius"], "height": p["shell_height"], "num_elements": outer_n or 12},
                        size,
                        max_elements=MAX_MESH_ELEMENTS,
                    )
                    cyl_params = {"radius": p["radius"], "height": p["shell_height"], "num_elements": outer_n or 12}
                    break
            size *= 1.25
        else:
            outer_n = max(12, min(48, int(round(2.0 * math.pi * p["radius"] / size))))
            cyl_size = _preview_mesh_size(
                "cylinder",
                {"radius": p["radius"], "height": p["shell_height"], "num_elements": outer_n},
                size,
                max_elements=MAX_MESH_ELEMENTS,
            )
            cyl_params = {"radius": p["radius"], "height": p["shell_height"], "num_elements": outer_n}

        common = dict(
            thickness=definition.thickness,
            material=mat,
            kx_mod=definition.kx_mod,
            ky_mod=definition.ky_mod,
            origin=list(definition.origin),
            axis=definition.axis,
            unit_system=definition.unit_system,
        )
        project.surfaces["Hopper"] = MeshDefinition(name="Hopper", generator="frustum", parameters=frust_params, mesh_size=frust_size, **common)
        project.surfaces["Cylinder"] = MeshDefinition(name="Cylinder", generator="cylinder", parameters=cyl_params, mesh_size=cyl_size, **common)
    else:
        size = float(definition.mesh_size)
        params = dict(p)
        if definition.shape == "annulus_ring" and params["num_quads"] > MAX_MESH_ELEMENTS:
            params["num_quads"] = MAX_MESH_ELEMENTS
        elif definition.shape == "annulus_transition" and 4 * params["num_inner_quads"] > MAX_MESH_ELEMENTS:
            params["num_inner_quads"] = MAX_MESH_ELEMENTS // 4
        elif definition.shape == "cylinder_ring" and params["num_elements"] > MAX_MESH_ELEMENTS:
            params["num_elements"] = MAX_MESH_ELEMENTS
        elif definition.shape in ("annulus", "frustum", "cylinder"):
            size = _preview_mesh_size(definition.shape, params, size, max_elements=MAX_MESH_ELEMENTS)
        project.surfaces[definition.mesh_name] = MeshDefinition(
            name=definition.mesh_name,
            generator=definition.shape,
            parameters=params,
            mesh_size=size,
            thickness=definition.thickness,
            material=mat,
            kx_mod=definition.kx_mod,
            ky_mod=definition.ky_mod,
            origin=list(definition.origin),
            axis=definition.axis,
            unit_system=definition.unit_system,
        )
    project.validate()
    return project


def shell_loading_summary(definition):
    """Unit-aware geometry, support, pressure, and combination summary for ExampleBrowser."""
    u = definition.units
    lf = u.length_factor
    pf = u.factor("pressure")
    df = u.factor("density")
    p = definition.parameters
    if definition.shape == "bin_hopper":
        geom = (
            f"Cylinder R={p['radius']*lf:.6g} {u.length}, H={p['shell_height']*lf:.6g} {u.length} + "
            f"Hopper r={p['hopper_radius']*lf:.6g} {u.length}, h={p['hopper_height']*lf:.6g} {u.length}"
        )
    elif definition.shape in ("cylinder", "cylinder_ring"):
        geom = f"Radius {p['radius']*lf:.6g} {u.length}, height {p['height']*lf:.6g} {u.length}"
    elif definition.shape == "frustum":
        geom = f"Radii {p['small_radius']*lf:.6g}..{p['large_radius']*lf:.6g} {u.length}, height {p['height']*lf:.6g} {u.length}"
    else:
        geom = f"Radii {p['inner_radius']*lf:.6g}..{p['outer_radius']*lf:.6g} {u.length}"

    s_min, s_max = shell_axial_bounds(definition)
    pressures = []
    for case, spec in definition.pressure_cases.items():
        kind = spec["kind"]
        if kind == "uniform":
            pressures.append(f"{case}: uniform {spec['pressure']*pf:+.6g} {u.pressure}")
        elif kind == "hydrostatic":
            clip = "clipped >=0" if spec.get("clip_zero", False) else "signed"
            pressures.append(
                f"{case}: hydrostatic gamma={spec['fluid_density']*df:.6g} {u.density}, "
                f"fill s={spec['fill_level']*lf:.6g} {u.length} ({clip})"
            )
        else:
            pressures.append(
                f"{case}: linear axial {spec['start_pressure']*pf:+.6g} -> {spec['end_pressure']*pf:+.6g} {u.pressure} "
                f"over s=[{s_min*lf:.6g}, {s_max*lf:.6g}] {u.length}"
            )
    if definition.self_weight_case is not None:
        pressures.append(f"Self-weight (-Y): {definition.self_weight_case} x {definition.self_weight_factor:g}")

    supports = "; ".join(f"{ring}: {stype}" for ring, stype in definition.supports.items())
    combinations = "; ".join(
        f"{name} = " + " + ".join(f"{factor:g}{case}" for case, factor in factors.items())
        for name, factors in definition.load_combinations.items()
    )
    mesh_desc = (
        f"{definition.mesh_size*lf:.6g} {u.length} target"
        if definition.shape in ("cylinder", "frustum", "annulus", "bin_hopper")
        else "explicit ring division"
    )
    axisymmetric_note = (
        "Flat annular bending + membrane (Quad3D); raw Quad shear withheld."
        if definition.shape in ANNULAR_SHAPES
        else "Axisymmetric Quad3D shell analysis with strict 6-component equilibrium; raw Quad shear withheld."
    )
    return (
        f"Separate curved shell workspace · {u.summary}\n"
        f"Shape: {SHELL_SHAPE_LABELS[definition.shape]} (axis {definition.axis}) · {geom}\n"
        f"Thickness: {definition.thickness*lf:.6g} {u.length} · Mesh: {mesh_desc}\n"
        f"Supports: {supports}\n"
        + "\n".join(pressures)
        + f"\nCombinations: {combinations}\n"
        + axisymmetric_note
        + "\nThe main frame model and unsaved inputs remain unchanged."
    )
