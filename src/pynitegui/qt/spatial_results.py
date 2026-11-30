"""Unit-aware spatial result sampling shared by viewport, detail, and exports."""
import math
from collections import OrderedDict
import numpy as np
from Pynite import FEModel3D

from .spatial_model import DOFS, FORCES
from .support_axes import support_normal
from .support_movements import movement_summary


QUANTITIES = ("axial", "shear_y", "shear_z", "torque", "moment_y", "moment_z", "dy", "dz")
LABELS = ("N", "Vy", "Vz", "T", "My", "Mz", "dy", "dz")
UNITS = ("force", "force", "force", "moment", "moment", "moment", "length", "length")
DIAGRAM_AXES = (1, 1, 2, 1, 2, 1)
MOMENT_KINDS = ("moment", "torque", "moment_y", "moment_z")
# Canonical kip / kip-in. Solver round-off on a true-zero component (for
# example torsion of a centroidally loaded member) must not be amplified into a
# full-height diagram or a saturated colour map.
ABSOLUTE_NOISE = 1e-9
RELATIVE_NOISE = 1e-9


def noise_floor(kind, force_peak, moment_peak, extent):
    """Largest magnitude of one diagram component still treated as numerical zero.

    The floor is relative to the largest sampled force/moment of the same
    snapshot, converted through the model extent, so genuinely small loads in a
    lightly loaded model remain visible.
    """
    extent = max(float(extent), 1.)
    scale = (max(moment_peak, force_peak * extent) if kind in MOMENT_KINDS else
             max(force_peak, moment_peak / extent))
    return max(ABSOLUTE_NOISE, RELATIVE_NOISE * scale)


def sample_noise_floor(kind, samples, extent):
    """Noise floor from canonical spatial sample arrays (N, Vy, Vz, T, My, Mz, ...)."""
    samples = [sample for sample in samples if len(sample)]
    forces = max((float(np.abs(sample[:, :3]).max()) for sample in samples), default=0.)
    moments = max((float(np.abs(sample[:, 3:6]).max()) for sample in samples), default=0.)
    return noise_floor(kind, forces, moments, extent)


def break_tolerance(length):
    """Stations closer than this are one physical boundary (PyNite resolves 1e-10)."""
    return max(length * 1e-8, 1e-8)


def merge_breaks(stations, length):
    """Sorted member boundaries with near-coincident interior stations merged.

    Without merging, two loads 1e-12 apart leave a sub-ULP segment, so the
    one-sided probe offset collapses onto the boundary and misses a load jump.
    """
    tolerance = break_tolerance(length)
    interior = []
    for station in sorted(stations):
        if tolerance < station < length - tolerance and (not interior or station - interior[-1] > tolerance):
            interior.append(station)
    return [0., *interior, length]


def probe_epsilon(gap, length):
    """One-sided query offset, kept inside the adjacent segment yet resolvable."""
    return min(gap / 4, max(length * 1e-8, 1e-8))


def diagram_metadata(project, result, kind, scale, samples):
    """Scale one result component consistently across all members, in model units."""
    if result is None or kind not in QUANTITIES[:6] or not samples:
        return None
    index = QUANTITIES.index(kind)
    values = np.concatenate([sample[:, index] for sample in samples])
    low, high = float(values.min()), float(values.max())
    peak = max(abs(low), abs(high))
    extent = max(max(n.coords[i] for n in project.nodes.values()) - min(n.coords[i] for n in project.nodes.values())
                 for i in range(3))
    if peak <= sample_noise_floor(kind, samples, max(extent, project.grid)):
        peak = 0.
    quantity = UNITS[index]
    return {"kind": kind, "label": LABELS[index], "axis": DIAGRAM_AXES[index],
            "factor": .15 * max(extent, project.grid) * scale / peak if peak else 0.,
            "unit": getattr(project.units, quantity), "displayFactor": project.units.to_display(1., quantity),
            "minimum": project.units.to_display(low, quantity), "maximum": project.units.to_display(high, quantity),
            "combination": result.combination,
            "color": "axial" if index in (0, 3) else "shear" if index in (1, 2) else "moment"}


def member_axes(project, name, result=None):
    if result is not None:
        return result.solver.members[name].T()[:3, :3]
    member = project.members[name]
    model = FEModel3D()
    material, section = project.materials[member.material], project.sections[member.section]
    model.add_material(material.name, material.E, material.G, material.nu, material.rho)
    model.add_section(section.name, section.A, section.Iy, section.Iz, section.J)
    for node in (member.start, member.end):
        model.add_node(node, *project.nodes[node].coords)
    model.add_member(name, member.start, member.end, member.material, member.section, rotation=member.roll)
    return model.members[name].T()[:3, :3]


def member_values(result, name, distance):
    member, combo = result.solver.members[name], result.combination
    if getattr(member, "_pynitegui_truss", False):
        local = truss_motion(result, name, distance)
        return (member.axial(distance, combo), 0., 0., 0., 0., 0., local[1], local[2])
    return (member.axial(distance, combo), member.shear("Fy", distance, combo), member.shear("Fz", distance, combo),
            member.torque(distance, combo), member.moment("My", distance, combo), member.moment("Mz", distance, combo),
            member.deflection("dy", distance, combo), member.deflection("dz", distance, combo))


def member_end_translations(result, name):
    """Recovered member-side local translations, separate from the joint motion."""
    parts = list(result.solver.members[name].sub_members.values())
    return (parts[0].d(result.combination)[:3, 0], parts[-1].d(result.combination)[6:9, 0])


def released_translation_table(project, result):
    headers = ["Member", "End", "Releases (local)", *(f"{dof} ({project.units.length})" for dof in DOFS[:3])]
    rows = []
    for name, member in project.members.items():
        if member.kind != "frame" or not any(any(flags[:3]) for flags in member.spatial_releases):
            continue
        for end, labels, values in zip(("Start", "End"), member.release_labels, member_end_translations(result, name)):
            rows.append([name, end, labels, *(project.units.to_display(float(value), "length") for value in values)])
    return headers, rows


def truss_motion(result, name, distance):
    member = result.solver.members[name]
    a, b = (np.array(result.displacements[node.name][:3]) for node in (member.i_node, member.j_node))
    # Linear axial elements carry joint translations, not a bending curve.
    return (a + distance / member.L() * (b - a)) @ member.T()[:3, :3].T


def member_breaks(project, name, result=None):
    definition = project.members[name]
    length = math.dist(project.nodes[definition.start].coords, project.nodes[definition.end].coords)
    breaks = []
    for load in project.loads.values():
        if load.target == name:
            breaks.append(load.position * length)
            if load.kind == "distributed":
                breaks.append(load.end_position * length)
    if result is not None:
        solver = result.solver.members[name]
        origin = (solver.i_node.X, solver.i_node.Y, solver.i_node.Z)
        for sub in solver.sub_members.values():
            for node in (sub.i_node, sub.j_node):
                breaks.append(math.dist(origin, (node.X, node.Y, node.Z)))
    return length, merge_breaks(breaks, length)


def inspect_member(project, result, name, distance, side="right"):
    """Query the solver on the requested side of an interior load boundary."""
    from .analysis import model_signature
    if result.model_signature != model_signature(project):
        raise ValueError("The model does not match this analyzed snapshot.")
    length, boundaries = member_breaks(project, name, result)
    if isinstance(distance, bool) or not math.isfinite(distance) or not 0 <= distance <= length:
        raise ValueError("Inspection distance must be within the member.")
    if side not in ("left", "right"):
        raise ValueError("Unknown inspection side.")
    query = distance
    for index, boundary in enumerate(boundaries[1:-1], 1):
        if abs(distance - boundary) <= break_tolerance(length):
            gap = min(boundary - boundaries[index - 1], boundaries[index + 1] - boundary)
            epsilon = probe_epsilon(gap, length)
            query = boundary + (epsilon if side == "right" else -epsilon)
            break
    return member_values(result, name, query)


def member_extrema(result, name, prefix):
    member, combo = result.solver.members[name], result.combination
    if getattr(member, "_pynitegui_truss", False):
        ends = [truss_motion(result, name, x) for x in (0., member.L())]
        bound = min if prefix == "min" else max
        return (getattr(member, prefix + "_axial")(combo), 0., 0., 0., 0., 0.,
                *(bound(end[index] for end in ends) for index in (1, 2)))
    return (getattr(member, prefix + "_axial")(combo),
            *(getattr(member, prefix + "_shear")(axis, combo) for axis in ("Fy", "Fz")),
            getattr(member, prefix + "_torque")(combo),
            *(getattr(member, prefix + "_moment")(axis, combo) for axis in ("My", "Mz")),
            *(getattr(member, prefix + "_deflection")(axis, combo) for axis in ("dy", "dz")))


class SampleCache:
    """Bounded, solver-owned canonical samples; never persisted with solver jobs."""
    def __init__(self, limit=32 * 1024 * 1024):
        self.limit = limit
        self.bytes = 0
        self.entries = OrderedDict()

    def get(self, key):
        value = self.entries.get(key)
        if value is not None:
            self.entries.move_to_end(key)
        return value

    def put(self, key, value):
        for array in value:
            array.setflags(write=False)
        size = sum(array.nbytes for array in value)
        old = self.entries.pop(key, None)
        if old is not None:
            self.bytes -= sum(array.nbytes for array in old)
        if size > self.limit:
            return
        while self.entries and self.bytes + size > self.limit:
            _, old = self.entries.popitem(last=False)
            self.bytes -= sum(array.nbytes for array in old)
        self.entries[key] = value
        self.bytes += size

    def __getstate__(self):
        return {"limit": self.limit}

    def __setstate__(self, state):
        self.__init__(state["limit"])


def sampled_member(project, result, name):
    """Reuse immutable samples across viewport/detail/report and combo views."""
    length, boundaries = member_breaks(project, name, result)
    member = project.members[name]
    cache = getattr(result.solver, "_pynitegui_samples", None)
    if cache is None:
        cache = result.solver._pynitegui_samples = SampleCache()
    key = (result.snapshot_id, result.model_signature, result.combination, name, member.kind, member.roll,
           project.nodes[member.start].coords, project.nodes[member.end].coords, tuple(boundaries))
    value = cache.get(key)
    if value is None:
        value = _sample_member(project, result, name, length, boundaries)
        cache.put(key, value)
    return value


def _sample_member(project, result, name, length, boundaries):
    points, queries = [], []
    for left, right in zip(boundaries, boundaries[1:]):
        xs = np.linspace(left, right, max(3, math.ceil(60 * (right - left) / length) + 1))
        q = xs.copy()
        epsilon = probe_epsilon(right - left, length)
        if left:
            q[0] += epsilon
        if right < length:
            q[-1] -= epsilon
        points.extend(xs)
        queries.extend(q)
    values = np.array([member_values(result, name, x) for x in queries])
    solver = result.solver.members[name]
    local = (np.array([truss_motion(result, name, x) for x in queries]) if project.members[name].kind == "truss" else
             np.array([[solver.deflection(axis, x, result.combination) for axis in ("dx", "dy", "dz")] for x in queries]))
    return np.array(points), values, local @ solver.T()[:3, :3]


def result_table(project, result, kind):
    units = project.units
    if kind == "nodes":
        headers = ["Node", *(f"{dof} ({units.length if i < 3 else 'rad'})" for i, dof in enumerate(DOFS)),
                   *(f"{force} ({units.force if i < 3 else units.moment})" for i, force in enumerate(FORCES))]
        quantities = ("length",) * 3 + ("rotation",) * 3 + ("force",) * 3 + ("moment",) * 3
        return headers, [[name, *("n/a" if value is None else units.to_display(value, quantity) for value, quantity in
                                 zip((*displacement, *result.reactions[name]), quantities))] for name, displacement in result.displacements.items()]
    if kind != "members":
        raise ValueError("Unknown spatial export type.")
    headers = ["Member", "Station", f"x ({units.length})", *(f"{label} ({getattr(units, quantity)})" for label, quantity in zip(LABELS, UNITS))]
    rows = []
    for name, member in result.solver.members.items():
        for label, x in (("Start", 0.), ("End", member.L())):
            rows.append([name, label, units.to_display(x, "length"), *(units.to_display(value, quantity)
                         for value, quantity in zip(member_values(result, name, x), UNITS))])
        for label, prefix in (("Minimum", "min"), ("Maximum", "max")):
            values = member_extrema(result, name, prefix)
            rows.append([name, label, "", *(units.to_display(value, quantity) for value, quantity in zip(values, UNITS))])
    return headers, rows


def definition_tables(project):
    from .reports import model_definition_tables
    from .model import Project
    from .unilateral import MEMBER_BEHAVIORS, spring_mode_text
    metadata = Project(joint_springs=project.joint_springs,materials=project.materials, default_material=project.default_material, sections=project.sections,
                       default_section=project.default_section, unit_system=project.unit_system,
                       load_cases=project.load_cases, default_load_case=project.default_load_case, combinations=project.combinations)
    shared = model_definition_tables(metadata)
    units = project.units
    nodes = (["Node", *(f"{axis} ({units.length})" for axis in ("X", "Y", "Z")), "Support", "Rigid DOFs", "Springs", "Inclined normal (global XYZ)", "Imposed motion (all combinations)", "One-way spring action"],
             [[node.name, *(units.to_display(value, "length") for value in node.coords), node.support,
               ", ".join(dof for dof, fixed in zip(DOFS, node.restraints) if fixed) or "None",
               "; ".join(f"{dof}: {units.to_display(k, 'stiffness' if i < 3 else 'rotational_stiffness'):.6g} {units.stiffness if i < 3 else units.rotational_stiffness}"
                         for i, (dof, k) in enumerate(zip(DOFS, node.springs)) if k) or "None",
               (f"az {node.support_angle:g}, el {node.support_elevation:g} deg; "+", ".join(f"{v:.8g}" for v in support_normal(node))) if node.support == "inclined" else "None", movement_summary(node, units), spring_mode_text(node) or 'Bilateral'] for node in project.nodes.values()])
    members = (["Member", "Start", "End", "Material", "Section", "Roll (deg)", "Type", "Start releases (local)", "End releases (local)", "Axial behaviour"],
               [[member.name, member.start, member.end, member.material, member.section, member.roll, member.kind, *member.release_labels, MEMBER_BEHAVIORS[member.behavior]] for member in project.members.values()])
    def loads(definitions):
        rows = []
        for load in definitions:
            quantity = "intensity" if load.kind == "distributed" else "moment" if load.is_moment else "force"
            rows.append([load.name, load.target, load.case, load.kind, load.direction, units.to_display(load.magnitude, quantity),
                         getattr(units, quantity), load.position if load.target in project.members else "",
                         units.to_display(load.end_magnitude, "intensity") if load.kind == "distributed" else "",
                         load.end_position if load.kind == "distributed" else "",
                         load.angle if load.direction == "Angle" else "", load.elevation if load.direction == "Angle" else ""])
        return rows
    headers = ["Load", "Target", "Case", "Type", "Direction", "Magnitude / start", "Units", "Start fraction", f"End ({units.intensity})", "End fraction", "Azimuth (deg)", "Elevation (deg)"]
    surfaces = (["Surface", "State", "Type / plane", "Positive pressure", "Thickness ("+units.length+")", "Case", "Normal pressure ("+units.pressure+")"],
                [[name, "Coupled (experimental)" if project.surface_analysis_enabled else "Geometry only", mesh.element_type+" / "+mesh.plane,
                  {"XY": "+Z", "XZ": "-Y", "YZ": "-X"}[mesh.plane] if mesh.generator == "rectangle" else "Element-local",
                  units.to_display(mesh.thickness, "length"), case, units.to_display(value, "pressure")]
                 for name, mesh in project.surfaces.items()
                 for case, value in (project.surface_pressures.get(name) or {"None": 0.}).items()])
    details = []
    for name, mesh in project.surfaces.items():
        values = [("Generator", mesh.generator, ""), ("Plane / axis", mesh.plane+" / "+mesh.axis, ""),
                  ("Origin", ", ".join(f"{units.to_display(value, 'length'):.8g}" for value in mesh.origin), units.length),
                  ("Target size", units.to_display(mesh.mesh_size, "length"), units.length),
                  ("Elastic modulus", units.to_display(mesh.material.E, "stress"), units.stress),
                  ("Poisson ratio", mesh.material.nu, ""),
                  ("Weight density", units.to_display(mesh.material.rho, "density"), units.density),
                  ("kx / ky modifiers", f"{mesh.kx_mod:g} / {mesh.ky_mod:g}", "")]
        values.extend((key, value if key.startswith("num_") else units.to_display(value, "length"),
                       "" if key.startswith("num_") else units.length) for key, value in mesh.parameters.items())
        details.extend([name, *row] for row in values)
    surface_tables = [("Surface Meshes and Normal Pressures", *surfaces),
                      ("Surface Edge Supports (Global DOFs)", ["Surface", "Outer edge", "Rigid restraints"],
                       [[name, edge, ", ".join(dofs)] for name, edges in project.surface_supports.items() for edge, dofs in edges.items()]),
                      ("Surface Geometry and Material", ["Surface", "Property", "Value", "Units"], details)] if project.surfaces else []
    return [("Nodes and Supports (3D)", *nodes), ("Members and Assignments (3D)", *members), *shared[2:4],
            *[row for row in shared if row[0]=="Joint Springs"], *surface_tables,
            ("Manual Loads (Unfactored)", headers, loads(project.loads.values())),
            ("Generated Self-Weight (Unfactored)", headers, loads(project.self_weight_loads())), shared[-1]]
