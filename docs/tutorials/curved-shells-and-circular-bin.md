# Tutorial: Curved Shell Analysis & Official Circular Bin with Conical Hopper

This tutorial walks through Brecon's standalone curved-shell analysis workspace
(**Tools > Curved Shell Analysis (Experimental)…** / `ShellWorkspace`), covering:

1. **Opening and solving `Official PyNite - Circular Bin with Conical Hopper`**
   (`official_circular_bin`, adaptation `#18/20`), inspecting 3D contours, 2D
   meridional elevation profiles, natural-coordinate probes, and CSV exports.
2. **Verifying thin-shell membrane theory** on `Curved Shell - Pressurized Barlow
   Cylinder` (`shell_barlow_cylinder`) with frictionless `Radial roller` ring
   supports.
3. **Verifying axisymmetric plate bending** on `Curved Shell - Clamped Annular
   Plate` (`shell_annular_plate`) against the closed-form Roark/Timoshenko
   deflection solution.
4. **Transferring custom curved meshes** from **Tools > Surface Meshing
   (Experimental)** via **Analyze curved shell**, combining `linear_axial`
   pressure with vertical `-Y` self-weight, saving `.pyniteshell` v1 files, and
   reviewing engineering scope limits.

---

## 1. Open and Solve the Official Circular Bin with Conical Hopper

1. Choose **File > Examples > Curved Shells (Experimental) > Official PyNite -
   Circular Bin with Conical Hopper** (or search `Circular Bin` in **File > Browse
   Examples**).
   - Opening a curved-shell example launches the separate `ShellWorkspace` dialog
     without modifying or discarding your active frame project.
2. Review the geometry, material, support, and loading controls:
   - **Shape:** `Circular bin with conical hopper` (`bin_hopper`), revolution
     axis `Y`.
   - **Dimensions:** cylinder radius `90 in` (`7.5 ft`), hopper outlet radius
     `18 in` (`1.5 ft`), shell height `240 in` (`20 ft`), hopper height `120 in`
     (`10 ft`), wall thickness `0.25 in`.
   - **Material:** isotropic elastic steel (`E = 29,000 ksi`, `nu = 0.3`,
     `rho = 490 pcf`; `G` is derived internally by `Quad3D`).
   - **Mesh size:** `6 in` (`0.5 ft`) -> **`2,610` `Quad3D` elements** (`450`
     Frustum + `2,160` Cylinder) and **`2,646` merged nodes** via `O(N)`
     spatial-bucket merging along the springline (`Y = 0`).
   - **Ring supports:** `Springline = Pinned` (`54` pinned nodes at `Y = 0`),
     `Top rim = Free`, `Hopper outlet = Free`.
   - **Loading:** click **Load Cases / Combinations…** to inspect hydrostatic
     case `Hydrostatic` (`62.4 pcf × (20 ft - Y)` acting along `+local z`, which
     points radially outward on both the cylinder and conical hopper and downward
     on the hopper wall) and combinations `Shell = 1.4 Hydrostatic` and
     `1.4F = 1.4 Hydrostatic`.
3. Click **Analyze**:
   - The solver runs in an isolated cancellable background process and verifies
     all six global force and moment equilibrium components about the origin
     before publishing the snapshot.
   - Switch between **3D Shell Contour** (with deformed overlay) and **2D
     Meridional Profile** to plot `Displacement magnitude |u|`, `Radial
     displacement u_r`, `Membrane Sx (hoop / local x)`, `Membrane Sy (meridional
     / local y)`, `Moment My`, or `Applied pressure` versus axial elevation `s`
     for the `Frustum` and `Cylinder` parts separately.
   - Select **`1.4F`** in the combination selector (no re-solve needed) and check
     the summary readout:
     - `Sum RxnFY = +353.398 kip` (within `-0.181%` of the continuous open-bottom
       hydrostatic fluid weight `+354.040 kip` due to 54-sided polygonal chord
       discretization).
     - Outward springline radial reaction sum `+157.414 kip` (`+2.915 kip/node`).
     - Peak displacement `|u|max = 0.016038 in`, peak outward radial expansion
       `u_r max = 0.013712 in`.
4. Click **Inspect Results…** to open the modeless `ShellInspector`:
   - Pick any element and enter natural coordinates $(\xi, \eta) \in [-1, 1]^2$
     to read global `XYZ`, radius `r`, axial coordinate `s`, local unit axes,
     `Mx/My/Mxy`, `Sx/Sy/Txy`, and both applied and target pressures directly
     from the compact 4-corner snapshot.
   - Export provenance-stamped tables with **Export Element Centres CSV…**,
     **Export Probe CSV…**, or **Export Nodes CSV** in the workspace toolbar.

### Headless Python Snippet: Official Circular Bin (`1.4F`)
```python
import numpy as np
from pynitegui.qt.official_shell import shell_example_definition
from pynitegui.qt.shell_inspection import inspect_shell, meridional_profile
from pynitegui.qt.shell_model import analyze_shell, select_shell_combination

bin_def = shell_example_definition("official_circular_bin")
snapshot = analyze_shell(bin_def)
res = select_shell_combination(snapshot, "1.4F")

print(
    f"Mesh: {len(res['cells'])} Quads "
    f"({res['element_parts'].count('Frustum')} Frustum + "
    f"{res['element_parts'].count('Cylinder')} Cylinder), "
    f"{len(res['node_names'])} merged nodes"
)
print(
    f"Sum RxnFY (1.4F): {res['reaction_sum'][1]:+.3f} kip | "
    f"Outward radial reaction sum: {res['radial_reaction_sum']:+.3f} kip"
)
print(
    f"Peak |u|: {float(res['displacement_mag'].max()):.6f} in | "
    f"Peak outward u_r: {float(res['radial_displacement'].max()):.6f} in"
)

s_vals, sx_vals, parts = meridional_profile(res, "Sx")
for part in ("Frustum", "Cylinder"):
    mask = np.array([p == part for p in parts])
    print(f"{part:8s} hoop stress Sx range: [{sx_vals[mask].min():.4f}, {sx_vals[mask].max():.4f}] ksi")

probe_frustum = inspect_shell(res, res["element_names"][0], xi=0.0, eta=0.0)
probe_cyl = inspect_shell(res, res["element_names"][450], xi=0.0, eta=0.0)
print(
    f"Probe {probe_frustum['element']} ({probe_frustum['part']}, s={probe_frustum['axial']:.2f} in): "
    f"Sx={probe_frustum['Sx']:.4f} ksi, Sy={probe_frustum['Sy']:.4f} ksi, p={probe_frustum['applied_pressure']:.6f} ksi"
)
print(
    f"Probe {probe_cyl['element']} ({probe_cyl['part']}, s={probe_cyl['axial']:.2f} in): "
    f"Sx={probe_cyl['Sx']:.4f} ksi, My={probe_cyl['My']:.6f} kip-in/in, p={probe_cyl['applied_pressure']:.6f} ksi"
)
```

Verified output:
```text
Mesh: 2610 Quads (450 Frustum + 2160 Cylinder), 2646 merged nodes
Sum RxnFY (1.4F): +353.398 kip | Outward radial reaction sum: +157.414 kip
Peak |u|: 0.016038 in | Peak outward u_r: 0.013712 in
Frustum  hoop stress Sx range: [1.7179, 5.1309] ksi
Cylinder hoop stress Sx range: [0.0765, 4.2358] ksi
Probe Q1 (Frustum, s=-115.00 in): Sx=1.7179 ksi, Sy=0.2318 ksi, p=0.017947 ksi
Probe Q451 (Cylinder, s=3.00 in): Sx=1.8227 ksi, My=-0.004545 kip-in/in, p=0.011982 ksi
```

---

## 2. Thin-Shell Membrane Benchmark: Pressurized Barlow Cylinder

1. Open **File > Examples > Curved Shells (Experimental) > Curved Shell -
   Pressurized Barlow Cylinder** (`shell_barlow_cylinder`).
2. Inspect the setup:
   - **Shape:** `Cylinder`, radius `R = 60 in`, height `H = 120 in`, thickness
     `t = 0.5 in`, `E = 29,000 ksi`, `nu = 0.3`, `32` circumferential `Quad3D`
     divisions (`mesh_size = 30 in` -> `128` Quads).
   - **Supports:** `Bottom = Radial roller`, `Top = Free`.
     - `Radial roller` fixes axial (`u_s = 0`) and circumferential (`u_theta = 0`)
       translations via an exact orthonormal nodal basis while leaving radial
       expansion (`u_r`) and rotations free. That prevents rigid-body drift while
       allowing pure membrane hoop expansion without end-restraint bending.
   - **Load:** uniform internal pressure `p = +0.01 ksi` along `+local z`
     (radially outward).
3. Click **Analyze** and switch between **Radial displacement u_r**, **Membrane
   Sx**, and **Membrane Sy**:
   - Every element carries uniform hoop tension `Sx = 1.1942 ksi` versus exact
     Barlow `pR / t = 1.2000 ksi` (`-0.48%` 32-gon chord discretization) and
     radial expansion `u_r = 0.0024708 in` versus `pR^2 / (Et) = 0.0024828 in`
     (`-0.48%`), with axial stress `Sy ~ 0` and uniform Poisson shortening at
     the free top rim.

### Headless Python Snippet: Barlow Cylinder Membrane Verification
```python
import numpy as np
from pynitegui.qt.official_shell import shell_example_definition
from pynitegui.qt.shell_model import analyze_shell

cyl = shell_example_definition("shell_barlow_cylinder")
res = analyze_shell(cyl)
R, H, t = cyl.parameters["radius"], cyl.parameters["height"], cyl.thickness
E, nu, p = cyl.material.E, cyl.material.nu, cyl.pressure_cases["Internal"]["pressure"]

sx_exact = p * R / t
ur_exact = p * R**2 / (E * t)
us_exact = -nu * p * R * H / (E * t)

sx_fe = float(res["membrane"][:, 0].mean())
sy_fe = float(res["membrane"][:, 1].mean())
ur_fe = float(res["radial_displacement"].mean())
top_mask = np.isclose(res["points"][:, 1], H, atol=1e-6)
us_fe = float(res["axial_displacement"][top_mask].mean())
max_res = max(abs(row["residual"]) for row in res["equilibrium"])

print(f"Hoop stress Sx: FE = {sx_fe:.4f} ksi vs exact = {sx_exact:.4f} ksi ({(sx_fe / sx_exact - 1) * 100:+.2f}%)")
print(f"Radial u_r:     FE = {ur_fe:.7f} in vs exact = {ur_exact:.7f} in ({(ur_fe / ur_exact - 1) * 100:+.2f}%)")
print(f"Top axial u_s:  FE = {us_fe:.7f} in vs exact = {us_exact:.7f} in ({(us_fe / us_exact - 1) * 100:+.2f}%)")
print(f"Axial stress Sy mean: {sy_fe:.2e} ksi | Max 6-DOF equilibrium residual: {max_res:.2e}")
```

Verified output:
```text
Hoop stress Sx: FE = 1.1942 ksi vs exact = 1.2000 ksi (-0.48%)
Radial u_r:     FE = 0.0024708 in vs exact = 0.0024828 in (-0.48%)
Top axial u_s:  FE = -0.0014825 in vs exact = -0.0014897 in (-0.48%)
Axial stress Sy mean: 6.40e-16 ksi | Max 6-DOF equilibrium residual: 1.76e-11
```

---

## 3. Plate-Bending Benchmark: Clamped Annular Plate

1. Open **File > Examples > Curved Shells (Experimental) > Curved Shell -
   Clamped Annular Plate** (`shell_annular_plate`).
2. Inspect the setup:
   - **Shape:** `Annulus`, outer radius `a = 60 in`, inner radius `b = 20 in`,
     thickness `t = 1.0 in`, concrete `E = 3,600 ksi`, `nu = 0.3`, `mesh_size =
     5 in` (`200` `Quad3D` elements).
   - **Supports:** `Outer rim = Clamped`, `Inner rim = Free`.
   - **Load:** uniform pressure `q = +0.001 ksi` along `+local z` (`-Y` downward
     on a `Y`-axis flat annulus).
3. Click **Analyze**:
   - The inner-rim vertical deflection magnitude is `0.469536 in` versus the
     Roark/Timoshenko Kirchhoff closed-form solution `w(b) = 0.466455 in`
     (`+0.66%`; refining to `3 in` mesh reduces the gap to `+0.31%`).
   - Total vertical reaction is `+9.9476 kip` versus the continuous circular-ring
     load `q * pi * (a^2 - b^2) = +10.0531 kip` (`-1.05%` polygonal chord area).

### Headless Python Snippet: Clamped Annular Plate Verification
```python
import math
import numpy as np
from pynitegui.qt.official_shell import shell_example_definition
from pynitegui.qt.shell_inspection import inspect_shell
from pynitegui.qt.shell_model import analyze_shell

plate = shell_example_definition("shell_annular_plate")
res = analyze_shell(plate)
a, b = plate.parameters["outer_radius"], plate.parameters["inner_radius"]
t, E, nu = plate.thickness, plate.material.E, plate.material.nu
q = plate.pressure_cases["Pressure"]["pressure"]

D = E * t**3 / (12.0 * (1.0 - nu**2))
C1 = -q * b**2 / (8.0 * D)
A = np.array([[2.0 * (1.0 + nu), -(1.0 - nu) / b**2], [2.0 * a, 1.0 / a]])
rhs = np.array([
    -(q * b**2 * (3.0 + nu) / (16.0 * D) + C1 * (2.0 * (1.0 + nu) * math.log(b) + 3.0 + nu)),
    -(q * a**3 / (16.0 * D) + C1 * (2.0 * a * math.log(a) + a)),
])
C2, C3 = np.linalg.solve(A, rhs)
C4 = -(q * a**4 / (64.0 * D) + C1 * a**2 * math.log(a) + C2 * a**2 + C3 * math.log(a))
w_exact = q * b**4 / (64.0 * D) + C1 * b**2 * math.log(b) + C2 * b**2 + C3 * math.log(b) + C4
f_exact = q * math.pi * (a**2 - b**2)

radii = np.hypot(res["points"][:, 0], res["points"][:, 2])
w_inner = abs(float(res["axial_displacement"][np.isclose(radii, b, atol=1e-5)].mean()))
rxn_y = float(res["reaction_sum"][1])
outer_elem = res["element_names"][int(np.argmax(np.hypot(res["element_centres"][:, 0], res["element_centres"][:, 2])))]
probe = inspect_shell(res, outer_elem, xi=0.0, eta=0.0)

print(f"Mesh: {len(res['cells'])} Quads | Inner-rim |u_s|: FE = {w_inner:.6f} in vs Roark = {w_exact:.6f} in ({(w_inner / w_exact - 1) * 100:+.2f}%)")
print(f"Sum RxnFY: FE = {rxn_y:+.4f} kip vs continuous = {f_exact:+.4f} kip ({(rxn_y / f_exact - 1) * 100:+.2f}%)")
print(f"Outer-ring probe {probe['element']} (r={probe['radius']:.2f} in): Mx={probe['Mx']:.5f}, My={probe['My']:.5f} kip-in/in")
print(f"Raw Quad shear: {res['shears']} ({probe['shear_note'].split(':')[0]})")
```

Verified output:
```text
Mesh: 200 Quads | Inner-rim |u_s|: FE = 0.469536 in vs Roark = 0.466455 in (+0.66%)
Sum RxnFY: FE = +9.9476 kip vs continuous = +10.0531 kip (-1.05%)
Outer-ring probe Q188 (r=57.05 in): Mx=-0.08792, My=-0.34161 kip-in/in
Raw Quad shear: None (Raw Quad Qx/Qy unavailable)
```

---

## 4. Transferring Custom Curved Meshes & Engineering Limits

You can start from any non-rectangular `Quad` mesh recipe in **Tools > Surface
Meshing (Experimental)**:

1. Select `annulus`, `annulus_ring`, `annulus_transition`, `cylinder`,
   `cylinder_ring`, or `frustum` (`Quad` element family), enter radii/height,
   revolution axis (`X`, `Y`, or `Z`), material, thickness, and mesh size or
   circumferential count, then click **Apply / Generate Mesh**.
2. Click **Analyze curved shell** in the mesh workspace toolbar. Brecon validates
   the recipe via `transfer_curved_mesh` and opens it in `ShellWorkspace` with
   default ring supports ready to customize.
3. Open **Load Cases / Combinations…** to combine `uniform`, `hydrostatic`, or
   `linear_axial` pressure cases with optional vertical `-Y` self-weight (when
   `axis == "Y"`), then save the definition as a strict `.pyniteshell` v1 file.

### Headless Python Snippet: Transfer Frustum Recipe, Add Linear Pressure & Self-Weight
```python
from pynitegui.qt.mesh_model import MeshDefinition
from pynitegui.qt.model import Material
from pynitegui.qt.shell_inspection import meridional_profile
from pynitegui.qt.shell_model import (
    ShellDefinition,
    analyze_shell,
    select_shell_combination,
    transfer_curved_mesh,
)

steel = Material("Steel", E=29000.0, nu=0.3, rho=490.0 / 1000.0 / 12.0**3)
mesh = MeshDefinition(
    name="Hopper1",
    generator="frustum",
    parameters={"large_radius": 60.0, "small_radius": 20.0, "height": 60.0},
    mesh_size=8.0,
    thickness=0.375,
    material=steel,
    axis="Y",
)
shell = transfer_curved_mesh(mesh)
shell.supports = {"Top rim": "Pinned", "Bottom rim": "Free"}
shell.load_case = "Fluid"
shell.pressure_cases = {
    "Fluid": {"kind": "linear_axial", "start_pressure": 0.008, "end_pressure": 0.002},
    "Dead": {"kind": "uniform", "pressure": 0.0},
}
shell.self_weight_case = "Dead"
shell.combinations = {"Service": {"Fluid": 1.0, "Dead": 1.0}, "DeadOnly": {"Dead": 1.0}}

payload = shell.to_dict()
roundtrip = ShellDefinition.from_dict(payload)
snapshot = analyze_shell(roundtrip)
service = select_shell_combination(snapshot, "Service")
dead_only = select_shell_combination(snapshot, "DeadOnly")
s_ax, p_ax, _ = meridional_profile(service, "pressure")

print(f"Format: {payload['format']} v{payload['version']} ({payload['units']})")
print(
    f"Elements: {len(service['cells'])} Quads | "
    f"Service Sum RxnFY: {service['reaction_sum'][1]:+.4f} kip | "
    f"DeadOnly Sum RxnFY: {dead_only['reaction_sum'][1]:+.4f} kip"
)
print(
    f"Axial span s: [{s_ax.min():.2f}, {s_ax.max():.2f}] in | "
    f"Effective normal pressure range: [{p_ax.min():.6f}, {p_ax.max():.6f}] ksi"
)
```

Verified output:
```text
Format: pynitegui-curved-shell v1 (in-kip)
Elements: 75 Quads | Service Sum RxnFY: +46.0232 kip | DeadOnly Sum RxnFY: +1.9004 kip
Axial span s: [-53.67, -5.86] in | Effective normal pressure range: [0.002658, 0.007458] ksi
```

### Engineering Scope & Limitations

- **Axisymmetric scope & weak-drilling gate:** Every solved combination must
  pass an unrelaxed six-component global force/moment equilibrium check about
  the origin (`FORCE_TOLERANCE = 1e-8 kip`, `MOMENT_TOLERANCE = 1e-6 kip-in`,
  `RELATIVE_TOLERANCE = 1e-7`). Because PyNite's `Quad3D` adds a grounded
  weak-drilling spring (`ke_rz = min_rot_diag / 1000`) on local `rz`, asymmetric
  lateral loads (such as `cos(theta)` wind or lateral top shear) and horizontal
  (`axis = 'X'` / `'Z'`) self-weight leak moment to ground in proportion to mesh
  count (`O(N)`). Brecon therefore limits curved-shell loading to axisymmetric
  pressure distributions and vertical (`axis == "Y"`) self-weight.
- **Withheld raw Quad shear:** Raw `Quad3D` transverse shear (`Qx / Qy`) is
  withheld (`shears = None`, UI item disabled with `QUAD_SHEAR_LIMITATION`)
  because raw `Quad3D` shear fails the independent thin-plate Navier refinement
  benchmark.
- **Separate resultants & elastic scope:** Bending moments (`Mx/My/Mxy`) and
  membrane stresses (`Sx/Sy/Txy`, tension positive) are reported separately
  without combined shell face stresses. Independent shear modulus `G` and steel
  `fy` are rejected; `MAX_SHELL_ELEMENTS = 6,000` bounds solver allocation.

See [Curved shell analysis](../surfaces/shells.md) and
[Surface mesh generators](../surfaces/meshing.md).
