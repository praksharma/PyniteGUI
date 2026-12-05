"""Standalone curved-shell analysis workflow using PyNite's axisymmetric and annular Quad3D meshes.

Supported boundary rings are geometry-owned (never tied to generated node IDs).
All inputs and snapshots use canonical inch-kip units; display conversion lives in
UNIT_SYSTEMS. Raw Quad3D transverse shear remains withheld (shears=None) and
every solved combination must pass an independent six-component equilibrium gate.
"""
from dataclasses import asdict, dataclass, field, fields
from datetime import datetime, timezone
import hashlib
from itertools import product
import json
import math
from pathlib import Path
import uuid

import numpy as np
from Pynite import Analysis, FEModel3D
from Pynite.Mesh import AnnulusRingMesh, AnnulusTransRingMesh, CylinderRingMesh
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.linalg import splu

from .equilibrium import FORCE_TOLERANCE, MOMENT_TOLERANCE, RELATIVE_TOLERANCE
from .model import Material, Project, finite_number, identifier, unique_json_object
from .surface_results import QUAD_SHEAR_LIMITATION
from .units import UNIT_SYSTEMS


MAX_SHELL_ELEMENTS = 6000
SHELL_SHAPES = (
    "cylinder",
    "cylinder_ring",
    "frustum",
    "annulus",
    "annulus_ring",
    "annulus_transition",
    "bin_hopper",
)
SHELL_SHAPE_LABELS = {
    "cylinder": "Cylinder",
    "cylinder_ring": "Cylinder ring",
    "frustum": "Conical frustum",
    "annulus": "Annulus",
    "annulus_ring": "Annular ring",
    "annulus_transition": "Annular transition ring",
    "bin_hopper": "Circular bin with conical hopper",
}
SHELL_PARAMETERS = {
    "cylinder": {"radius": 60.0, "height": 120.0, "num_elements": 0},
    "cylinder_ring": {"radius": 60.0, "height": 30.0, "num_elements": 16},
    "frustum": {"large_radius": 60.0, "small_radius": 30.0, "height": 60.0},
    "annulus": {"outer_radius": 60.0, "inner_radius": 30.0},
    "annulus_ring": {"outer_radius": 60.0, "inner_radius": 30.0, "num_quads": 16},
    "annulus_transition": {"outer_radius": 60.0, "inner_radius": 30.0, "num_inner_quads": 8},
    "bin_hopper": {"radius": 90.0, "hopper_radius": 18.0, "shell_height": 240.0, "hopper_height": 120.0},
}
SHAPE_RINGS = {
    "cylinder": ("Bottom", "Top"),
    "cylinder_ring": ("Bottom", "Top"),
    "frustum": ("Top rim", "Bottom rim"),
    "annulus": ("Outer rim", "Inner rim"),
    "annulus_ring": ("Outer rim", "Inner rim"),
    "annulus_transition": ("Outer rim", "Inner rim"),
    "bin_hopper": ("Springline", "Top rim", "Hopper outlet"),
}
RING_SUPPORT_TYPES = ("Free", "Pinned", "Clamped", "Radial roller", "Axial roller")
RING_SUPPORT_DESCRIPTIONS = {
    "Free": "All 6 DOFs unrestrained (DX, DY, DZ, RX, RY, RZ free).",
    "Pinned": "All 3 translations fixed (DX, DY, DZ = 0); all 3 rotations free.",
    "Clamped": "All 6 DOFs fixed (DX, DY, DZ, RX, RY, RZ = 0).",
    "Radial roller": "Axial (u_s = 0) and circumferential (u_theta = 0) translations fixed; radial expansion (u_r) and rotations free.",
    "Axial roller": "Transverse plane translations fixed (u_r = u_theta = 0); axial translation (u_s) and rotations free.",
}
PRESSURE_KINDS = ("uniform", "hydrostatic", "linear_axial")
COUNT_KEYS = ("num_quads", "num_inner_quads", "num_elements")
ANNULAR_SHAPES = ("annulus", "annulus_ring", "annulus_transition")

# Constant 4x4 matrix extrapolating Quad3D 2x2 Gauss-point values ((-gp,-gp),
# (gp,-gp), (gp,gp), (-gp,gp)) to the four natural corners ((-1,-1), (1,-1),
# (1,1), (-1,1)), matching Quad3D.moment() and Quad3D.membrane().
_GP = 1.0 / math.sqrt(3.0)
_CORNER_EXTRAP = np.array([
    [
        0.25 * (1.0 - xi / _GP) * (1.0 - eta / _GP),
        0.25 * (1.0 + xi / _GP) * (1.0 - eta / _GP),
        0.25 * (1.0 + xi / _GP) * (1.0 + eta / _GP),
        0.25 * (1.0 - xi / _GP) * (1.0 + eta / _GP),
    ]
    for xi, eta in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0))
], dtype=float)
_GAUSS_POINTS = ((-_GP, -_GP), (_GP, -_GP), (_GP, _GP), (-_GP, _GP))


def default_supports(shape):
    """Return sensible default ring supports for a given shell shape."""
    rings = SHAPE_RINGS[shape]
    if shape == "bin_hopper":
        return {"Springline": "Pinned", "Top rim": "Free", "Hopper outlet": "Free"}
    return {rings[0]: "Pinned", **{ring: "Free" for ring in rings[1:]}}


def _annulus_count_and_outer(inner, outer, size, max_elements=MAX_SHELL_ELEMENTS):
    """Simulate AnnulusMesh radial subdivision to return (element_count, outer_n_circ)."""
    n = int(2.0 * math.pi * inner / size)
    if n < 3:
        raise ValueError("Mesh size is too large for the inner circumference (at least 3 divisions required).")
    radius, count = float(inner), 0
    outer_n = n
    while round(radius, 10) < round(outer, 10):
        arc = 2.0 * math.pi * radius / n
        radial = int((outer - radius) / min(size, 3.0 * arc))
        if radial < 1:
            raise ValueError("Mesh size is too large for the radial width; reduce it.")
        step = (outer - radius) / radial
        transition = arc > 3.0 * size
        count += n * (4 if transition else 1)
        if count > max_elements:
            raise ValueError(f"Shell mesh exceeds {max_elements} elements; increase mesh size.")
        if transition:
            n *= 3
            outer_n = n
        radius += step
    return count, outer_n


def _cylinder_vert_count(height, size):
    """Simulate CylinderMesh vertical stepping exactly."""
    y = 0.0
    total = 0
    while round(y, 10) < round(height, 10):
        rem = height - y
        n_vert = max(int(abs(rem) / size), 1)
        total += 1
        if total > MAX_SHELL_ELEMENTS:
            raise ValueError(f"Shell mesh exceeds {MAX_SHELL_ELEMENTS} elements; increase mesh size.")
        y += rem / n_vert
    return total


def estimate_shell_elements(definition):
    """Bound element count cleanly before allocating any PyNite mesh."""
    p = definition.parameters
    shape = definition.shape
    if shape in ("annulus", "frustum"):
        inner, outer = (p["small_radius"], p["large_radius"]) if shape == "frustum" else (p["inner_radius"], p["outer_radius"])
        count, _ = _annulus_count_and_outer(inner, outer, definition.mesh_size)
        return count
    if shape == "annulus_ring":
        count = p["num_quads"]
    elif shape == "annulus_transition":
        count = 4 * p["num_inner_quads"]
    elif shape == "cylinder_ring":
        count = p["num_elements"]
    elif shape == "cylinder":
        n = p["num_elements"] or int(round(2.0 * math.pi * p["radius"] / definition.mesh_size))
        if n < 3:
            raise ValueError("Automatic cylinder divisions are below 3; reduce the mesh size.")
        count = n * _cylinder_vert_count(p["height"], definition.mesh_size)
    else:  # bin_hopper
        frustum_count, n_outer = _annulus_count_and_outer(p["hopper_radius"], p["radius"], definition.mesh_size)
        cyl_count = n_outer * _cylinder_vert_count(p["shell_height"], definition.mesh_size)
        count = frustum_count + cyl_count
    if count <= 0 or count > MAX_SHELL_ELEMENTS:
        raise ValueError(f"Shell mesh exceeds {MAX_SHELL_ELEMENTS} elements; reduce divisions or increase mesh size.")
    return count


def shell_axial_bounds(definition):
    """Return (s_min, s_max) relative to definition.origin along revolution axis."""
    p = definition.parameters
    if definition.shape in ("cylinder", "cylinder_ring"):
        return (0.0, float(p["height"]))
    if definition.shape == "frustum":
        return (-float(p["height"]), 0.0)
    if definition.shape == "bin_hopper":
        return (-float(p["hopper_height"]), float(p["shell_height"]))
    return (0.0, 0.0)


def _normalize_pressure_spec(spec):
    if not isinstance(spec, dict) or "kind" not in spec:
        return spec
    if spec["kind"] == "hydrostatic" and set(spec) == {"kind", "fluid_density", "fill_level"}:
        return {**spec, "clip_zero": False}
    return dict(spec)


def _validate_pressure_spec(shape, spec, *, strict_schema=False):
    if not isinstance(spec, dict):
        raise ValueError("Pressure case specifications must be objects.")
    kind = spec.get("kind")
    if not isinstance(kind, str) or kind not in PRESSURE_KINDS:
        raise ValueError(f"Pressure kind must be one of {', '.join(PRESSURE_KINDS)}.")
    if kind == "uniform":
        if set(spec) != {"kind", "pressure"}:
            raise ValueError("Uniform pressure cases require kind and pressure.")
        if not finite_number(spec["pressure"]) or abs(spec["pressure"]) > 1e6:
            raise ValueError("Uniform pressure must be finite and within +/-1e6 kip/in2.")
    elif kind == "hydrostatic":
        expected = {"kind", "fluid_density", "fill_level", "clip_zero"}
        allowed = expected if strict_schema else (expected, {"kind", "fluid_density", "fill_level"})
        if strict_schema and set(spec) != expected:
            raise ValueError("Hydrostatic pressure cases require kind, fluid_density, fill_level and clip_zero.")
        if not strict_schema and set(spec) not in allowed:
            raise ValueError("Hydrostatic pressure cases require kind, fluid_density, fill_level (and optional clip_zero).")
        for key in ("fluid_density", "fill_level"):
            if not finite_number(spec[key]) or abs(spec[key]) > 1e6:
                raise ValueError(f"Hydrostatic {key} must be finite and within +/-1e6.")
        clip = spec.get("clip_zero", False)
        if type(clip) is not bool:
            raise ValueError("Hydrostatic clip_zero must be a boolean.")
    else:  # linear_axial
        if shape in ANNULAR_SHAPES:
            raise ValueError("Linear axial pressure requires an axial shell height (cylinder, frustum, or bin_hopper).")
        if set(spec) != {"kind", "start_pressure", "end_pressure"}:
            raise ValueError("Linear axial pressure cases require kind, start_pressure and end_pressure.")
        for key in ("start_pressure", "end_pressure"):
            if not finite_number(spec[key]) or abs(spec[key]) > 1e6:
                raise ValueError(f"Linear axial {key} must be finite and within +/-1e6 kip/in2.")


def _case_pressure_at_axial(spec, axial_s, axial_bounds):
    kind = spec["kind"]
    if kind == "uniform":
        return float(spec["pressure"])
    if kind == "hydrostatic":
        head = float(spec["fill_level"]) - float(axial_s)
        if spec.get("clip_zero", False) and head <= 0.0:
            return 0.0
        return float(spec["fluid_density"]) * head
    s_min, s_max = axial_bounds
    span = s_max - s_min
    ratio = (float(axial_s) - s_min) / span if span > 0.0 else 0.0
    return float(spec["start_pressure"]) + (float(spec["end_pressure"]) - float(spec["start_pressure"])) * ratio


def shell_target_pressure(definition_or_dict, factors, global_position, axial_bounds=None, normal=None):
    """Evaluate total combined pressure (including normal self-weight if normal is given) at a 3D point."""
    if isinstance(definition_or_dict, dict):
        axis_idx = "XYZ".index(definition_or_dict["axis"])
        origin = definition_or_dict["origin"]
        axial_s = float(global_position[axis_idx]) - float(origin[axis_idx])
        p_cases = definition_or_dict["pressure_cases"]
        sw_case = definition_or_dict["self_weight_case"]
        sw_factor = float(definition_or_dict["self_weight_factor"])
        rho = float(definition_or_dict["material"]["rho"])
        thickness = float(definition_or_dict["thickness"])
        if axial_bounds is None:
            p = definition_or_dict["parameters"]
            shape = definition_or_dict["shape"]
            if shape in ("cylinder", "cylinder_ring"):
                axial_bounds = (0.0, float(p["height"]))
            elif shape == "frustum":
                axial_bounds = (-float(p["height"]), 0.0)
            elif shape == "bin_hopper":
                axial_bounds = (-float(p["hopper_height"]), float(p["shell_height"]))
            else:
                axial_bounds = (0.0, 0.0)
    else:
        axis_idx = "XYZ".index(definition_or_dict.axis)
        axial_s = float(global_position[axis_idx]) - float(definition_or_dict.origin[axis_idx])
        p_cases = definition_or_dict.pressure_cases
        sw_case = definition_or_dict.self_weight_case
        sw_factor = float(definition_or_dict.self_weight_factor)
        rho = float(definition_or_dict.material.rho)
        thickness = float(definition_or_dict.thickness)
        axial_bounds = axial_bounds if axial_bounds is not None else shell_axial_bounds(definition_or_dict)
    total = 0.0
    for case, factor in factors.items():
        if factor:
            total += float(factor) * _case_pressure_at_axial(p_cases[case], axial_s, axial_bounds)
    if normal is not None and sw_case is not None:
        sw_combo = float(factors.get(sw_case, 0.0))
        if sw_combo:
            gravity_y = -rho * thickness * sw_factor * sw_combo
            total += gravity_y * float(np.asarray(normal, dtype=float)[1])
    return total


@dataclass
class ShellDefinition:
    shape: str = "cylinder"
    parameters: dict = field(default_factory=lambda: dict(SHELL_PARAMETERS["cylinder"]))
    mesh_size: float = 15.0
    thickness: float = 0.5
    material: Material = field(default_factory=lambda: Material("Steel", E=29000.0, nu=0.3, rho=0.49 / 12**3))
    kx_mod: float = 1.0
    ky_mod: float = 1.0
    origin: list = field(default_factory=lambda: [0.0, 0.0, 0.0])
    axis: str = "Y"
    mesh_name: str = "MSH1"
    unit_system: str = "imperial"
    supports: dict = field(default_factory=lambda: default_supports("cylinder"))
    load_case: str = "Hydrostatic"
    load_factor: float = 1.0
    pressure_cases: dict = field(default_factory=lambda: {"Hydrostatic": {"kind": "uniform", "pressure": 0.01}})
    combinations: dict = field(default_factory=dict)
    self_weight_case: str | None = None
    self_weight_factor: float = 1.0

    def __post_init__(self):
        if isinstance(self.pressure_cases, dict):
            self.pressure_cases = {
                key: _normalize_pressure_spec(value) if isinstance(value, dict) else value
                for key, value in self.pressure_cases.items()
            }

    @property
    def units(self):
        return UNIT_SYSTEMS[self.unit_system]

    @property
    def ring_names(self):
        return SHAPE_RINGS[self.shape]

    @property
    def load_cases(self):
        return list(self.pressure_cases)

    @property
    def load_combinations(self):
        return {"Shell": {self.load_case: self.load_factor}, **self.combinations}

    @property
    def positive_pressure_direction(self):
        if self.shape in ANNULAR_SHAPES:
            return f"-{self.axis} (+local z)"
        return "Outward radial (+local z)"

    validate_load_name = staticmethod(Project.validate_load_name)

    def validate_combination(self, name, factors):
        Project.validate_combination(self, name, factors)
        if name == "Shell":
            raise ValueError("Shell is the primary-case combination; edit its factor in the main controls.")
        if len(name) > 80 or any(abs(factor) > 1e6 for factor in factors.values()):
            raise ValueError("Use combination names up to 80 characters and factors within +/-1e6.")

    def rename_case(self, previous, name):
        self.validate_load_name(name)
        if previous not in self.pressure_cases:
            raise ValueError(f"Pressure case {previous} does not exist.")
        if name in self.pressure_cases and previous != name:
            raise ValueError("A pressure case with that name already exists.")
        updated = {}
        for key, value in self.pressure_cases.items():
            updated[name if key == previous else key] = value
        self.pressure_cases = updated
        if self.load_case == previous:
            self.load_case = name
        for factors in self.combinations.values():
            if previous in factors:
                factors[name] = factors.pop(previous)
        if self.self_weight_case == previous:
            self.self_weight_case = name

    def validate(self, *, _strict_schema=False):
        if not isinstance(self.shape, str) or self.shape not in SHELL_SHAPES:
            raise ValueError(f"Unknown curved shell shape: {self.shape!r}.")
        if not isinstance(self.parameters, dict) or set(self.parameters) != set(SHELL_PARAMETERS[self.shape]):
            raise ValueError("Shell parameters do not match the selected shape.")
        for key, value in self.parameters.items():
            if key in COUNT_KEYS:
                if type(value) is not int or not (value == 0 and self.shape == "cylinder") and not 3 <= value <= MAX_SHELL_ELEMENTS:
                    raise ValueError("Circumferential divisions must be integers >= 3 (0 is automatic for Cylinder only).")
            elif not finite_number(value) or not 1e-6 <= value <= 1e6:
                raise ValueError(f"{key} must be a positive finite length between 1e-6 and 1e6 inches.")
        p = self.parameters
        if self.shape in ANNULAR_SHAPES and p["outer_radius"] - p["inner_radius"] < 1e-6:
            raise ValueError("Outer radius must be larger than inner radius.")
        if self.shape == "frustum" and p["large_radius"] - p["small_radius"] < 1e-6:
            raise ValueError("Large radius must be larger than small radius.")
        if self.shape == "bin_hopper" and p["radius"] - p["hopper_radius"] < 1e-6:
            raise ValueError("Cylinder shell radius must be larger than hopper outlet radius.")
        for key in ("mesh_size", "thickness", "kx_mod", "ky_mod"):
            value = getattr(self, key)
            if not finite_number(value) or not 1e-6 <= value <= 1e6:
                raise ValueError(f"{key} must be finite and between 1e-6 and 1e6.")
        if not isinstance(self.material, Material):
            raise ValueError("Invalid shell material.")
        self.material.validate()
        if self.material.fy is not None:
            raise ValueError("Curved shell analysis is elastic; steel fy belongs to explicit frame plastic profiles.")
        if self.material.shear_modulus is not None:
            raise ValueError("Curved shell materials require G derived from E and nu; Quad3D derives G internally.")
        if not isinstance(self.origin, list) or len(self.origin) != 3 or any(
                not finite_number(value) or abs(value) > 1e6 for value in self.origin):
            raise ValueError("Origin must contain three finite coordinates within +/-1e6 inches.")
        if not isinstance(self.axis, str) or self.axis not in ("X", "Y", "Z"):
            raise ValueError("Shell revolution axis must be X, Y, or Z.")
        if not identifier(self.mesh_name) or len(self.mesh_name) > 80:
            raise ValueError("Mesh name must be a nonempty identifier up to 80 characters without surrounding spaces.")
        if not isinstance(self.unit_system, str) or self.unit_system not in UNIT_SYSTEMS:
            raise ValueError("Unknown unit system.")
        if not isinstance(self.supports, dict) or set(self.supports) != set(SHAPE_RINGS[self.shape]) or any(
                not isinstance(v, str) or v not in RING_SUPPORT_TYPES for v in self.supports.values()):
            raise ValueError("Shell ring supports do not match the selected shape or use an unsupported boundary condition.")
        if not identifier(self.load_case) or len(self.load_case) > 80:
            raise ValueError("Enter a nonempty primary load case up to 80 characters without surrounding spaces.")
        if not finite_number(self.load_factor) or abs(self.load_factor) > 1e6:
            raise ValueError("Primary Shell load factor must be finite and within +/-1e6.")
        if not isinstance(self.pressure_cases, dict) or not 1 <= len(self.pressure_cases) <= 32:
            raise ValueError("Define between 1 and 32 shell pressure cases.")
        if self.load_case not in self.pressure_cases:
            raise ValueError("Primary load_case must exist in pressure_cases.")
        for name, spec in self.pressure_cases.items():
            if not identifier(name) or len(name) > 80:
                raise ValueError("Pressure case names must be nonempty identifiers up to 80 characters.")
            _validate_pressure_spec(self.shape, spec, strict_schema=_strict_schema)
        if not _strict_schema:
            self.pressure_cases = {key: _normalize_pressure_spec(value) for key, value in self.pressure_cases.items()}
        if not isinstance(self.combinations, dict) or len(self.combinations) > 31:
            raise ValueError("Use at most 32 shell combinations including Shell.")
        for name, factors in self.combinations.items():
            self.validate_combination(name, factors)
        if not finite_number(self.self_weight_factor) or not 0.0 < self.self_weight_factor <= 1e6:
            raise ValueError("Shell self-weight factor must be positive and at most 1e6.")
        if self.self_weight_case is not None:
            if not isinstance(self.self_weight_case, str) or self.self_weight_case not in self.load_cases:
                raise ValueError("Shell self-weight requires an existing pressure case.")
            if self.axis != "Y":
                raise ValueError("Shell self-weight requires vertical revolution axis 'Y'; non-vertical gravity introduces asymmetric weak-drilling imbalance.")
        return estimate_shell_elements(self)

    def to_dict(self):
        self.validate()
        data = {"format": "pynitegui-curved-shell", "version": 1, "units": "in-kip", **asdict(self)}
        data["material"].pop("fy")
        data["material"].pop("shear_modulus")
        return data

    @classmethod
    def from_dict(cls, data):
        if (not isinstance(data, dict) or data.get("format") != "pynitegui-curved-shell"
                or type(data.get("version")) is not int or data["version"] != 1 or data.get("units") != "in-kip"):
            raise ValueError("Unsupported curved shell file.")
        values = {key: value for key, value in data.items() if key not in ("format", "version", "units")}
        if set(values) != {item.name for item in fields(cls)}:
            raise ValueError("Curved shell file fields do not match the version 1 schema.")
        for dict_key in ("material", "parameters", "supports", "pressure_cases", "combinations"):
            if not isinstance(values[dict_key], dict):
                raise ValueError(f"Invalid curved shell {dict_key} object.")
        if set(values["material"]) != {"name", "E", "nu", "rho", "preset"}:
            raise ValueError("Curved shell material fields do not match the version 1 schema.")
        if any(not isinstance(v, dict) for v in values["combinations"].values()):
            raise ValueError("Invalid curved shell combination entry.")
        for spec in values["pressure_cases"].values():
            _validate_pressure_spec(values["shape"], spec, strict_schema=True)
        try:
            values["material"] = Material(**values["material"])
            values["parameters"] = dict(values["parameters"])
            values["supports"] = dict(values["supports"])
            values["pressure_cases"] = {k: dict(v) for k, v in values["pressure_cases"].items()}
            values["combinations"] = {k: dict(v) for k, v in values["combinations"].items()}
            result = cls(**values)
            result.validate(_strict_schema=True)
            return result
        except (TypeError, KeyError) as error:
            raise ValueError(f"Invalid curved shell file: {error}") from error

    @classmethod
    def open(cls, path):
        if Path(path).stat().st_size > 500000:
            raise ValueError("Curved shell file is too large.")
        return cls.from_dict(json.loads(Path(path).read_text(), object_pairs_hook=unique_json_object))


def transfer_curved_mesh(mesh_definition, shell_definition=None):
    """Convert any non-rectangular Quad MeshDefinition into a validated ShellDefinition."""
    mesh_definition.validate()
    if mesh_definition.generator == "rectangle":
        raise ValueError("Use transverse plate transfer for Rectangle recipes; curved shell analysis requires an annulus, cylinder, or frustum recipe.")
    if mesh_definition.element_type != "Quad":
        raise ValueError("Curved shell analysis requires Quad elements.")
    mat = Material(
        name=mesh_definition.material.name,
        E=mesh_definition.material.E,
        nu=mesh_definition.material.nu,
        rho=mesh_definition.material.rho,
        preset=mesh_definition.material.preset,
    )
    candidate = (
        ShellDefinition.from_dict(shell_definition.to_dict())
        if shell_definition is not None
        else ShellDefinition(supports=default_supports(mesh_definition.generator))
    )
    candidate.shape = mesh_definition.generator
    candidate.parameters = dict(mesh_definition.parameters)
    candidate.mesh_size = mesh_definition.mesh_size
    candidate.thickness = mesh_definition.thickness
    candidate.material = mat
    candidate.kx_mod = mesh_definition.kx_mod
    candidate.ky_mod = mesh_definition.ky_mod
    candidate.origin = list(mesh_definition.origin)
    candidate.axis = mesh_definition.axis
    candidate.mesh_name = mesh_definition.name
    candidate.unit_system = mesh_definition.unit_system
    if set(candidate.supports) != set(SHAPE_RINGS[candidate.shape]):
        candidate.supports = default_supports(candidate.shape)
    candidate.validate()
    if shell_definition is None:
        return candidate
    for item in fields(ShellDefinition):
        setattr(shell_definition, item.name, getattr(candidate, item.name))
    return shell_definition


def _merge_duplicate_nodes_fast(model, tolerance):
    """O(N) spatial-bucket duplicate node merge matching FEModel3D.merge_duplicate_nodes."""
    cell = max(float(tolerance) * 10.0, 1e-12)
    buckets = {}
    kept_nodes = []
    remap = {}
    offsets = tuple(product((-1, 0, 1), repeat=3))

    def key(pt):
        return (math.floor(pt[0] / cell), math.floor(pt[1] / cell), math.floor(pt[2] / cell))

    for node in model.nodes.values():
        pt = (node.X, node.Y, node.Z)
        k = key(pt)
        match = None
        best_idx = len(kept_nodes)
        for off in offsets:
            for idx, cand in buckets.get((k[0] + off[0], k[1] + off[1], k[2] + off[2]), ()):
                if idx < best_idx:
                    dx, dy, dz = pt[0] - cand.X, pt[1] - cand.Y, pt[2] - cand.Z
                    if dx * dx + dy * dy + dz * dz <= tolerance * tolerance:
                        match = cand
                        best_idx = idx
        if match is None:
            idx = len(kept_nodes)
            kept_nodes.append(node)
            buckets.setdefault(k, []).append((idx, node))
        else:
            remap[node.name] = match
            for dof in ("support_DX", "support_DY", "support_DZ", "support_RX", "support_RY", "support_RZ"):
                if getattr(node, dof):
                    setattr(match, dof, True)

    if not remap:
        return

    for element in model.quads.values():
        for attr in ("i_node", "j_node", "m_node", "n_node"):
            nd = getattr(element, attr)
            if nd.name in remap:
                setattr(element, attr, remap[nd.name])

    for mesh in model.meshes.values():
        updated_nodes = {}
        for name, nd in mesh.nodes.items():
            target = remap.get(name, nd)
            updated_nodes[target.name] = target
        mesh.nodes = updated_nodes

    model.nodes = {node.name: node for node in kept_nodes}


def _renumber_model(model):
    """Renumber nodes N1..NN and quads Q1..QE cleanly after merge and translation."""
    nodes = list(model.nodes.values())
    for index, node in enumerate(nodes, 1):
        node.name = f"N{index}"
    model.nodes = {node.name: node for node in nodes}
    for mesh in model.meshes.values():
        mesh.nodes = {node.name: node for node in mesh.nodes.values()}

    quads = list(model.quads.values())
    for index, quad in enumerate(quads, 1):
        quad.name = f"Q{index}"
    model.quads = {quad.name: quad for quad in quads}
    for mesh in model.meshes.values():
        mesh.elements = {el.name: el for el in mesh.elements.values()}


def _quad_metrics(quad):
    """Return exact planar quad area, centroid, local axes (3x3), and corner shape-integral weights."""
    pts = np.array([
        [quad.i_node.X, quad.i_node.Y, quad.i_node.Z],
        [quad.j_node.X, quad.j_node.Y, quad.j_node.Z],
        [quad.m_node.X, quad.m_node.Y, quad.m_node.Z],
        [quad.n_node.X, quad.n_node.Y, quad.n_node.Z],
    ], dtype=float)
    T = quad.T()[:3, :3]
    local_x, local_y = T[0], T[1]
    rel = pts - pts[0]
    lx = rel @ local_x
    ly = rel @ local_y
    area = 0.0
    moment_pos = np.zeros(3)
    nodal_area = np.zeros(4)
    for xi, eta in _GAUSS_POINTS:
        N = np.array([
            0.25 * (1.0 - xi) * (1.0 - eta),
            0.25 * (1.0 + xi) * (1.0 - eta),
            0.25 * (1.0 + xi) * (1.0 + eta),
            0.25 * (1.0 - xi) * (1.0 + eta),
        ], dtype=float)
        J = 0.25 * np.array([
            [lx[0] * (eta - 1.0) - lx[1] * (eta - 1.0) + lx[2] * (eta + 1.0) - lx[3] * (eta + 1.0),
             ly[0] * (eta - 1.0) - ly[1] * (eta - 1.0) + ly[2] * (eta + 1.0) - ly[3] * (eta + 1.0)],
            [lx[0] * (xi - 1.0) - lx[1] * (xi + 1.0) + lx[2] * (xi + 1.0) - lx[3] * (xi - 1.0),
             ly[0] * (xi - 1.0) - ly[1] * (xi + 1.0) + ly[2] * (xi + 1.0) - ly[3] * (xi - 1.0)],
        ], dtype=float)
        detJ = float(np.linalg.det(J))
        area += detJ
        moment_pos += (N @ pts) * detJ
        nodal_area += N * detJ
    return area, moment_pos / area, T, nodal_area


def shell_quality(model):
    """Verify coordinates, edge ratios, planarity, and Gauss-point Jacobians on all quads."""
    if not model.quads:
        raise ValueError("Generated shell contains no quadrilateral elements.")
    nodes = list(model.nodes.values())
    indices = {node.name: index for index, node in enumerate(nodes)}
    points = np.array([(node.X, node.Y, node.Z) for node in nodes], dtype=float)
    if not np.isfinite(points).all():
        raise ValueError("Shell node coordinates are not finite.")
    cells = np.array(
        [[indices[n.name] for n in (q.i_node, q.j_node, q.m_node, q.n_node)] for q in model.quads.values()],
        dtype=int,
    )
    polygons = points[cells]
    edges = np.linalg.norm(np.roll(polygons, -1, axis=1) - polygons, axis=2)
    if np.any(edges.min(axis=1) < 1e-8):
        raise ValueError("Generated shell contains a degenerate edge.")
    ratio = edges.max(axis=1) / edges.min(axis=1)
    if np.any(ratio > 20.0):
        raise ValueError("Generated shell element edge ratio exceeds 20; revise mesh options.")
    for poly in polygons:
        x = poly[1] - poly[0]
        x /= np.linalg.norm(x)
        normal = np.cross(x, poly[3] - poly[0])
        norm = np.linalg.norm(normal)
        if norm < 1e-12:
            raise ValueError("Generated shell contains a degenerate face.")
        normal /= norm
        span = float(np.max(np.linalg.norm(poly - poly[0], axis=1)))
        if max(abs((poly - poly[0]) @ normal)) > 1e-7 * span:
            raise ValueError("Generated shell face is not planar.")
        local = np.column_stack(((poly - poly[0]) @ x, (poly - poly[0]) @ np.cross(normal, x)))
        for xi, eta in _GAUSS_POINTS:
            derivatives = np.array([
                [-(1.0 - eta), 1.0 - eta, 1.0 + eta, -(1.0 + eta)],
                [-(1.0 - xi), -(1.0 + xi), 1.0 + xi, 1.0 - xi],
            ]) / 4.0
            if np.linalg.det(derivatives @ local) <= 1e-14:
                raise ValueError("Generated shell face has a nonpositive Jacobian.")
    return {"elements": len(cells), "nodes": len(points), "max_edge_ratio": float(ratio.max())}


def _ring_selectors(definition):
    """Return mapping of ring_name -> predicate(rel_pos) -> bool for boundary assignment."""
    p = definition.parameters
    ax_idx = "XYZ".index(definition.axis)
    p1, p2 = [i for i in range(3) if i != ax_idx]

    def on_ring(rel, target_s, target_r=None):
        s = rel[ax_idx]
        tol_s = 1e-7 * max(1.0, abs(target_s))
        if not math.isclose(s, target_s, abs_tol=tol_s):
            return False
        if target_r is None:
            return True
        r = math.hypot(rel[p1], rel[p2])
        tol_r = 1e-7 * max(1.0, target_r)
        return math.isclose(r, target_r, abs_tol=tol_r)

    shape = definition.shape
    if shape in ("cylinder", "cylinder_ring"):
        h = float(p["height"])
        return {
            "Bottom": lambda rel: on_ring(rel, 0.0),
            "Top": lambda rel: on_ring(rel, h),
        }
    if shape == "frustum":
        h = float(p["height"])
        return {
            "Top rim": lambda rel: on_ring(rel, 0.0, float(p["large_radius"])),
            "Bottom rim": lambda rel: on_ring(rel, -h, float(p["small_radius"])),
        }
    if shape in ANNULAR_SHAPES:
        r_out, r_in = float(p["outer_radius"]), float(p["inner_radius"])
        return {
            "Outer rim": lambda rel: on_ring(rel, 0.0, r_out),
            "Inner rim": lambda rel: on_ring(rel, 0.0, r_in),
        }
    # bin_hopper
    r_shell = float(p["radius"])
    r_hop = float(p["hopper_radius"])
    h_shell = float(p["shell_height"])
    h_hop = float(p["hopper_height"])
    return {
        "Springline": lambda rel: on_ring(rel, 0.0, r_shell),
        "Top rim": lambda rel: on_ring(rel, h_shell, r_shell),
        "Hopper outlet": lambda rel: on_ring(rel, -h_hop, r_hop),
    }


def _apply_ring_supports(model, definition):
    selectors = _ring_selectors(definition)
    ax_idx = "XYZ".index(definition.axis)
    p1, p2 = [i for i in range(3) if i != ax_idx]
    radial_rollers = {}
    ring_node_counts = dict.fromkeys(SHAPE_RINGS[definition.shape], 0)

    for node in model.nodes.values():
        rel = np.array([node.X, node.Y, node.Z], dtype=float) - np.asarray(definition.origin, dtype=float)
        matched = [ring for ring, pred in selectors.items() if pred(rel)]
        if not matched:
            continue
        for ring in matched:
            ring_node_counts[ring] += 1
        fixed = [False] * 6
        has_radial_roller = False
        for ring in matched:
            stype = definition.supports[ring]
            if stype == "Pinned":
                fixed[0] = fixed[1] = fixed[2] = True
            elif stype == "Clamped":
                fixed = [True] * 6
            elif stype == "Axial roller":
                fixed[p1] = fixed[p2] = True
            elif stype == "Radial roller":
                has_radial_roller = True
        if any(fixed):
            model.def_support(node.name, *fixed)
        if has_radial_roller and not (fixed[0] and fixed[1] and fixed[2]):
            r_vec = rel.copy()
            r_vec[ax_idx] = 0.0
            r_norm = float(np.linalg.norm(r_vec))
            e_r = r_vec / r_norm
            e_s = np.eye(3)[ax_idx]
            e_theta = np.cross(e_s, e_r)
            radial_rollers[node.name] = (e_r, e_theta, e_s)

    for ring, count in ring_node_counts.items():
        if count == 0:
            raise ValueError(f"Support ring '{ring}' matched no generated nodes.")
    return radial_rollers


def build_shell(definition):
    """Generate PyNite FEModel3D for any curved shell shape with geometry-owned loads/supports."""
    definition.validate()
    model = FEModel3D()
    mat = definition.material
    model.add_material(mat.name, mat.E, mat.G, mat.nu, mat.rho)
    p = dict(definition.parameters)
    shape = definition.shape
    common = dict(
        thickness=definition.thickness,
        material_name=mat.name,
        kx_mod=definition.kx_mod,
        ky_mod=definition.ky_mod,
        origin=[0.0, 0.0, 0.0],
    )
    element_parts = {}

    if shape == "bin_hopper":
        model.add_frustrum_mesh(
            "MSH1",
            definition.mesh_size,
            p["radius"],
            p["hopper_radius"],
            p["hopper_height"],
            **common,
            axis=definition.axis,
        )
        msh1 = model.meshes["MSH1"]
        msh1.generate()
        n_hopper = msh1.num_quads_outer
        model.add_cylinder_mesh(
            "MSH2",
            definition.mesh_size,
            p["radius"],
            p["shell_height"],
            **common,
            axis=definition.axis,
            num_elements=n_hopper,
            element_type="Quad",
        )
        msh2 = model.meshes["MSH2"]
        if not msh2.is_generated:
            msh2.generate()
        for el in msh1.elements.values():
            element_parts[id(el)] = "Frustum"
        for el in msh2.elements.values():
            element_parts[id(el)] = "Cylinder"
        merge_tol = 1e-7 * max(1.0, p["radius"], p["shell_height"], p["hopper_height"])
        _merge_duplicate_nodes_fast(model, tolerance=merge_tol)
    elif shape == "cylinder":
        p["num_elements"] = p["num_elements"] or None
        model.add_cylinder_mesh(definition.mesh_name, definition.mesh_size, **p, **common, axis=definition.axis, element_type="Quad")
        mesh = model.meshes[definition.mesh_name]
        if not mesh.is_generated:
            mesh.generate()
    elif shape == "frustum":
        model.add_frustrum_mesh(definition.mesh_name, definition.mesh_size, **p, **common, axis=definition.axis)
        mesh = model.meshes[definition.mesh_name]
        if not mesh.is_generated:
            mesh.generate()
    elif shape == "annulus":
        model.add_annulus_mesh(definition.mesh_name, definition.mesh_size, **p, **common, axis=definition.axis)
        mesh = model.meshes[definition.mesh_name]
        if not mesh.is_generated:
            mesh.generate()
    else:
        constructor = {
            "annulus_ring": AnnulusRingMesh,
            "annulus_transition": AnnulusTransRingMesh,
            "cylinder_ring": CylinderRingMesh,
        }[shape]
        mesh = constructor(**p, **common, model=model, axis=definition.axis)
        model.meshes[definition.mesh_name] = mesh

    if not model.quads or len(model.quads) > MAX_SHELL_ELEMENTS:
        raise ValueError(f"Generated shell count ({len(model.quads)}) is empty or exceeds {MAX_SHELL_ELEMENTS}.")

    # Translate after generation so CylinderMesh handles arbitrary 3D origins accurately.
    ox, oy, oz = definition.origin
    for node in model.nodes.values():
        node.X += ox
        node.Y += oy
        node.Z += oz

    # Preserve requested orthotropic modifiers on every element (CylinderMesh ignores them internally).
    for quad in model.quads.values():
        quad.kx_mod = definition.kx_mod
        quad.ky_mod = definition.ky_mod

    _renumber_model(model)
    shell_quality(model)

    part_fallback = SHELL_SHAPE_LABELS[shape]
    parts_list = [element_parts.get(id(q), part_fallback) for q in model.quads.values()]
    radial_rollers = _apply_ring_supports(model, definition)

    ax_idx = "XYZ".index(definition.axis)
    bounds = shell_axial_bounds(definition)
    gravity_vec = np.array([0.0, -mat.rho * definition.thickness * definition.self_weight_factor, 0.0], dtype=float)
    metrics = {}

    for quad in model.quads.values():
        area, centroid, T, nodal_area = _quad_metrics(quad)
        metrics[quad.name] = (area, centroid, T, nodal_area)
        vertex_mean_s = 0.25 * (
            getattr(quad.i_node, definition.axis)
            + getattr(quad.j_node, definition.axis)
            + getattr(quad.m_node, definition.axis)
            + getattr(quad.n_node, definition.axis)
        ) - definition.origin[ax_idx]
        local_z = T[2]
        for case, spec in definition.pressure_cases.items():
            p_val = _case_pressure_at_axial(spec, vertex_mean_s, bounds)
            if case == definition.self_weight_case:
                normal_sw = float(np.dot(gravity_vec, local_z))
                p_val += normal_sw
                tan_sw = gravity_vec - normal_sw * local_z
                for corner, weight_area in zip((quad.i_node, quad.j_node, quad.m_node, quad.n_node), nodal_area):
                    f_vec = tan_sw * float(weight_area)
                    for dname, fval in zip(("FX", "FY", "FZ"), f_vec):
                        if abs(fval) > 0.0:
                            model.add_node_load(corner.name, dname, float(fval), case)
            if p_val != 0.0:
                model.add_quad_surface_pressure(quad.name, p_val, case)

    for name, factors in definition.load_combinations.items():
        model.add_load_combo(name, dict(factors))

    model._pynitegui_shell_meta = {
        "parts": parts_list,
        "radial_rollers": radial_rollers,
        "metrics": metrics,
        "axial_bounds": bounds,
    }
    return model


def shell_geometry(model, definition):
    """Return (node_names, points_3d, cells, element_names, element_parts, normals)."""
    node_names = list(model.nodes)
    indices = {name: i for i, name in enumerate(node_names)}
    points_3d = np.array([(node.X, node.Y, node.Z) for node in model.nodes.values()], dtype=float)
    quads = list(model.quads.values())
    cells = np.array([[indices[nd.name] for nd in (q.i_node, q.j_node, q.m_node, q.n_node)] for q in quads], dtype=int)
    element_names = [q.name for q in quads]
    meta = getattr(model, "_pynitegui_shell_meta", None)
    if meta is not None and len(meta["parts"]) == len(quads):
        element_parts = list(meta["parts"])
        normals = np.array([meta["metrics"][q.name][2][2] for q in quads], dtype=float)
    else:
        fallback = SHELL_SHAPE_LABELS[definition.shape]
        element_parts = [fallback] * len(quads)
        normals = np.array([q.T()[2, :3] for q in quads], dtype=float)
    return node_names, points_3d, cells, element_names, element_parts, normals


def shell_signature(definition):
    data = definition.to_dict()
    data.pop("unit_system")
    return hashlib.sha256(json.dumps(data, sort_keys=True, allow_nan=False).encode()).hexdigest()


def _check_shell_rigid_body(model, definition):
    """Verify translational and physical bending boundary restraints remove all 6 rigid modes."""
    node_names = list(model.nodes)
    points = np.array([(n.X, n.Y, n.Z) for n in model.nodes.values()], dtype=float)
    origin = np.asarray(definition.origin, dtype=float)
    span = max(float(np.linalg.norm(np.ptp(points, axis=0))), 1.0)
    meta = getattr(model, "_pynitegui_shell_meta", {})
    radial_rollers = meta.get("radial_rollers", {})
    ax_idx = "XYZ".index(definition.axis)

    constraints = []
    for name in node_names:
        node = model.nodes[name]
        x, y, z = (np.array((node.X, node.Y, node.Z), dtype=float) - origin) / span
        trans_rows = (
            (1.0, 0.0, 0.0, 0.0, z, -y),
            (0.0, 1.0, 0.0, -z, 0.0, x),
            (0.0, 0.0, 1.0, y, -x, 0.0),
        )
        for i, dof in enumerate(("DX", "DY", "DZ")):
            if getattr(node, f"support_{dof}"):
                constraints.append(trans_rows[i])
        if name in radial_rollers:
            _, e_theta, e_s = radial_rollers[name]
            t_mat = np.array(trans_rows, dtype=float)
            constraints.append(e_s @ t_mat)
            constraints.append(e_theta @ t_mat)
        # Include clamped rotations only for non-flat shells or bending axes;
        # for flat annuli, normal rotation is drilling and never stabilizes in-plane spin.
        if definition.shape in ANNULAR_SHAPES:
            rot_axes = [i for i in range(3) if i != ax_idx]
        else:
            rot_axes = [0, 1, 2]
        for i in rot_axes:
            if getattr(node, "support_R" + "XYZ"[i]):
                row = [0.0] * 6
                row[3 + i] = 1.0
                constraints.append(tuple(row))

    if not constraints:
        raise ValueError("Unstable shell supports: define boundary restraints on at least one ring.")
    _, singular, _ = np.linalg.svd(np.asarray(constraints, dtype=float).reshape(-1, 6), full_matrices=False)
    rank = int(np.count_nonzero(singular > 1e-10))
    if rank < 6:
        raise ValueError("Unstable shell supports: boundary restraints allow rigid-body motion (weak drilling stiffness cannot substitute for supports).")


def _build_support_basis(model, radial_rollers):
    """Build sparse 6N x N_free orthonormal transformation basis and per-node reaction projectors."""
    rows, cols, vals = [], [], []
    col = 0
    projectors = {}  # node.name -> (3x3 trans projector or None, 3x3 rot mask)
    for node in model.nodes.values():
        base = node.ID * 6
        fixed_t = [node.support_DX, node.support_DY, node.support_DZ]
        if all(fixed_t):
            projectors[node.name] = (np.eye(3), np.array([node.support_RX, node.support_RY, node.support_RZ], dtype=bool))
        elif node.name in radial_rollers:
            e_r, e_theta, e_s = radial_rollers[node.name]
            # Check against any extra global translational restraints
            fixed_dirs = [np.eye(3)[i] for i, fx in enumerate(fixed_t) if fx]
            fixed_dirs.extend((e_s, e_theta))
            _, svals, vh = np.linalg.svd(np.asarray(fixed_dirs, dtype=float), full_matrices=True)
            zero = 50.0 * np.finfo(float).eps * max(len(fixed_dirs), 3)
            rank = int(np.count_nonzero(svals > zero))
            free_space = vh[rank:].T
            const_space = vh[:rank].T
            for k in range(free_space.shape[1]):
                vec = free_space[:, k]
                for i in range(3):
                    if abs(vec[i]) > 1e-15:
                        rows.append(base + i)
                        cols.append(col)
                        vals.append(float(vec[i]))
                col += 1
            proj = const_space @ const_space.T if rank > 0 else None
            projectors[node.name] = (proj, np.array([node.support_RX, node.support_RY, node.support_RZ], dtype=bool))
        else:
            proj = np.diag([1.0 if fx else 0.0 for fx in fixed_t]) if any(fixed_t) else None
            for i, fx in enumerate(fixed_t):
                if not fx:
                    rows.append(base + i)
                    cols.append(col)
                    vals.append(1.0)
                    col += 1
            projectors[node.name] = (proj, np.array([node.support_RX, node.support_RY, node.support_RZ], dtype=bool))

        for i, rx_sup in enumerate((node.support_RX, node.support_RY, node.support_RZ)):
            if not rx_sup:
                rows.append(base + 3 + i)
                cols.append(col)
                vals.append(1.0)
                col += 1

    n_total = 6 * len(model.nodes)
    basis = coo_matrix((vals, (rows, cols)), shape=(n_total, col)).tocsr()
    return basis, projectors


def _build_recovery_operator(quad):
    """Build (12, 24) moment and membrane global-D -> 4-corner operators using Quad3D matrices."""
    T = quad.T()
    quad._local_coords()
    Hb = quad.Hb()
    Cm = quad.Cm()

    # Moment operator on 12 bending local DOFs [2,4,3, 8,10,9, 14,16,15, 20,22,21] with rx signs inverted
    Bb_stack = np.vstack([Hb @ quad.B_b(xi, eta) for xi, eta in _GAUSS_POINTS])  # (12, 12)
    M_gp_local_b = np.kron(_CORNER_EXTRAP, np.eye(3)) @ Bb_stack  # (12, 12)
    T_b = T[[2, 4, 3, 8, 10, 9, 14, 16, 15, 20, 22, 21], :].copy()
    T_b[[2, 5, 8, 11], :] *= -1.0  # matches Quad3D.moment() rx sign correction (indices 3,9,15,21)
    mom_op = M_gp_local_b @ T_b  # (12, 24)

    # Membrane operator on 8 membrane local DOFs [0,1, 6,7, 12,13, 18,19]
    Bm_stack = np.vstack([Cm @ quad.B_m(xi, eta) for xi, eta in _GAUSS_POINTS])  # (12, 8)
    S_gp_local_m = np.kron(_CORNER_EXTRAP, np.eye(3)) @ Bm_stack  # (12, 8)
    T_m = T[[0, 1, 6, 7, 12, 13, 18, 19], :]
    mem_op = S_gp_local_m @ T_m  # (12, 24)
    return mom_op, mem_op


def _element_unit_fer(quad):
    """Return global 24-vector fixed-end reaction for unit pressure p=+1.0, matching Quad3D.FER()."""
    quad._local_coords()
    T = quad.T()
    Hw = lambda xi, eta: 0.25 * np.array([[
        (1.0 - xi) * (1.0 - eta), 0.0, 0.0,
        (1.0 + xi) * (1.0 - eta), 0.0, 0.0,
        (1.0 + xi) * (1.0 + eta), 0.0, 0.0,
        (1.0 - xi) * (1.0 + eta), 0.0, 0.0,
    ]])
    fer_12 = np.zeros((12, 1), dtype=float)
    for xi, eta in _GAUSS_POINTS:
        fer_12 += Hw(xi, eta).T * (-1.0) * float(np.linalg.det(quad.J(xi, eta)))
    fer_24 = np.zeros((24, 1), dtype=float)
    for i in range(12):
        m = 2 * i + 2 if i in (0, 3, 6, 9) else (2 * i + 1 if i in (1, 4, 7, 10) else 2 * i)
        fer_24[m, 0] = fer_12[i, 0]
    return (T.T @ fer_24).ravel()


def _solve_shell(model, definition, phase):
    """Assemble and solve the curved shell cleanly with cached stiffness, sparse LU, and unified supports."""
    _check_shell_rigid_body(model, definition)
    Analysis._prepare_model(model)
    meta = model._pynitegui_shell_meta
    radial_rollers = meta["radial_rollers"]

    quads = list(model.quads.values())
    n_quads = len(quads)
    mom_ops = np.empty((n_quads, 12, 24), dtype=float)
    mem_ops = np.empty((n_quads, 12, 24), dtype=float)
    unit_fers = np.empty((n_quads, 24), dtype=float)
    elem_dofs = np.empty((n_quads, 24), dtype=int)

    # Assemble global K directly in COO format while caching ke/T/Ke and building recovery ops.
    tri_rows = np.empty((n_quads, 24, 24), dtype=int)
    tri_cols = np.empty((n_quads, 24, 24), dtype=int)
    tri_vals = np.empty((n_quads, 24, 24), dtype=float)

    for e_idx, quad in enumerate(quads):
        k_loc = quad.ke()
        T = quad.T()
        k_glob = T.T @ k_loc @ T
        quad.ke = lambda k_loc=k_loc: k_loc
        quad.T = lambda T=T: T
        quad.Ke = lambda k_glob=k_glob: k_glob
        mom_ops[e_idx], mem_ops[e_idx] = _build_recovery_operator(quad)
        unit_fers[e_idx] = _element_unit_fer(quad)
        dofs = []
        for nd in (quad.i_node, quad.j_node, quad.m_node, quad.n_node):
            base = nd.ID * 6
            dofs.extend(range(base, base + 6))
        elem_dofs[e_idx] = dofs
        grid_r, grid_c = np.meshgrid(dofs, dofs, indexing="ij")
        tri_rows[e_idx] = grid_r
        tri_cols[e_idx] = grid_c
        tri_vals[e_idx] = k_glob

    n_dof = 6 * len(model.nodes)
    K_full = coo_matrix((tri_vals.ravel(), (tri_rows.ravel(), tri_cols.ravel())), shape=(n_dof, n_dof)).tocsr()
    if not np.isfinite(K_full.data).all():
        raise ValueError("Shell stiffness matrix contains nonfinite entries.")

    basis, projectors = _build_support_basis(model, radial_rollers)
    K_red = (basis.T @ K_full @ basis).tocsr()
    if K_red.shape[0] > 0:
        diag = K_red.diagonal()
        if not np.isfinite(diag).all() or np.any(diag <= 0.0):
            raise ValueError("Unstable shell supports: singular or nonpositive stiffness diagonal.")
        lu = splu(K_red.tocsc())
    else:
        lu = None

    # Precompute per-case nodal load P_case and fixed-end reaction FER_case vectors.
    dof_map = {"FX": 0, "FY": 1, "FZ": 2, "MX": 3, "MY": 4, "MZ": 5}
    case_P = {case: np.zeros(n_dof, dtype=float) for case in definition.load_cases}
    case_FER = {case: np.zeros(n_dof, dtype=float) for case in definition.load_cases}

    for node in model.nodes.values():
        base = node.ID * 6
        for direction, mag, case in node.NodeLoads:
            if case in case_P:
                case_P[case][base + dof_map[direction]] += float(mag)

    for e_idx, quad in enumerate(quads):
        dofs = elem_dofs[e_idx]
        u_fer = unit_fers[e_idx]
        for p_val, case in quad.pressures:
            if case in case_FER and p_val != 0.0:
                case_FER[case][dofs] += float(p_val) * u_fer

    # Solve each unique combination factor tuple once.
    solved_by_factors = {}
    combo_results = {}
    nodes_list = list(model.nodes.values())
    for combo_name, factors in definition.load_combinations.items():
        factor_key = tuple(sorted((c, float(v)) for c, v in factors.items() if v != 0.0))
        if factor_key in solved_by_factors:
            prev = solved_by_factors[factor_key]
            model._D[combo_name] = model._D[prev].copy()
            for node in nodes_list:
                for key in ("DX", "DY", "DZ", "RX", "RY", "RZ", "RxnFX", "RxnFY", "RxnFZ", "RxnMX", "RxnMY", "RxnMZ"):
                    getattr(node, key)[combo_name] = getattr(node, key)[prev]
            combo_results[combo_name] = combo_results[prev]
            continue

        phase(f"Solving curved shell combination {combo_name}")
        P_tot = np.zeros(n_dof, dtype=float)
        FER_tot = np.zeros(n_dof, dtype=float)
        for case, factor in factor_key:
            P_tot += factor * case_P[case]
            FER_tot += factor * case_FER[case]

        if lu is not None:
            rhs_red = basis.T @ (P_tot - FER_tot)
            try:
                u_red = lu.solve(rhs_red)
            except RuntimeError as error:
                raise ValueError(f"Unstable shell supports in {combo_name}: singular stiffness matrix.") from error
            D_full = (basis @ u_red).reshape(n_dof, 1)
        else:
            D_full = np.zeros((n_dof, 1), dtype=float)

        if not np.isfinite(D_full).all():
            raise ValueError(f"Shell solve returned nonfinite displacements in {combo_name}.")

        model._D[combo_name] = D_full
        R_raw = (K_full @ D_full.ravel() + FER_tot - P_tot)

        for node in nodes_list:
            base = node.ID * 6
            for idx, key in enumerate(("DX", "DY", "DZ", "RX", "RY", "RZ")):
                getattr(node, key)[combo_name] = float(D_full[base + idx, 0])
            proj, rot_mask = projectors[node.name]
            r_trans = (proj @ R_raw[base:base + 3]) if proj is not None else np.zeros(3, dtype=float)
            for idx, rkey in enumerate(("RxnFX", "RxnFY", "RxnFZ")):
                getattr(node, rkey)[combo_name] = float(r_trans[idx])
            for idx, rkey in enumerate(("RxnMX", "RxnMY", "RxnMZ")):
                getattr(node, rkey)[combo_name] = float(R_raw[base + 3 + idx]) if rot_mask[idx] else 0.0

        # Batched element corner moment & membrane recovery
        D_elem = D_full.ravel()[elem_dofs]  # (E, 24)
        mom_corners = np.einsum("eij,ej->ei", mom_ops, D_elem).reshape(n_quads, 4, 3)
        mem_corners = np.einsum("eij,ej->ei", mem_ops, D_elem).reshape(n_quads, 4, 3)
        combo_results[combo_name] = (mom_corners, mem_corners)
        solved_by_factors[factor_key] = combo_name

    return combo_results


def shell_equilibrium(model, definition, combination, *, element_pressures=None):
    """Independent 6-component global force/moment equilibrium check about definition.origin."""
    factors = definition.load_combinations[combination]
    origin = np.asarray(definition.origin, dtype=float)
    ax_idx = "XYZ".index(definition.axis)
    meta = getattr(model, "_pynitegui_shell_meta", None)
    bounds = meta["axial_bounds"] if meta is not None else shell_axial_bounds(definition)

    applied_F = [[] for _ in range(3)]
    applied_M = [[] for _ in range(3)]

    def add_vec(target_f, target_m, f_vec, arm, c_vec=None):
        m_vec = np.cross(arm, f_vec) if c_vec is None else (c_vec + np.cross(arm, f_vec))
        for idx in range(3):
            if not math.isfinite(f_vec[idx]) or not math.isfinite(m_vec[idx]):
                raise ValueError("Equilibrium requires finite loads and reactions.")
            target_f[idx].append(float(f_vec[idx]))
            target_m[idx].append(float(m_vec[idx]))

    gravity_unit = np.array(
        [0.0, -definition.material.rho * definition.thickness * definition.self_weight_factor, 0.0],
        dtype=float,
    )
    sw_factor = float(factors.get(definition.self_weight_case, 0.0)) if definition.self_weight_case is not None else 0.0

    quads = list(model.quads.values())
    if element_pressures is not None and len(element_pressures) != len(quads):
        raise ValueError("element_pressures length must match model quad count.")

    resolved_pressures = np.empty(len(quads), dtype=float)
    for idx, quad in enumerate(quads):
        if meta is not None and quad.name in meta["metrics"]:
            area, centroid, T, _ = meta["metrics"][quad.name]
        else:
            area, centroid, T, _ = _quad_metrics(quad)
        arm = centroid - origin
        local_z = T[2]
        if element_pressures is not None:
            p_pressure = float(element_pressures[idx])
        else:
            vertex_mean_s = 0.25 * (
                getattr(quad.i_node, definition.axis)
                + getattr(quad.j_node, definition.axis)
                + getattr(quad.m_node, definition.axis)
                + getattr(quad.n_node, definition.axis)
            ) - origin[ax_idx]
            p_pressure = 0.0
            for case, factor in factors.items():
                if factor:
                    p_pressure += float(factor) * _case_pressure_at_axial(definition.pressure_cases[case], vertex_mean_s, bounds)
        sw_normal = float(np.dot(gravity_unit * sw_factor, local_z)) if sw_factor else 0.0
        resolved_pressures[idx] = p_pressure + sw_normal
        if p_pressure != 0.0:
            add_vec(applied_F, applied_M, p_pressure * area * local_z, arm)
        if sw_factor:
            add_vec(applied_F, applied_M, gravity_unit * (sw_factor * area), arm)

    rxn_F = [[] for _ in range(3)]
    rxn_M = [[] for _ in range(3)]
    for node in model.nodes.values():
        arm = np.array([node.X, node.Y, node.Z], dtype=float) - origin
        rf = np.array([node.RxnFX[combination], node.RxnFY[combination], node.RxnFZ[combination]], dtype=float)
        rm = np.array([node.RxnMX[combination], node.RxnMY[combination], node.RxnMZ[combination]], dtype=float)
        add_vec(rxn_F, rxn_M, rf, arm, c_vec=rm)

    rows = []
    applied_total = np.zeros(6, dtype=float)
    rxn_total = np.zeros(6, dtype=float)
    for index, component in enumerate(("FX", "FY", "FZ", "MX", "MY", "MZ")):
        a_list = applied_F[index] if index < 3 else applied_M[index - 3]
        r_list = rxn_F[index] if index < 3 else rxn_M[index - 3]
        app_sum = math.fsum(a_list)
        rxn_sum = math.fsum(r_list)
        residual = math.fsum((app_sum, rxn_sum))
        scale = math.fsum(abs(v) for v in (*a_list, *r_list))
        tolerance = (FORCE_TOLERANCE if index < 3 else MOMENT_TOLERANCE) + RELATIVE_TOLERANCE * scale
        if not all(math.isfinite(v) for v in (app_sum, rxn_sum, residual, tolerance)) or abs(residual) > tolerance:
            raise ValueError(
                f"Shell equilibrium failed for {combination}: {component} residual {residual:.6g} "
                f"(limit {tolerance:.6g}), canonical kip/in units."
            )
        applied_total[index] = app_sum
        rxn_total[index] = rxn_sum
        rows.append(dict(component=component, applied=app_sum, reaction=rxn_sum, residual=residual, tolerance=tolerance))

    return resolved_pressures, applied_total[:3], rxn_total[:3], rows


def select_shell_combination(result, combination):
    if combination not in result["solutions"]:
        raise ValueError("Unknown solved shell combination.")
    return {**result, **result["solutions"][combination], "combination": combination}


def analyze_shell(definition, progress=None):
    """Build, solve, verify 6-component equilibrium, and pack an immutable shell snapshot."""
    phase = progress or (lambda message: None)
    phase("Generating curved shell mesh")
    model = build_shell(definition)
    node_names, points, cells, element_names, element_parts, normals = shell_geometry(model, definition)
    meta = model._pynitegui_shell_meta
    quads = list(model.quads.values())
    element_axes = np.array([meta["metrics"][q.name][2] for q in quads], dtype=float)
    element_centres = np.array([meta["metrics"][q.name][1] for q in quads], dtype=float)
    axial_bounds = meta["axial_bounds"]

    phase(f"Solving {len(element_names)} shell elements across {len(definition.load_combinations)} combination(s)")
    combo_recovery = _solve_shell(model, definition, phase)

    origin = np.asarray(definition.origin, dtype=float)
    ax_idx = "XYZ".index(definition.axis)
    rel_pts = points - origin
    perp_pts = rel_pts.copy()
    perp_pts[:, ax_idx] = 0.0
    radii = np.linalg.norm(perp_pts, axis=1)
    r_units = np.zeros_like(perp_pts)
    mask_r = radii > 1e-12
    r_units[mask_r] = perp_pts[mask_r] / radii[mask_r, None]

    solutions = {}
    for combination, factors in definition.load_combinations.items():
        phase(f"Checking equilibrium and packing {combination}")
        displacements = np.array(
            [[model.nodes[name].DX[combination], model.nodes[name].DY[combination], model.nodes[name].DZ[combination]]
             for name in node_names],
            dtype=float,
        )
        rotations = np.array(
            [[model.nodes[name].RX[combination], model.nodes[name].RY[combination], model.nodes[name].RZ[combination]]
             for name in node_names],
            dtype=float,
        )
        reactions = np.array(
            [[
                model.nodes[name].RxnFX[combination],
                model.nodes[name].RxnFY[combination],
                model.nodes[name].RxnFZ[combination],
                model.nodes[name].RxnMX[combination],
                model.nodes[name].RxnMY[combination],
                model.nodes[name].RxnMZ[combination],
            ] for name in node_names],
            dtype=float,
        )
        displacement_mag = np.linalg.norm(displacements, axis=1)
        radial_displacement = np.einsum("ni,ni->n", displacements, r_units)
        axial_displacement = displacements[:, ax_idx]
        radial_reaction_sum = float(np.sum(np.einsum("ni,ni->n", reactions[:, :3], r_units)))

        moment_inspection, membrane_inspection = combo_recovery[combination]
        moments = moment_inspection.mean(axis=1)
        membrane = membrane_inspection.mean(axis=1)
        for arr in (displacements, rotations, reactions, moments, membrane, moment_inspection, membrane_inspection):
            if not np.isfinite(arr).all():
                raise ValueError(f"Shell analysis returned nonfinite results for {combination}.")

        element_pressures, applied_force, reaction_sum, equilibrium = shell_equilibrium(model, definition, combination)
        solutions[combination] = dict(
            displacements=displacements,
            rotations=rotations,
            displacement_mag=displacement_mag,
            radial_displacement=radial_displacement,
            axial_displacement=axial_displacement,
            reactions=reactions,
            radial_reaction_sum=radial_reaction_sum,
            moments=moments,
            membrane=membrane,
            shears=None,
            moment_inspection=moment_inspection,
            membrane_inspection=membrane_inspection,
            element_pressures=element_pressures,
            applied_force=applied_force,
            reaction_sum=reaction_sum,
            equilibrium=equilibrium,
            factors=dict(factors),
        )

    result = {
        "node_names": node_names,
        "points": points,
        "cells": cells,
        "element_names": element_names,
        "element_parts": element_parts,
        "normals": normals,
        "element_axes": element_axes,
        "element_centres": element_centres,
        "axial_bounds": axial_bounds,
        "solutions": solutions,
        "snapshot_id": uuid.uuid4().hex[:12],
        "analyzed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model_signature": shell_signature(definition),
        "definition": definition.to_dict(),
        "shear_limitation": QUAD_SHEAR_LIMITATION,
    }
    return select_shell_combination(result, "Shell")


def shell_analysis_child(connection, definition):
    """Multiprocessing child entry point compatible with AnalysisWorker / execute_analysis."""
    import contextlib
    import io

    try:
        with contextlib.redirect_stdout(io.StringIO()):
            result = analyze_shell(definition, lambda message: connection.send(("progress", message)))
        connection.send(("finished", result, ""))
    except Exception as error:
        with contextlib.suppress(BrokenPipeError, EOFError, OSError):
            connection.send(("finished", None, str(error)))
    finally:
        connection.close()
