# Brecon Guide

This guide follows the development checkout: [release notes](CHANGELOG.md) and
[artifact validation/publication checklist](RELEASE.md). Installation from a
wheel is tested separately from this repository's editable, locked environment.
`brecon --version` reports installed metadata without initializing Qt; the
desktop application and MCP server use the same version.

Brecon was formerly named PyniteGUI. The `brecon` command and Python entry module
are canonical; `pynitegui` remains a compatible command/import namespace. Existing
`.pynite.json`, mesh/plate recipes, preferences and recovery storage keep their
identifiers. Existing MCP clients may continue using the
`pynitegui://automation/reference` resource. Repository/documentation URLs and
historical release artifacts retain the previous name. The first Brecon release
candidate is **1.0.0rc4**; see [publication and validation status](RELEASE.md).
Install Brecon in a fresh environment. If reusing an
environment, uninstall the old `pynitegui` distribution first: both provide the
compatibility import namespace and launch command. With uv tools, remove the old
tool before installing Brecon so its `pynitegui` compatibility command can be
created. Keep project files; uninstalling the tool does not delete them.

The stable 1.0 scope is elastic 2D/3D frames and bilateral axial-only trusses,
with frame-only P-Delta within the documented restrictions. Development additionally
provides Iterative elastic for unilateral axial bars/global support springs. Surface/plate tools
retain their experimental status; nonlinear plastic and reinforced-concrete
workflows are outside the stable scope. Development adds a separate validated
frame vibration-mode workspace; see Vibration Modes for its mass and entity limits. See **Engineering Scope** for limits.

The searchable Zensical manual is built from this GUIDE and the project records.
See **Documentation Site** below for local preview and publication instructions.

A Python desktop editor for 2D/3D frames and axial-only trusses with PyNite.

For an audited comparison of PyNite engine capabilities with features actually
exposed here, see [PyNite Capability Coverage](TODO.md#pynite-capability-coverage).

## Run

Install uv, then run from the repository. uv installs and manages Python as well
as the project dependencies; Conda and a separately installed system Python are
not needed:

```sh
uv python install 3.12
uv sync --managed-python
uv run brecon
```

The project sets uv's `python-preference` to `only-managed`, so normal launches
also use uv-managed Python instead of discovering a Conda or system interpreter.

The application uses PySide6 / Qt Widgets and PyNite for structural analysis.

The compact toolbar uses icon-only file, view, edit, load, analysis and result
groups separated by vertical dividers. Hover an icon for its command and shortcut. Select/Member/Pan
show the active mode; the properties menu opens model tables, materials,
sections, cases/combinations and self-weight. Diagrams and deformation stay
disabled until a valid snapshot exists. The same commands remain accessible
through the menus and existing keyboard shortcuts.

**Standalone desktop development previews.** Native builds include their own Python,
Qt/WebEngine, solver, plotting and MCP dependencies. macOS produces `Brecon.app`
in a ZIP, Windows a portable `Brecon/Brecon.exe` folder in a ZIP, and Linux a
portable `Brecon/Brecon` folder in a tar.gz. Extract the whole archive and keep its
libraries together. Names identify version, operating system and CPU architecture.
These are development artifacts. Use Python/uv for the current published release.
Public installers, signing/notarization, quarantine/SmartScreen checks and broader
Linux distribution/graphics coverage remain pending.

Build on the target operating system from a reviewed wheel and corresponding source archive. Start with
a fresh build environment and export the locked runtime; the builder rejects an
editable install, stale wheel/source bytes or runtime versions outside `uv.lock`.
Build tools are separate from the application's runtime requirements:

```sh
uv build --no-sources
uv export --locked --no-dev --extra mcp --no-emit-project --format requirements-txt --output-file build-runtime.txt
uv venv --python 3.12 build/desktop-env
uv pip install --python build/desktop-env/bin/python -r build-runtime.txt -r desktop/requirements.txt dist/*.whl
build/desktop-env/bin/python -B scripts/build_desktop.py --wheel dist/*.whl --source dist/*.tar.gz --output dist/desktop
build/desktop-env/bin/python -B scripts/check_desktop.py --archive dist/desktop/Brecon-*.zip --output build/desktop-check
```

On Windows use `build/desktop-env/Scripts/python.exe` instead of `bin/python`
(the example uses Bash glob expansion; provide the exact wheel/archive names in
PowerShell). On Linux use `Brecon-*.tar.gz`; a display session and the Qt/X11/OpenGL
system libraries are required. CI uses Xvfb with software rendering on Ubuntu 22.04,
Windows Server 2025 and macOS 15 hosts. This does not certify all desktop hardware
or operating-system versions.

The archive check verifies SHA-256, extracts to a new location and runs the app
without build-environment Python paths. Only run it on trusted build artifacts. It uses
disposable preferences/recovery storage and exercises all built-in examples,
actual spawned frame/plate workers, the offline viewport and PNG export, local
plate inspection, print-to-PDF and authenticated MCP edits/analysis/result reads.
Its JSON record and images identify that exact executable. The separate audit
checks bundle symlinks, assets, metadata, notices, corresponding-source hash and
the macOS ad-hoc signature. A minimum macOS bound is inferred from Python/native wheel tags;
that bound does not replace testing on each claimed OS version.

The app's `Contents/Resources/notices` (macOS) or `_internal/notices` (Windows/Linux) includes its AGPL license, citation files,
corresponding source archive and build/dependency record. Dependency metadata and
its included license files are retained. macOS ZIP/Linux tar preserve symlinks;
all archives have a SHA-256 manifest. The manually dispatched **Build Desktop Previews**
workflow performs the same relocated checks and uploads temporary Actions
artifacts; it does not publish a GitHub release, a PyPI upload or a signed installer.
See the [desktop validation record](RELEASE.md) for the actual checked platforms.

### Experimental Surface Meshing

Post-1.0.0rc1 development adds **Tools > Surface Meshing (Experimental)**.
It exposes all seven concrete generators in the locked PyNite Mesh module,
without another solver or meshing dependency. Recipes can be stored in spatial
projects as uncoupled geometry, alongside frames. The published rc1 wheel does
not contain this workspace or the main-model surface integration.

| Generator | Shape-specific options | Element families |
| --- | --- | --- |
| Rectangle | Width, height, XY/XZ/YZ plane, local x/y control lines, named rectangular openings | Quad, Rect |
| Annulus | Inner/outer radii, X/Y/Z axis, target size; automatic radial/circumferential refinement | Quad |
| Annular ring | Inner/outer radii, axis, circumferential divisions; one radial course | Quad |
| Annular transition ring | Inner/outer radii, axis, inner divisions; transitions to three times as many outer divisions | Quad |
| Cylinder | Radius, height, axis, target size; automatic or explicit circumferential divisions | Quad, Rect |
| Cylinder ring | Radius, height, axis, explicit divisions; one axial course | Quad, Rect |
| Conical frustum | Large/small radii, height, axis, target size | Quad |

All recipes expose mesh/material names, thickness, E/nu/weight density,
local stiffness modifiers `kx_mod`/`ky_mod`, XYZ origin and starting node/element
numbers. Modifiers retain the selected upstream element formulation's semantics;
do not assume they modify only bending or only membrane stiffness identically
for Quad and Rect. Target size is disabled for direct ring generators, which
use explicit counts. Quad is DKMQ; Rect is the rectangular polynomial element.

Use the Geometry and Mesh/Material tabs to edit the definition, then
**Apply / Generate Mesh**. Rectangle's Control Lines tab uses typed axis/coordinate
rows; Openings uses name/left/bottom/width/height rows in local rectangle units.
Openings may meet an exterior edge but cannot cut completely across the rectangle,
overlap or touch another opening. Opening boundaries become control lines automatically.
The displayed face edges are the actual four-node element connectivity. Orbit,
orientation gizmo, Faces/Nodes toggles and Fit use the offline Three.js viewport.
Existing application software/hardware rendering settings also apply here.

Save/Open uses a strict, versioned `.pynitemesh` recipe. Undo/redo covers applied
definitions and generator changes. Changing generator starts its shape parameters
and target size from defaults and clears rectangle-only options; undo restores
the previous recipe. Units affect inputs without changing physical dimensions.
**Export generated mesh** writes neutral JSON containing canonical inch-kip node
coordinates, named four-node connectivity, element family/properties and the
recipe. It is not a frame project or an analyzed result file.

The single-mesh workspace has a 1,600-element budget, checked before allocation
(before removing rectangle openings). Generated meshes are checked for finite
coordinates, nondegenerate/coplanar faces, positive Gauss-point Jacobians and
edge-length ratios up to 20; these are basic safeguards, not a mesh-quality
certificate. Very coarse annular meshes that would divide by zero in the locked
engine are rejected. Inner/small radii must remain positive: no full disk or cone
apex is implied. PyNite's frustum places the large-radius rim at the origin and
the small rim in the negative axis direction. This is preserved, not flipped.

The adapter generates at zero and translates all nodes afterward to avoid the
locked cylinder generator dropping transverse offsets or treating axial origin
as its terminal height. It also preserves requested per-element stiffness modifiers
and uniformly numbers generated nodes/elements from the selected starts. These
behaviours are regression-tested for every generator, both available families and
all axes. The source engine and user definitions are not modified.

**Analyze rectangular plate** transfers Rectangle recipes into the separate
plate workspace below (which also supports mat foundations on Winkler springs
and in-plane shear walls). **Analyze curved shell** transfers any
non-rectangular Quad recipe (`annulus`, `annulus_ring`, `annulus_transition`,
`cylinder`, `cylinder_ring`, or `frustum`) into the separate
[Experimental Curved Shells](GUIDE.md#experimental-curved-shells) workspace
below; `Rect` cylinder meshes must be switched to `Quad` first. The planar
plate pilot's in-plane restraints are never applied to curved shells, and
asymmetric lateral curved-shell loading remains excluded because of `Quad3D`'s
weak drilling approximation. Rectangular Quad meshes can also participate in
the experimental coupled main-model workflow below; atomic MCP surface edits
are supported through the main project server.

### Surfaces in the Main 3D Model

Surfaces start as **geometry only**; rectangular Quad slabs offer explicit
experimental coupled analysis. In a
**New 3D Frame** or an existing spatial project, choose **Tools > Surface Meshing
(Experimental)**, or **Add Surface** in the unselected model inspector. Generate
the mesh and choose **Apply to 3D Model**. All seven generators are supported.
In a 2D project the tool remains a separate recipe workspace; it does not silently
convert the model to 3D.

The main viewport displays surface faces and element edges beside frame members,
with orbit, orientation gizmo, Fit and PNG export. Click a face or select its
entry under **Surfaces**. The inspector's **Edit Surface**
reopens the full recipe editor; apply commits one undo step. Renaming requires
a unique name distinct from frame nodes, members and loads. Delete removes the
selected recipe, with undo/redo; mixed selections and Select All include surfaces.
**View > Surface Geometry** hides/shows meshes without changing the project.
In 3D Select mode, Box Selection or Shift-drag includes whole surface recipes.
Left-to-right selects meshes wholly enclosed by the rectangle; right-to-left
selects any mesh whose projected faces intersect it, including a box wholly inside
a face. Ctrl/Command adds to the existing selection; Escape cancels. Openings are
empty space, hidden surfaces are excluded, and no mesh elements or generated
solver nodes become editable entities. Boxes use undeformed geometry and projected
faces rather than depth/occlusion, so several storeys can be selected together.
Use the tree for an exact floor selection when projected slabs overlap.

**Placement without typing XYZ:** a new Rectangle mesh first uses a valid selected
boundary, otherwise the highest complete horizontal frame level. The geometry
preview includes the reference frame (toggle **Frame** to hide it). Under
**Fit rectangle to**, choose **Frame level** and select the desired elevation,
or **Selected boundary** after selecting four rectangular corner nodes or all
perimeter members in the main model. Split perimeter segments are supported;
their intermediate stations become control lines. Node selection also supports
global XY and YZ rectangles, not just horizontal XZ slabs. The fit tool updates
origin, plane, width and height together, with preview undo/redo.

Existing surfaces are never moved automatically when edited. Select the desired
fit source to reposition one; use **Manual coordinates** for independent numeric
editing. Only complete axis-aligned rectangles are inferred. Open perimeters,
tilted/irregular outlines, diagonal selections and L-shaped extents are not filled
as bounding boxes. Levels with interior beams may use their complete outer
perimeter; select a specific bay's corners/perimeter to fit just that bay. Fitting
preserves material, thickness, target size and openings/control lines. Incompatible
openings/control lines or excessive mesh density reject the fit without changing
the recipe. Coordinates and dimensions use the selected input units.

Placement is a one-time geometric fit, not a live constraint: subsequent frame
edits do not move the surface. Refit explicitly if the frame changes. Touching
geometry does not merge nodes or enable coupled analysis.

The project owns mesh recipes, not additional frame joints. Generated nodes and
four-node connectivity are regenerated deterministically and retained in a bounded
geometry cache. With coupled analysis disabled, coincident nodes are not connected
and different meshes may overlap for geometry exploration. Editing/remeshing/deleting a surface does not alter
frame nodes, members, loads or supports. Surface material definitions remain
recipe-local rather than references into the frame material library.

Version 20 spatial project files include recipes, coupled-analysis opt-in and
surface pressures by load case. Version 19 geometry projects migrate with analysis
disabled and no pressures. Normal save/open,
autosave/recovery, unit changes, model-table edits, undo/redo and MCP frame edits
retain them. Projects are limited to 16 surface recipes and 4,096 pre-opening
elements in total, in addition to the existing 1,600-element per-mesh limit and
generation checks. The separate `.pynitemesh` recipe files remain available.

**Coupled rectangular slabs (experimental):** select a surface and check
**Coupled analysis (experimental)** in Properties. This project-wide option
includes every surface; all must be Rectangle/Quad. Choose **Pressure case**,
enter the signed uniform pressure and **Apply Pressure**. Zero removes that
case's pressure. Positive pressure follows the displayed local normal: +Z for
XY, -Y for XZ and +X for YZ. Pressure uses force per geometry-length squared
(for example kN/m2), not the independent material stress units.

Try **File > Examples > Slabs > 3D Frame and Slab - Coupled Pressure (Experimental)**,
then Analyze. The 240 by 180 inch slab carries 0.001 kip/in2 downward, giving
43.2 kip total and 10.8 kip vertical reaction at each base in the Gravity
combination. This example replaces the frame-only gravity line loads, rather
than double-counting the same slab load. Uplift is a separate negative-pressure case.

At each solve, the adapter shares coincident surface/frame and conforming
mesh-to-mesh vertices within **1e-8 inches**. No nearest-face ties, rigid offsets
or proximity links are created. Frame centreline geometry must agree with the
slab mid-surface. PyNite physical members subdivide at shell nodes along their
axes, preserving the user member ID and load stations. Beam-axis collinearity
also must satisfy the locked engine's stricter `1e-12*(1+L)` tolerance; near misses
are rejected, not assumed connected. Original model nodes inside unsplit user
members still require **Connect Intersections**.
Axial-only truss members touching intermediate surface nodes must be split
explicitly there; solver-only truss subdivision is rejected to preserve releases.
Member diagrams and left/right station inspection retain the force jumps at
mesh-to-beam connections instead of smoothing across them.

Mesh vertices must match all frame joints touching a face. Use rectangle control
lines at intermediate supports or beam lines; an opening cannot retain support
where the surface has been removed. Hanging/nonmatching mesh nodes, overlapping
coplanar faces, beams cutting faces without grid intersections, ambiguous joints
and disconnected components block the solve. There is no automatic remeshing or
node-to-face constraint. Refit/remesh after moving the frame, then analyze again.

Slab supports come from existing shared model joints and their six-DOF restraints
or springs, plus explicit **Edge Supports…** in the selected slab's Properties.
The editor previews four outer edges with global DX/DY/DZ/RX/RY/RZ checkboxes and
Free, Normal roller, Bending clamp, Translations fixed and Fixed presets.
Left/right follow the rectangle's width direction, bottom/top its height direction;
the preview names the global axes. Normal roller restrains only the transverse
translation; Bending clamp additionally fixes the two tangential rotations.
In-plane stability must be provided explicitly. Opening rims are not selected.
At corners and coincident frame/adjacent-slab nodes, restraints are the union of
all owners. A spring on a fixed DOF causes analysis to fail rather than disappearing.
Assignments belong to geometry, so moving/resizing/remeshing reapplies them to the
current outer material boundary. Renaming transfers them, deletion removes them,
and Accept creates one undoable edit; Cancel leaves the model unchanged.
Supported outer segments are marked in the 3D viewport and frame reports when
Supports is enabled, and listed in report definitions. These assignments are
inactive while the project is geometry-only; such projects cannot be analyzed.
There are no hidden plate-pilot constraints. Quad membrane/bending stiffness and
the engine's drilling approximation are retained. The weak drilling approximation can produce global moment
imbalance under lateral/membrane loading. **Every combination must pass independent
force/moment equilibrium before any coupled snapshot is accepted.** Tolerances
are not relaxed to accommodate drilling imbalance; failing models return an error,
not apparently valid results. General lateral/membrane behaviour needs further
validation. Material weight density contributes slab weight in global
-Y when project self-weight is enabled, using the same case/factor as frame
self-weight. Do not separately enter that weight as pressure unless intentional.

Results include original and generated solver-node translations/rotations and
support reactions in the tables/CSV, member forces, independently integrated
force/moment equilibrium, and amplified slab mesh deformation. Generated
`__S...` nodes are result-only, not editable project joints. The inspector shows
the selected surface's peak nodal translation magnitude. Reports include surface
pressure/edge-support definitions and mesh outlines. Select a solved slab and use
**Inspect Slab Results**, or open **Results > Slabs** in the existing Results dock.
Choose the slab, Mx/My/Mxy bending moment per unit width, or Sx/Sy/Txy membrane
stress (tension positive). Local x runs i→j, local y runs i→n, and z=x×y;
each probe prints the three global unit vectors. Moment labels use moment/length
(for example kN-m/m), while membrane stress follows material stress units (MPa).
Colours use a symmetric signed scale for the **selected combination**, with one
unsmoothed value per element centre. Opening holes remain blank; no nodal averaging
or artificial smoothing crosses a material boundary.

Click a face to probe its natural coordinates, choose an element from the table,
or enter xi/eta in [-1,1]; zero is its centre and ±1 its edges. At an interface,
choose the element explicitly to inspect either side. The plot is a centre-value
contour even when the numerical probe is elsewhere. The existing combination
selector and unit controls refresh the view without changing the snapshot.
Engineering edits clear the tab and data. Export Slab CSV writes all element
centres with units, local axes, surface, combination, snapshot/time and model
signature; the plot toolbar saves the contour with its snapshot title.
MCP `read_results(kind="surface_elements", surface_id="Floor", ...)` exposes the
same centre table, with ordinary pagination, combination and snapshot guards.

**Quad transverse shear is unavailable:** raw PyNite 3.0/3.2 Qx/Qy recovery fails
an independent simply supported thin-plate Navier check under refinement. Neither
this tab nor its CSV/MCP output presents those numbers. Quad plate-pilot shear
plots are disabled and `analyze_plate` returns `shears=None` for Quad; corrected
Rect shear remains separate. A validated recovery method is still pending.

Constant-strain/constant-curvature manufactured recovery checks cover all three
planes, origins and natural-coordinate probes. A coupled edge-supported 120-inch
square plate with a negligible-stiffness perimeter beam uses 30/15/7.5-inch meshes
against an independent Navier series: fine interior Mx/My/Mxy relative L2 errors
are below 0.6%, and peak deflection error is below 0.5%; support forces balance.
The beam stiffness is retained, not subtracted. These bending checks do not validate
general membrane/drilling response or sharp corner peaks. Every combination still
must pass global equilibrium, including after changing edge restraints; even a
pressure-loaded asymmetrically clamped frame/slab can be rejected for drilling
moment imbalance. Shear connectors, eccentric/composite offsets, combined face
stresses and design checks remain pending. Reproduce this bounded comparison,
including diagnostic raw-shear errors (not production result data), with:

```sh
uv run python -B scripts/benchmark_coupled_surfaces.py --output /tmp/coupled-plate.json --figure /tmp/coupled-validation.png
```

**Solved membrane/interface checks (development after RC4):** the same report
now includes applied-traction membrane solutions, beam/slab load sharing and a
separate raw-engine drilling diagnostic. These are bounded verification cases:

| Check | Independent reference and observed scope |
| --- | --- |
| Membrane extension, Poisson contraction and shear | Constant edge tractions on a 120 × 80 × 0.8 in rectangle; exact plane-stress affine displacement/stress, not prescribed solver displacements. Three scalar in-plane restraints remove rigid modes; outer edges restrain normal displacement. Three meshes in XY/XZ/YZ, translated origins, signed and zero combinations match to numerical precision. An off-plane frame anchor at the zero-motion corner carries no membrane load. |
| Nonuniform in-plane bending and mixed normal/shear stress | Two independent Airy plane-stress fields on the same rectangle, loaded by consistent edge tractions. Four meshes (6/24/96/384 Quads) in XY/XZ/YZ and signed/zero combinations pass unchanged global force/moment equilibrium. Fine displacement L2 errors are below 0.31%, stress-tensor L2 errors below 4% and strain-energy errors below 0.18%, all decreasing under refinement. No solved displacement is prescribed; the corner frame anchor remains unloaded. |
| Pressure or member load transferred between a beam and slab | A 240 × 12 × 0.6 in, nu=0 slab strip with a coincident centreline beam, simply supported ends and beam/slab EI ratios 0.25, 1 and 4. Compare both load paths against the independent narrow-strip rigidity sum `EI = Eb Ib + Es b t³/12`. Under refinement from 8 to 32 beam segments, fine displacement-field error is below 0.1% of reference peak, beam midspan moment error below 0.3% and slab Mx relative L2 error below 0.15%. This is a slender-strip limit, not an exact finite-width or eccentric/composite-section reference. |
| Weak drilling under lateral loading | Raw engine diagnostic only: a loaded frame/slab's missing external MY moment matches its summed weak local drilling torque. On 12/48/192-element meshes the residual grows from about 0.296 to 0.604 to 1.046 kip-in, far above the existing approximately 0.000018 kip-in limits. The actual application rejects every case; refinement alone is not a remedy. |

The raw drilling diagnostic is isolated in the benchmark; it does not bypass the
application's acceptance gate or expose rejected engineering results to the UI/MCP.
No drilling stiffness or equilibrium tolerance is changed. General diaphragm/wall
action, rotational frame–shell interfaces and corner stress peaks still require
independent validation. Quad shear remains unavailable.

![Beam–slab strip convergence and the separately rejected drilling case](docs/assets/screenshots/coupled-surface-validation.png)

**Nonuniform reference details:** local coordinates are `0 <= x <= L`,
`-H/2 <= y <= H/2`, with L=120 in, H=80 in, t=0.8 in, E=3600 ksi, nu=0.2
and C=0.001 kip/in³. The independent references use Airy potentials
`phi = -C*y³/6` and `phi = C*x*y²/2`, giving `(Sx, Sy, Txy) = (-C*y, 0, 0)`
and `(C*x, 0, -C*y)`, respectively. Both satisfy zero-body-force equilibrium;
compatible plane-stress displacements and closed-form strain energies are in
`tests/nonuniform_reference.py`. The method follows
[Bower, Applied Mechanics of Solids §5.2](https://solidmechanics.org/Text/Chapter5_2/Chapter5_2.htm).
Exact integration of linear edge traction times edge shape functions preserves
the applied end moments. Only `u(0,-H/2)`, `v(0,-H/2)` and `u(0,+H/2)` are
restrained in-plane. Normal-displacement edge supports suppress out-of-plane motion.

The report integrates displacement-vector and symmetric stress-tensor relative
L2 errors with 3 × 3 Gauss quadrature, including both shear tensor entries;
strain energy is external work/2 compared with the closed-form reference.
Checks also cover translated origins, alternate Poisson ratio, unit metadata and
file round-trips. The continuum spin `(dv/dx-du/dy)/2` is nonzero while PyNite's
independent nodal drilling rotations stay zero. Passing these traction fields
therefore does **not** validate moment-connected diaphragms or fix the rejected
lateral drilling case. Reproduce the separate bounded report and figure with:

```sh
uv run python -B scripts/benchmark_nonuniform_membrane.py --output /tmp/nonuniform-membrane.json --figure /tmp/nonuniform-membrane.png
```

![Nonuniform flat-membrane displacement, stress-tensor and strain-energy convergence](docs/assets/screenshots/nonuniform-membrane-validation.png)

Rectangle width/height axes are XY: X/Y, XZ: X/Z and **YZ: Z/Y**, following the
mesh generator. Left/right mean minimum/maximum width coordinate; bottom/top mean
minimum/maximum height coordinate. Development corrects swapped YZ edge-support
and contour axes; non-square recipes, off-centre probes and boundary notches now
have dedicated regressions. Review YZ edge assignments created by earlier
development builds when upgrading. The file schema and named edge semantics are unchanged.

![Slab moment contours and local probes in the existing Results dock](docs/assets/screenshots/coupled-slab-results.png)

![Staged slab outer-edge restraints with global DOF presets and preview](docs/assets/screenshots/slab-edge-supports.png)

Manual, live, MCP and direct solver analysis use the same opt-in and element-family
guards. With analysis disabled, any surface (even hidden) blocks a frame-only
solve; MCP reports `surface_geometry_only`. With it enabled, the worker validates
connectivity, solves the combined stiffness and checks finite results/stability
and independent force/moment equilibrium for every combination.
MCP reads and atomic batch edits support recipes, pressure maps and coupling
opt-in. A coupled candidate reuses the production interface/conformity checks once
after the entire batch; invalid edits preserve the model, results and undo history.
Editing does not solve or certify stability/equilibrium; those remain analysis gates.
Nonrectangular generators and Rect elements remain geometry-only in the main
model. The separate plate workspace below retains its independent Quad/Rect
bending workflow. Initial regressions cover slab-to-column load transfer,
combinations, self-weight, invalid interfaces and classical square-plate deflection;
independently verify mesh convergence and engineering results before relying on them.

### Experimental Rectangular Plates

Post-1.0.0rc1 development adds **Tools > Rectangular Plate (Experimental)**.
This is a separate, modal transverse-bending workspace, not a conversion of the
open frame project. No additional dependencies are needed. The published rc1
wheel does not include this pilot.

Define width, height, thickness, material E/Poisson ratio and target mesh size.
Choose XY, XZ or YZ and assign each boundary as Free, Simply supported or Clamped.
**Apply / Preview Mesh** uses PyNite's RectangleMesh. **Mesh Options** exposes
Quad/Rect family, XYZ origin, names/numbering, control lines, openings and modifiers
using the same recipe editor. Supported
edges are green: dashed for simply supported, solid for clamped. Width follows
global X in XY/XZ and Z in YZ; height follows Y in XY/YZ and Z in XZ.

Pressure is force per geometry-length squared, with its positive global direction
shown beside the controls (+Z in XY, -Y in XZ, -X in YZ). Negative pressure acts
oppositely. The primary case and factor define the Plate baseline; **Load Cases /
Combinations…** adds uniform or linearly varying cases and named combinations. Pressure and
edge assignments belong to the surface definition,
not generated node IDs, and are reapplied when the mesh is refined.

**Analyze** runs in a cancellable isolated process. Results include nodal normal
displacement, normal-force reaction sum and unsmoothed element-centre Mx/My/Mxy
contours, plus corrected Qx/Qy for Rect. Eligible thin Quad plates additionally
offer separately labelled **Recovered Qx/Qy (centre)** with explicit masks; raw
Quad shear stays unavailable. See the guarded recovery workflow below.
Moments are force-length per unit length (for example kN-m/m);
shears are force per unit length. Displacement colouring interpolates nodal values
over display triangles; it is not a higher-order displacement recovery or a
deformed 3D shell view. Export CSV contains local node coordinates, signed normal
displacements/reactions, selected-combination factors and snapshot identity. The plot toolbar exports images.

Save/Open uses separate `.pyniteplate` files with canonical inch-kip values and
strict format/version validation. Version 5 adds Winkler soil subgrade springs
(`subgrade_modulus`, `subgrade_mode`), concentrated point forces/moments
(`point_loads`) and in-plane shear wall definitions (`analysis_mode`,
`wall_supports`, `wall_stories`, `wall_loads`); version 4 adds geometry-owned linear pressure profiles; version 3
adds named loading/self-weight and version 2 advanced mesh options. Existing
version 1/2/3/4 files migrate without changing their uniform pressures or enabling
gravity or subgrade springs. Undo/redo covers applied definitions, not
individual keystrokes. Engineering changes clear results; Apply validates before
changing the definition. Display-unit changes convert inputs/plots/CSV while
retaining the current solved combination and snapshot, including unit undo/redo.
This workspace has its own unsaved-change prompt, not frame autosave/recovery.

Pilot limits: one axis-aligned rectangular surface at a specified origin, up to
1,600 elements, aspect ratios up to 20, linear small-displacement elastic bending,
up to 32 uniform/linear pressure cases, 64 concentrated point loads/moments and
32 combinations (including the primary **Plate** combination). In-plane translations and the
drilling rotation are explicitly restrained everywhere; this is **not** general
membrane/shell analysis. A simply supported edge restrains normal translation;
a clamped edge additionally restrains both bending rotations. Rigid transverse
mechanisms are rejected; every combination must pass independent global force
and moment equilibrium before any result is published. Large deflection
relative to thickness is flagged but does not enable geometric nonlinearity.
Opening edges are free; outer edge supports and pressure are reapplied after
refinement. Pressure resultant uses net area after openings, and result coordinates
remain local to the origin. Arbitrary outlines, curved surface analysis, frame/surface coupling, nodal loads,
general membrane loading, curved or clipped pressure fields, MCP, PDF and recovery integration
remain separate milestones. Do not substitute this pilot for verified engineering
design or assume the listed limits certify element quality.

**Cases, combinations and self-weight:** the main pressure, case name and Plate
factor retain the original quick workflow: `Plate = factor × primary case`.
Open **Load Cases / Combinations…** to add pressure cases, choose Uniform or Linear
local x/y, edit origin/end pressures, rename them and create named combinations
using per-case factors. Local x follows width and local y follows height.
The built-in Plate combination remains a primary-case baseline; edit its factor
in the main controls. Rename propagates through combination and self-weight
references and its pressure profile. Delete an additional case only after removing
combination/self-weight references; deleting it removes its owned profile.
The dialog stages its edits: OK creates one undoable change, Cancel preserves
the plate definition. It can use negative pressures/factors and zero-result
combinations. An additional case can have zero manual pressure and carry weight.

Set **Weight density** in the main controls (force per volume, not mass density).
In the loading dialog select a **Self-weight case** and positive multiplier.
The complete weight acts in global -Y, so this transverse tool permits self-weight
only for horizontal **XZ** plates. Positive local pressure on XZ is downward;
weight contributes `rho × thickness × multiplier` to its selected case, then
that case's combination factor applies once. Do not include the same weight in
manual pressure unless intentional. Disable self-weight before changing to a
vertical plane. XY/YZ transverse pressure remains supported with self-weight off;
the tool rejects in-plane gravity instead of silently discarding it.
Openings remove both manual pressure and weight from their missing area.

Analyze solves all combinations and checks finite results plus six-component
force/moment equilibrium about the recipe origin. One failed combination rejects
the entire snapshot. Choose a solved combination above the contour without
solving again. Plot titles name the combination and snapshot; the status shows
its actual factors and normal reaction sum. Nodal CSV uses the chosen combination
and includes case factors, snapshot ID/time/signature, global normal and weight
case, canonical pressure profiles/combined affine coefficients and the
applied-pressure discretization. Raw Quad shear remains unavailable; guarded
recovered centre shear and corrected Rect shear remain separate.
The separate plate tool still has no general membrane or combined face-stress
inspection and is not connected to the main-model MCP server.

**Linear pressure profiles (development after RC4):** in the loading dialog,
choose **Linear local x** or **Linear local y**. The first pressure applies at
local coordinate zero; **End pressure** applies at the opposite width/height
edge. The profile is affine across the complete rectangle and follows dimensions,
placement, control lines, openings and remeshing. It is a surface recipe, not
loads attached to generated element IDs. Negative and sign-changing profiles are
allowed; values are **not clipped** to zero above a water level. Partial immersion,
curved pressure laws and in-plane hydrostatic loading are not supplied by this tool.

The current element APIs accept uniform pressure per cell. Each cell receives
the target profile evaluated at its geometric centroid. This matches the pinned
PyNite hydrostatic example. For affine pressure, the total force is exact even
with conforming rectangular openings; pressure first moments differ from the
continuous field by within-cell variance and converge with refinement. Independent
equilibrium checks integrate the rectangle-minus-openings recipe and account for
that explicit discretization. They do not check reactions against a silently
substituted uniform mean pressure. The signed combined pressure can vary along
both axes when different cases are combined. Horizontal self-weight is added
uniformly to its selected case and factored once.

Choose **Applied pressure (element average)** above the plot to see the actual
cell loading, including before solving (the preview uses the Plate baseline).
After solving it follows the selected combination. Inspect pressures and compare
mesh refinements before interpreting displacements or moments. A passing load
balance does not establish convergence. A simply supported triangular-load
Navier series independently checks displacement and moment convergence for both
Quad and corrected Rect elements; uniform-pressure cases retain their original
behaviour. Rect/Quad shear availability is unchanged.

**Official hydrostatic tank wall:** choose **File > Examples > Plates
(Experimental) > Official PyNite - Hydrostatic Tank Wall** or search for it in
Browse Examples. This opens the separate plate workspace, preserving the main
frame and its unsaved work. The source has a 25 × 15 ft wall, 1 ft thickness,
4500 psi concrete, a 1 ft Quad mesh, 15 ft water level, clamped left/right/bottom
edges and a free top. F pressure decreases from **936 psf** at the bottom to zero
at the top. **Plate** and the source-named **1.4F** both apply factor 1.4.
The source's control line at the top is redundant and omitted; the mesh is identical.
Pressure endpoints remain assigned values when dimensions change; recompute them
if changing the fluid problem.
The model remains transverse elastic bending, with internal membrane/drilling
coordinates restrained. It is not the separate in-plane shear-wall API.

**Mat foundations, Winkler soil subgrade and concentrated point loads:** set
**Subgrade modulus** ($k_s$, force per unit volume, e.g., `kip/in3`, `kip/ft3` or
`kN/m3`) in the main plate controls and choose **Subgrade action**
(**Compression only (+normal)** or **Bilateral**). Each generated node receives a
transverse support spring of stiffness $k_i = k_s A_{\text{trib},i}$, where
$A_{\text{trib},i}$ is the sum of one quarter of the area of each attached element
(accounting for rectangular openings and control-line grading). In
compression-only mode, every load combination is solved independently through an
active-set iteration that deactivates tensile (uplifted) soil springs and rejects
full-uplift or collinear-contact mechanisms leaving fewer than three non-collinear
active transverse supports.

Open **Load Cases / Combinations…** and select the **Point loads** tab to add up
to 64 concentrated transverse forces (`FY` on `XZ`, `FZ` on `XY`, `FX` on `YZ`)
and out-of-plane bending moments (`MX`/`MZ` on `XZ`, `MX`/`MY` on `XY`,
`MY`/`MZ` on `YZ`) at local coordinates $(x, y)$ on or inside the rectangle and
outside any opening. Interior point-load coordinates are automatically merged into
the mesh generator's control lines so a mesh node is guaranteed at every point-load
location without polluting the user's manual control-line table. After solving,
choose **Soil bearing pressure** in the contour selector or open **Inspect
Results…** to probe bilinearly interpolated bearing pressures $p(\xi, \eta)$
(matching `MatFoundation.soil_pressure`), inspect active/uplift spring counts in
the status bar, and export nodal tributary areas, bearing pressures and spring
activity flags to CSV.

**Official mat foundation:** choose **File > Examples > Plates (Experimental) >
Official PyNite - Mat Foundation** (`official_mat_foundation`) or search for it
in Browse Examples. This adapts `Examples/Mat Foundation.py` at the pinned
revision: a 50 × 25 ft concrete mat foundation, 1 ft thick (`E = 0.35 × 57√4000 ksi`,
`nu = 0.17`), meshed at 1 ft (`1,200` `Quad` elements, `1,290` nodes) with a
5 × 10 ft rectangular opening `OPNG1` at `(5, 5)` to `(10, 15)` ft, supported on
compression-only Winkler soil springs (`ks = 100 pci = 0.1 kip/in3 = 172.8 kcf`)
with all outer edges free, and loaded at `(10, 10)` ft (`(120, 120)` in) by
`FY = -10 kip` and `MZ = +15 kip-ft` (`+180 kip-in`) in case `D`. The solved
snapshot matches upstream nodal displacements, soil spring reactions, element
centre moments and bilinear soil pressures while passing independent six-component
force/moment equilibrium about the origin (`FY = -10 kip`, `MX = +1,200 kip-in`,
`MZ = -1,020 kip-in`).

**In-plane shear walls, membrane stresses and pier / coupling-beam recovery:**
switch **Mode** in the separate plate workspace to **In-plane shear wall
(membrane)** (requires `Quad` elements; `Rect` elements and transverse soil
subgrade/self-weight are disabled). Out-of-plane translation and all three nodal
rotations are restrained everywhere, isolating pure planar membrane response with
zero artificial drilling-torque leakage and exact six-component global force/moment
equilibrium. Open **Load Cases / Combinations…** to define **Wall supports**
(horizontal support segments pinning in-plane `u, v` translations), **Wall
stories** (horizontal diaphragm lines at elevation `y` spanning `[x_start, x_end]`)
and **Wall story loads** (`Shear (+local x)` or `Axial (-local y)` distributed
evenly across all generated nodes along the named story line). All support and
story coordinates are merged into the mesh control lines automatically.

After solving, switch **Component** between lateral displacement (`u`),
**In-plane vertical displacement** (`v`) and **Membrane Sx / Sy / Txy (element
centre)**. The status bar reports base shear reaction sum, overall wall rigidity
($|V| / d_{\max}$) and the counts of automatically identified **Piers** and
**Coupling beams**. Open **Inspect Results…** to probe natural-coordinate
$(\xi, \eta)$ membrane stresses (`Sx`, `Sy`, `Txy`) and review or export
(**Export Piers / Beams CSV…**) the summed internal pier forces (`P`, `V`, `M`,
`M/(VL)`) and coupling-beam forces (`P`, `V`, `M`, `M/(VH)`), matching PyNite's
`ShearWall` pier and coupling-beam integration conventions.

- **Official PyNite - Masonry Shear Wall with Openings** (`official_shear_wall_basic`):
  adapts `Examples/Shear Wall - Basic.py` (`26 × 16 ft`, `8 in` thick masonry,
  `E = 1,800 ksi`, `nu = 0.17`, `6 in` Quad mesh, `1,152` Quads / `1,315` nodes,
  two `4 × 12 ft` doors and two `4 × 4 ft` windows, pinned base at `y = 0`, `100 kip`
  top lateral shear in `Seismic`). Top lateral drift is `0.0860604 in`, wall rigidity
  is `1,161.97 kip/in`, and base shear reaction sum is `-100 kip`.
- **Official PyNite - Concrete Coupled Shear Wall** (`official_shear_wall_advanced`):
  adapts `Examples/Shear Wall - Advanced.py` (`50 × 25 ft`, `1 ft` thick cracked
  concrete with `f'c = 4,500 psi`, `ky_mod = 0.35`, `1 ft` Quad mesh, `450` Quads /
  `546` nodes, `40 × 20 ft` opening `Opng 1`, `150 kip` roof shear under
  `1.2D+1.0E`). Roof lateral stiffness is `291.171 kip/in` (`3,494.05 kip/ft`);
  piers `P1`/`P3` carry `V = -75.0 kip`, `M = -888.753 kip-ft`, `P = ±43.833 kip`
  (`M/(VL) = 2.370`), pier `P2` carries `V = -150.0 kip`, `M = -750.0 kip-ft`,
  and coupling beam `B1` carries `V = -43.833 kip`, `M = -733.281 kip-ft`,
  `P = +57.353 kip` (`M/(VH) = 3.346`). Note: out-of-plane perpendicular wall
  flanges (`add_flange`) are intentionally excluded because a 3D perpendicular
  flange couples its weak drilling DOF into bending and fails six-component
  equilibrium; the upstream `Shear Wall - Advanced.py` script itself has
  `add_flange` commented out and is planar.

At the source mesh there are **375 Quads and 416 nodes**, total applied normal
force **+245.7 kip**, normal reactions **−245.7 kip**, and maximum displacement
**+0.07569638755 in**. All transverse nodal displacements/reactions and element-
centre moments match a fixture generated from the pinned original ft/lb script.
The source uses G = 0.4E; Quad transverse stiffness derives its shear properties
from E/nu, so independent frame G is neither needed nor enabled here. The
continuous applied moment about global X is 14742 kip-in; centroid loading
at 12 in mesh gives 14774.76 kip-in. The equilibrium check uses the latter actual
load. Refine the mesh to reduce this difference.

The original script also plots/compares raw Quad shear. That output remains
**unverified and disabled** in Brecon; adapting the loading and validated bending
response does not certify it. Source:
[Rectangular Wall - Linear Varying Load.py](https://github.com/JWock82/Pynite/blob/e3a0bbd912b6cf13140f01ca0ed3a2ee55069f45/Examples/Rectangular%20Wall%20-%20Linear%20Varying%20Load.py),
with the existing MIT attribution in `licenses/pynite-examples.txt`.

![Official hydrostatic wall displacement and three clamped edges](docs/assets/screenshots/hydrostatic-wall.png)

![Signed centroid pressure field decreasing towards the top of the tank wall](docs/assets/screenshots/hydrostatic-wall-pressure.png)

![Geometry-owned linear height profile with bottom and top pressures](docs/assets/screenshots/hydrostatic-wall-loading.png)

**Local plate inspection (development after RC4):** choose **Inspect Results…**
or click a material element in the solved plot. The modeless inspector has an
element-centre table and a separate numerical probe. Choose an element and enter
xi/eta from -1 to +1; (0,0) is its centre. The selected element is outlined on
the plot and a cross marks the probe. Pan/zoom gestures do not pick elements,
and clicking inside an opening leaves the current selection unchanged. At a
shared edge, choose the element explicitly to inspect either side.

Read Mx/My/Mxy as moment per unit width in the displayed local axes. Rect also
shows Qx/Qy as force per unit length, recovered from its corrected displacement
polynomial. Quad moment probes use within-element bilinear recovery. Its raw
transverse shear remains unavailable; the separately labelled recovered Q fields
use neighbouring moments and are available only at eligible element centres.
There is no new membrane or combined face-stress result, or corner-peak certification.
Moment/shear contours still show element-centre values when the probe is elsewhere.
The probe/table also distinguish **Applied element pressure** (the actual constant
load used in that cell) from **Target profile pressure** at the probe coordinate.
Both include the selected combination and self-weight and use pressure units;
they need not coincide away from the element centroid.

The inspector follows the workspace's combination and display units without
another solve, retaining the element and natural coordinates for the same
snapshot. It prints local x/y, global XYZ including the recipe origin, and all
three local unit vectors. **Export Element Centres CSV…** writes every centre;
**Export Probe CSV…** writes the selected point with its xi/eta. Both include
units, axes, family/recovery description, case factors, combination, snapshot,
UTC analysis time and model signature. The existing toolbar CSV remains nodal.
Engineering edits and a new analysis clear the table, probe and exports;
display-unit changes retain the accepted snapshot. Closing the inspector clears
the plot marker, and **Inspect Results…** reopens it.

![Separate plate inspector with an off-centre Rect probe, signed resultants and snapshot identity](docs/assets/screenshots/plate-local-inspection.png)

For example, a horizontal plate can use Dead pressure plus self-weight, a Live
pressure case, and Service = 1.0 Dead + 1.0 Live or Ultimate = 1.2 Dead + 1.6 Live.
The primary Plate baseline still uses Dead and its main factor alone.

![Horizontal plate with named combinations and snapshot-labelled moment results](docs/assets/screenshots/plate-load-combinations.png)

![Staged plate load program with named combinations and horizontal self-weight](docs/assets/screenshots/plate-load-program.png)

Version 3 retains `pressure`, `load_case` and `load_factor` as the primary-case
inputs. `additional_pressures` maps other case names to signed canonical kip/in2;
`combinations` maps additional combination names to case-factor maps (`Plate` is
reserved). `self_weight_case` is an existing case or null and
`self_weight_factor` is a positive multiplier. All four new fields are required
in version 3. Version 4 additionally requires `pressure_profiles`: a case-name map
to `{"axis": "x"|"y", "end_pressure": signed canonical kip/in2}`. Omit a case for
uniform pressure. Profiles require existing cases, exactly these two fields and
finite bounded pressures. New fields in legacy versions are rejected. Solved arrays are
not saved in `.pyniteplate` files.

Regression coverage includes independent Navier square-plate deflection and mesh
refinement, a zero-Poisson cantilever strip's closed-form deflection/moment,
equilibrium/sign and plane invariance, clamped/cantilever support
cases, mesh regeneration, persistence, units, undo, stale results and cancellation.
Multi-case checks cover signed/zero superposition in all three planes for both
families, self-weight against an independent Navier reference, off-centre opening
first moments, old-file migrations, reference-preserving renames, cached combination
selection, unit/snapshot preservation and whole-snapshot rejection after a force,
moment or nonfinite failure in any combination.

**Rect recovery correction after RC4:** the published RC4 wheel uses PyNite's raw
Rect resultants. Checks against independent mechanics found opposite bending
signs and excessive twisting coefficients in PyNite 3.0/3.2 recovery. Do not rely
on RC4 Rect moment/shear contours. Quad moments are preferable in that release,
but Quad transverse shear also remains unverified and must not be relied on. Development
1.0.0rc5.dev0 reconstructs the Rect displacement polynomial from its solved local
nodal translations/rotations and differentiates it with isotropic plate laws.
This postprocessing correction does not alter stiffness, pressure loads, nodal
displacements or reactions. Non-unit Rect bending modifiers are rejected during
analysis: the supported engine ignores them in its bending stiffness. Such
recipes can still be opened/previewed/edited; unmodified Rect remains supported.

The common local convention is `Mx=-D(w,xx+nu*w,yy)`,
`My=-D(w,yy+nu*w,xx)`, `Mxy=-D(1-nu)*w,xy` and
`Q=-D*grad(laplacian(w))` in the thin-plate limit, with
`D=E*t^3/(12*(1-nu^2))`. Rect centre recovery follows this polynomial law;
Quad retains the DKMQ bending stiffness with transverse shear flexibility; its
moment output is exposed, while raw Qx/Qy recovery is withheld.
Non-square Navier checks exercise all three moment and both shear components;
manufactured twist/cubic/rigid fields and two-direction zero-Poisson strip checks
verify signs, units and mixed derivatives. XY/XZ/YZ, origins and signed pressure
factors preserve the local resultants.

**Quad shear feasibility (development):** a reproducible test-only comparison
uses 120 × 180 × 0.6 in plates under -1e-7 kip/in², E=3600 ksi. Compare an
independent simply supported Navier solution with separate-plate and coupled
slab solves, plus nu=0 cantilever strips clamped in each local direction.
The coupled case retains an edge beam with E=1e-6 ksi so its directional
stiffness is negligible. Meshes have 24, 96 and 384 Quads in XY/XZ/YZ, with
Service, -2 Reverse and Zero combinations: 36 solves and 108 result records.
Every combination must pass the unchanged independent six-component equilibrium
gate. Navier shear reference truncation is checked at 160 versus 320 terms.

Three recoveries are compared at the same interior element centres: raw engine
shear; `Qx=Mx,x+Mxy,y`, `Qy=Mxy,x+My,y` differentiated from each element's
own bilinear moment field; and those derivatives from a quadratic least-squares
fit to nine neighbouring centre moments. All require a complete 3 × 3 patch for
comparison and exclude centres within 20 in of the outer boundary. The fitted
candidate reduces interior vector L2 error from about 2.8% to below 0.2%; each
finest-mesh component is below 0.3%. Raw shear stays near 58% vector error and
the own-element derivative near 23%. Passing simple cantilever strip checks
does not establish general plate-shear accuracy.

The fitted field is a **research candidate**, with no production output. It
smooths across neighbouring elements and differs from the current unsmoothed
point probe. Missing patches return no value; tests explicitly prevent bridging
a hole or extrapolating to an edge. Boundary/opening recovery, irregular meshes,
stiffness/material jumps, thick plates, curved shells, shear peaks and rotational
frame–shell interfaces still need validation. Quad Qx/Qy remain unavailable in
snapshots, probes, CSV and MCP. This study is separate from the subsequently authorized solver expansion.

![Quad shear feasibility: raw and own-element recovery fail; an interior neighbouring-moment fit converges](docs/assets/screenshots/quad-shear-benchmarks.png)

Reproduce the diagnostic JSON and optional figure with:

```sh
uv run --locked python -B scripts/benchmark_quad_shear.py --output /tmp/quad-shear.json --figure /tmp/quad-shear.png
uv run --locked python -B scripts/test.py test_quad_shear_validation
```

The report's `checks_passed` approves only these bounded research checks;
inspect the recorded error for each method. It does not approve raw shear or
enable the candidate for engineering results.

**Boundary and interface follow-up (development):** a separate test-only study
extends the differentiation candidate to complete contiguous 3 × 3 rectangular
patches, including **one-sided** stencils at boundaries. It fits three moment
components with a quadratic polynomial in scaled local coordinates. A target
must lie in its patch, all nine cells must exist, and every cell must have the
same owner/material/thickness/modifier region. Holes and constitutive jumps are
never crossed. Shared coordinates differing only by floating-point roundoff are
canonicalized within 64 machine-epsilon units of the coordinate scale; the FE
geometry and solution are unchanged. Nonconforming rectangles are rejected.
Regions narrower than three cells, excessive adjacent grading (ratio above 4),
and ill-conditioned stencils return **no shear value**, with an explicit status.
An available stencil alone is not an accuracy certificate.

The study compares separate plates and coupled slabs with a negligible-stiffness
edge beam, uniform and control-line graded meshes, outer boundary rows, a free
square opening, and two zero-Poisson cantilever directions with E increased by
4 and thickness by 1.5 across an interface. It checks signed/zero combinations,
XY/XZ/YZ, all-combination force/moment equilibrium, manufactured quadratic moment
fields and explicit missing-stencil behaviour. The numerical report contains
**63 XY case/mesh/combination records**; axis permutations are separate regressions.

| Bounded comparison | Measured evidence |
| --- | --- |
| Uniform outer boundary rows, 24/96/384 Quads | Recovered vector L2 error decreases 21.91% → 7.62% → 2.61%. |
| Graded outer boundary rows, 42/117/425 Quads | Error decreases 14.27% → 6.48% → 2.46%. Coupled thin-plate limits give the same refinement. |
| Finest whole-domain / interior error | Below 2% / 0.3% for the uniform and graded Navier cases; boundary reference truncation is independently checked at 160/320 terms. |
| Material/thickness interface cantilevers | Same-region stencils reproduce `Q=q(L−coordinate)` within 1e-6 relative L2. A coarse two-column material region has no usable stencil. |
| Opening area means | Integrate the piecewise-constant recovered cell values over exact clipped material patches. The outer corner patch differs by less than 1% from the 13-term Ritz reference on the two finer meshes. |

**Historical sine-reference limit (boundary study):** analytic area means of the independent
Ritz third derivatives change by **0.10%** at the corner, **0.91%** on an outer
strip and about **490%** near the free rim when the basis grows from 11 to 13
terms. The latter two fail the study's 0.5% reference-stability gate. A 17-term
basis breaches the existing conditioning limit of 1e8 and is rejected; that
limit has not been relaxed. Displacement or moment convergence cannot certify
these shear derivatives. Rim/corner peaks, arbitrary irregular/skew/thick/curved
meshes and general frame–shell interfaces still require independent validation.

![One-sided Quad-shear study: outer-edge refinement, unresolved opening reference and missing interface stencils](docs/assets/screenshots/quad-shear-boundaries.png)

[Download the numerical report](docs/assets/quad-shear-boundaries.json). It
separates bounded regression success (`bounded_checks_passed`) from the explicit
**`production_ready: false`** decision. Unconverged opening-reference differences
are diagnostic quantities, not certified errors. Reproduce the study with:

```sh
uv run --locked python -B scripts/benchmark_quad_shear_boundaries.py --output /tmp/quad-boundaries.json --figure /tmp/quad-boundaries.png
uv run --locked python -B scripts/test.py test_quad_shear_boundaries
```

These recovery studies remain outside application imports. The following
independent energy reference resolves selected opening-reference observables;
production recovery and general-interface validation remain open.

**Independent opening-energy reference (development):** minimize the Kirchhoff
bending energy directly on a boundary-fitted rectangular grid, with the opening
removed. This separate test implementation imports neither Brecon nor PyNite.
It assembles conforming tensor-Hermite spaces of two orders: bicubic C1 with
16 local DOFs, and biquintic C2 with 36. Gaussian quadrature integrates the
polynomial energy, consistent pressure and clipped-patch shear means exactly.
The physical energy is
`D/2 integral(w,xx² + w,yy² + 2nu*w,xx*w,yy + 2(1−nu)*w,xy²) − integral(q*w)`.

The outer displacement trace is zero, including its tangential Hermite data;
normal slopes remain free, so the support is simply supported. Opening edges
have no imposed constraints. Shared value/slope data enforce conformity, with
curvature continuity additionally used by the quintic family. See
[Burman, Larson and Hansbo](https://arxiv.org/abs/1911.00239) for tensor-Hermite
plate-space background; this reference uses a boundary-fitted grid and does not
implement their cut-cell stabilization or boundary-enforcement scheme.

Width normalization and Jacobi scaling control the algebra. The **1e8 condition
limit remains unchanged**, with extremal eigen residuals included in its check.
Free-coordinate backward error, energy/work equality and global rigid-force/
moment balance are checked before retaining a solution. No sparse factors or
global stiffness matrices are retained with the compact reference fields.
Independent polynomial energy/interpolation tests, the intact Navier limit,
unit scaling, free-opening support checks and an actual ill-conditioned grid
rejection cover the formulation.

The same 120 × 120 in plate, nu=0.2 and 40 × 40 in free opening is solved on
48/72/96 grids. Two independently refined polynomial families agree on the
three selected area means within the 0.5% reference-stability gate. For the
finest quintic reference under q=−1e−7 kip/in²:

| Material patch (in) | Mean Qx (kip/in) |
| --- | --- |
| Corner: x=0–20, y=0–20 | −1.0002054e−6 |
| Outer strip: x=0–20, y=40–80 | −2.4294629e−6 |
| Near rim: x=20–40, y=48–72 | −9.4180327e−8 |

The largest finest scaled condition is about 5.55e7. The cubic/quintic near-rim
mean differs by about 0.066%; each family's 72→96 change is below 0.1%.
These are **bounded reference-stability checks**, not a corner-peak certificate.
The older sine-reference condition guard and its diagnostic report are preserved.

This resolves the reference ambiguity for those observables, but exposes a
**recovery error**. At actual Quad element centres at least 10 in from every
re-entrant corner, the 72/96 quintic reference difference stays below 0.5%.
The original independent quadratic neighbouring-moment fit gives:

| Quad mesh / elements | Vector L2 error away from corners | Vector L2 error near the free rim |
| --- | --- | --- |
| 10 in / 128 | 11.60% | 59.53% |
| 5 in / 512 | 4.65% | 12.27% |
| 4 in / 800 | 2.85% | 11.57% |

The near-rim comparison additionally restricts centres to x=20–40, y=48–72 in;
L2 norms use the actual cell areas. Its finest reference-mesh difference is
about 0.17%, while recovery still fails the 5% rim gate. Selected mean and
sampled-field convergence do not validate pointwise re-entrant-corner shear,
arbitrary holes, thick/curved meshes or frame–shell interfaces. At that research
checkpoint Quad shear remained unavailable. The later compatible method and
guarded standalone integration are described below; this original report is
preserved as negative evidence.

![Independent opening-energy reference converges while the original quadratic fit fails free-rim recovery](docs/assets/screenshots/opening-shear-reference.png)

[Download the independent opening-reference report](docs/assets/opening-shear-reference.json).
It distinguishes `bounded_reference_observables_ready` from
**`production_ready: false`**, records source hashes, and preserves the failed
recovery gate. Reproduce it with:

```sh
uv run --locked python -B scripts/benchmark_opening_shear.py --output /tmp/opening-shear.json --figure /tmp/opening-shear.png
uv run --locked python -B scripts/test.py test_plate_energy_reference
```

**Compatible, load-equilibrated recovery (research):** the free-rim error above
is corrected for the stated thin-plate benchmarks by fitting one quintic moment
potential `U`, rather than three unrelated moment polynomials:
`Mx=−(U,xx+nu*U,yy)`, `My=−(U,yy+nu*U,xx)`, and
`Mxy=−(1−nu)*U,xy`. The recovered shear is `Q=−grad(laplacian(U))`.
This enforces moment compatibility within an isotropic region. The fit also
satisfies `laplacian(laplacian(U))=q` for the actual affine pressure. On explicitly
identified straight free faces it imposes `Mnn=0` and the effective Kirchhoff
shear condition `Vn=Qn+dMnt/dt=0`.

The inputs are **cell-mean moments**. On the supported Cartesian Quad element,
its bilinear moment field has the same centre value and mean; an actual-element
quadrature check verifies this in XY/XZ/YZ. The fitted smooth polynomial is
integrated over each cell before comparison with that mean. Its value at one
point is not substituted for a different field's mean. No reference solution,
new displacement solve, modified load or modified stiffness enters recovery.

Uniform-pressure patches that already reproduce a compatible quadratic moment
field retain their exact derivative through a lower-degree, **polynomial-exact**
branch. This decision uses the observed moment reproduction residual, not
benchmark answers. Boundary constraints do not overwrite an already exact
discrete polynomial derivative. Other patches use the constrained quintic fit;
the report records which branch was used, the active free faces, local fit
condition, moment-fit residual and constraint backward error. A fit residual or
available stencil alone is not an accuracy certificate.

Patches remain complete 3 × 3 Cartesian cell blocks within one owner/constitutive
region. Supplied free edges must match complete exposed faces; an interior
line or material interface cannot be passed off as a free edge. Non-affine
pressure, insufficient same-region cells, excessive grading and unresolved fits
return no value. Coordinate rounding handles only floating-point aliases. The
field is smoothed recovery, distinct from the unsmoothed element probe.

The unchanged independent opening reference and **5% free-rim gate** give:

| Opening mesh / elements | Original rim vector L2 error | Compatible rim vector L2 error |
| --- | --- | --- |
| 10 in / 128 | 59.53% | 9.72% |
| 5 in / 512 | 12.27% | 3.35% |
| 4 in / 800 | 11.57% | 3.14% |

Both refined meshes now pass the gate; the coarse mesh still fails. On the
finest mesh, error away from reentrant corners is below 1%. The same fixed
comparison regions and cell-area weights are used for both methods, with no
newly dropped cells. Uniform/graded standalone and negligible-edge-beam coupled
Navier checks preserve refinement, with finest outer-row errors below 1%.
The exact nu=0 interface cantilever cut-force check remains within 1e-6 relative
L2. Manufactured quintic/affine-pressure and free-edge fields, SI-like scaling,
signed/zero cases, all planes, missing patches and false-edge rejection are
separate regressions.

![Compatible pressure-balanced recovery passes the refined free-rim target while preserving outer-boundary refinement](docs/assets/screenshots/equilibrated-quad-shear.png)

[Download the compatible-recovery report](docs/assets/equilibrated-quad-shear.json).
Its **`bounded_free_rim_recovery_ready`** flag approves these research cases.
The frozen report retains **`production_ready: false`**: it records the research
checkpoint before product integration. Research helpers and their hashed sources
are preserved unchanged; application code now owns its guarded implementation.
The following standalone workflow is the subsequently verified integration.
Coupled frame–slab shear, general interfaces and corner peaks remain unavailable.

```sh
uv run --locked python -B scripts/benchmark_equilibrated_shear.py --output /tmp/equilibrated-shear.json --figure /tmp/equilibrated-shear.png
uv run --locked python -B scripts/test.py test_equilibrated_quad_shear
```


**Guarded recovered centre shear (development after RC4):** open **Examples >
Plates (Experimental) > Thin Plate - Recovered Centre Shear**, or **Thin Plate
Opening - Masked Recovered Shear**. Run **Analyze**, then choose **Recovered Qx
(centre)** or **Recovered Qy (centre)**. These are smoothed, pressure-equilibrated
fits to neighbouring solved moments, distinct from the disabled raw Quad Qx/Qy.
The availability line gives the accepted/total cell count or the reason the
recovery controls are disabled. Existing moments and displacement remain usable
when recovered shear is unavailable.

| Eligibility | Required scope |
| --- | --- |
| Geometry/material | Standalone rectangular Quad plate, width/height from 2:3 to 3:2, isotropic unmodified bending, nu from 0 to 0.3, thickness/short span no greater than 0.01. XY/XZ/YZ and translated origins retain the same local signs. |
| Mesh | Complete Cartesian 3 × 3 patches; longest cell edge no greater than short span/8. Invalid, incomplete or ill-conditioned patches are unavailable; no fitting across holes. |
| Edges/loading without openings | All four edges simply supported with uniform/affine transverse pressure, or nu=0 with exactly one clamped and three free edges under uniform pressure. Selected combinations and permitted normal self-weight use their actual solved cell pressures. |
| Opening | One centred one-third square hole in a square plate, nu=0.2, thickness/span no greater than 0.005, uniform Cartesian mesh with longest edge no greater than span/24, simply supported outer edges and uniform pressure. Other opening shapes/placements are unavailable. |
| Reentrant corners | Mask centres closer than the larger of span/12 and 2.5 cell edges to a corner, and patches whose bounding box contains a corner. No pointwise peak claim. |
| Main-model frame–slab coupling | Unavailable. Even a pressure-only slab with a finite-stiffness edge beam changes the recovery problem beyond the validated standalone boundary conditions. |

![Native thin-plate recovered Qx with local axes, units and snapshot identity](docs/assets/screenshots/plate-recovered-shear.png)

Blank cell faces mean **unavailable**, not zero. A true zero result remains a
finite value with its own colour. The opening example accepts 464 of 512 cells
at 5 in mesh size and leaves explicit corner/stencil masks. Refine it to 4 in to
compare the available fields; reentrant-corner peaks remain outside scope.

![Native recovered centre shear around a free opening, with unavailable corner cells left blank](docs/assets/screenshots/plate-recovered-shear-masks.png)

**Inspect Results…** adds Recovered Qx/Qy, status and fit-method columns to the
centre table. At xi=eta=0, an accepted cell reports recovered values in force per
length. Moving the probe off-centre reports `centre_only` and no recovered shear;
its within-element moment/pressure probe still works. Missing values display as
**unavailable**. Centre/probe CSV writes blank shear entries, the explicit status,
fit method, recovery method/description, eligibility reason, units and the usual
snapshot/time/signature/combination/axes. Display-unit changes reuse the accepted
snapshot. Engineering edits or a new analysis clear it. Reverse and zero-load
combinations retain their signs and masks.

Independent production-path checks include Navier shear/refinement, actual
triangular pressure along both axes, the converged opening energy reference,
nu=0 cantilever cut forces, normal gravity and signed/zero cases. The bounded
opening rim stays below the unchanged 5% error target at 5 and 4 in mesh sizes.
These checks validate the stated observables and geometry, rather than arbitrary
plate geometry or design limits.

**Finite frame-interface rejection:** an independent Levy thin-plate solution
adds the actual torsional edge-beam energy and reduces to Navier when GJ=0.
For GJ/(D × width) = 0.1, 1 and 10, merely masking beam-contact cells gives
refined recovered-vector errors of about 5.24%, 24.17% and 35.06%; each worsens
from the coarser mesh. Thus contact-cell masking is insufficient. Main-model
contours keep recovered-Q choices disabled, and surface CSV/MCP rows include
empty/null values with the reason that coupled shear is unvalidated. MCP
`read_results(kind="surface_elements")` includes `shear_recovery` method, sample,
eligibility, counts, reason and status counts; it does not imply that the separate
plate workspace is MCP-controlled. Existing coupled moments/stresses retain
unsmoothed centre/probe values and the full equilibrium acceptance gate.

**Opening benchmark:** a 120 × 120 in plate, thickness 0.6 in, E=3600 ksi,
nu=0.2, simply supported outer edges and a centred 40 × 40 in free opening,
under -1e-7 kip/in². A separate Rayleigh–Ritz reference integrates the Kirchhoff
bending energy over the outer rectangle minus the opening, using odd double-sine
functions and analytic integrals. It imports neither Brecon nor PyNite. The
intact-domain limit reproduces Navier. Increasing the reference from 11 × 11 to
13 × 13 modes changes the chosen deflections and patch means by less than 0.2%;
conditioning and residuals are checked separately from FE comparisons.
The energy formulation follows [the plate-energy derivation, equations 5.9–5.11](https://dspace.lib.cranfield.ac.uk/bitstream/1826/125/2/sherarphd.pdf);
[Li et al.](https://doi.org/10.32604/cmes.2022.021340) describe cutout-domain energy subtraction.
The implementation here is a static reference, not that paper's vibration solver.

Both Quad and corrected Rect meshes use sizes 20, 10 and 5 in (32, 128 and 512
elements). Fine-mesh deflections at (40,60) and (20,60) are within 0.5% of the
reference; area-weighted mean Mx/My/Mxy on the material patch `[0,40] × [0,40]`
are within 1.5%. Successive deflection changes shrink, patch-moment error reduces,
and net pressure/reaction equilibrium is checked. These are test tolerances for
this thin symmetric case, not universal accuracy guarantees. No pointwise
opening-corner stress, general/off-centre/multiple opening, orthotropic,
thick-plate or curved-shell certification is implied.

![Independent centred-opening plate refinement checks](docs/assets/screenshots/plate-recovery-benchmarks.png)

Reproduce the numerical record and figure with:

```sh
uv run --locked python -B scripts/benchmark_plate_recovery.py --output /tmp/brecon-plate-benchmarks
uv run --locked python -B scripts/test.py test_plate_recovery
```

Mesh-specific checks:

```sh
uv run --locked --extra mcp python -B -m unittest discover -s tests -p '*mesh*.py' -v
uv run --locked --extra mcp python -B -m unittest discover -s tests -p '*plate*.py' -v
node tests/mesh_viewport.spec.cjs
```

The optional browser check uses an installed Playwright (`PLAYWRIGHT_MODULE` can
point to it) and writes screenshots under `/tmp/pynite-mesh-qa`. It checks real
generator geometry, nonblank desktop pixels, fit/orbit and bounded rebuilds.

### Experimental Curved Shells

Post-1.0.0rc4 development adds **Tools > Curved Shell Analysis (Experimental)…**
(`ShellWorkspace`). It is a separate, modal axisymmetric `Quad3D` curved-shell
workspace — preserving the main frame project and its unsaved work — also
reachable from **Tools > Surface Meshing (Experimental)** via **Analyze curved
shell** (`transfer_curved_mesh`) and from **File > Examples > Curved Shells
(Experimental)** or **File > Browse Examples**. No additional dependencies are
required beyond the standard desktop runtime.

| Shape (`key`) | Shape parameters | Geometry-owned rings | Local `+z` normal |
| --- | --- | --- | --- |
| **Cylinder** (`cylinder`) | `radius`, `height`, `num_elements` (`0` = auto) | `Bottom`, `Top` | Radially outward (`+r_out`) |
| **Cylinder ring** (`cylinder_ring`) | `radius`, `height`, `num_elements` | `Bottom`, `Top` | Radially outward (`+r_out`) |
| **Conical frustum** (`frustum`) | `large_radius`, `small_radius`, `height` | `Top rim`, `Bottom rim` | Radially outward and `-axis` |
| **Annulus** (`annulus`) | `outer_radius`, `inner_radius` | `Outer rim`, `Inner rim` | `-axis` |
| **Annular ring** (`annulus_ring`) | `outer_radius`, `inner_radius`, `num_quads` | `Outer rim`, `Inner rim` | `-axis` |
| **Annular transition ring** (`annulus_transition`) | `outer_radius`, `inner_radius`, `num_inner_quads` (`4 × count` Quads) | `Outer rim`, `Inner rim` | `-axis` |
| **Circular bin with conical hopper** (`bin_hopper`) | `radius`, `hopper_radius`, `shell_height`, `hopper_height` | `Springline`, `Top rim`, `Hopper outlet` | Outward on both cylinder and hopper (`-axis` component on hopper) |

**Mesh generation, element budget and local normals:**

- The curved-shell solver enforces its own dedicated budget of **`MAX_SHELL_ELEMENTS = 6,000`**
  `Quad3D` elements (validated before allocation via `estimate_shell_elements`),
  while the surface-catalog preview retains `MAX_MESH_ELEMENTS = 1,600`.
- Composite `bin_hopper` shells match the cylinder's circumferential divisions to
  the frustum's outer rim (`num_quads_outer`) and merge duplicate springline
  nodes with an `O(N)` spatial-bucket merge (`tolerance = 1e-7 × max(1, radius,
  shell_height, hopper_height)`), matching `FEModel3D.merge_duplicate_nodes`
  without quadratic runtime. All meshes generate at zero, translate to `origin`
  afterward, preserve `kx_mod`/`ky_mod` on every element, and pass
  `shell_quality()` (finite coordinates, edge lengths `>= 1e-8 in`, edge ratios
  `<= 20`, planar faces within `1e-7 × span`, and strictly positive 2 × 2
  Gauss-point Jacobians).
- Local element normals (`quad.T()[2, :3]`, consistent across revolution axes
  `X`, `Y`, `Z`): `Cylinder`/`Cylinder ring` (`s in [0, +H]`) point radially
  outward with `x_local = -e_circ`, `y_local = -e_axis`; `Conical frustum`
  (`s in [-H, 0]`, large rim at `0`, small rim at `-H`) points radially outward
  and `-axis` with `x_local = -e_circ`, `y_local` down the slant toward `-axis`;
  `Annulus`/`Annular ring`/`Annular transition ring` (`s = 0`) point along
  `-axis` with `x_local = -e_circ`, `y_local = -r_out`. On `bin_hopper`, positive
  pressure pushes outward on both the cylindrical wall and conical hopper (and
  downward on the sloping hopper wall).

**Geometry-owned ring supports:**

Supports belong to named geometric rings (never generated node IDs) and are
reapplied cleanly whenever the mesh is refined. Every ring chooses from five
boundary conditions (`RING_SUPPORT_TYPES`):

- **Free:** all 6 DOFs unrestrained (`DX, DY, DZ, RX, RY, RZ` free).
- **Pinned:** all 3 translations fixed (`DX = DY = DZ = 0`); rotations free.
- **Clamped:** all 6 DOFs fixed (`DX = DY = DZ = RX = RY = RZ = 0`).
- **Radial roller:** axial (`u_s = 0`) and circumferential (`u_theta = 0`)
  translations fixed; radial expansion (`u_r`) and rotations free. Enforced
  through an exact sparse orthonormal nodal basis so even odd circumferential
  divisions work without axis-aligned nodes.
- **Axial roller:** transverse-plane translations (`u_r = u_theta = 0`) fixed;
  axial translation (`u_s`) and rotations free.

Rigid-body restraint rank (`< 6`) is checked before solving; weak drilling
rotation never substitutes for physical supports.

**Axisymmetric loading, vertical self-weight and combinations:**

- Define up to **32** named pressure cases (`PRESSURE_KINDS`):
  - **`uniform`:** constant normal pressure along `+local z`.
  - **`hydrostatic`:** normal pressure `fluid_density × (fill_level - s)` along
    the revolution axis, with boolean `clip_zero` (`True` clips negative head
    above `fill_level` to `0`; `False` keeps signed linear pressure).
  - **`linear_axial`:** linear pressure from `start_pressure` at `s_min` to
    `end_pressure` at `s_max` (requires axial shell height; rejected for flat
    annuli).
- The primary `load_case` and `load_factor` define the built-in **`Shell`**
  combination; up to **31** additional named combinations (32 total) support
  signed and zero case factors. Renaming a pressure case propagates cleanly to
  `load_case`, `combinations`, and `self_weight_case`.
- **Self-weight:** optional global `-Y` gravity (`self_weight_case`, positive
  `self_weight_factor`) is permitted **only when `axis == "Y"`**, applying
  `-rho × thickness × self_weight_factor` split consistently into normal element
  pressure and corner-area-weighted tangential nodal forces. Non-vertical axes
  (`X` or `Z`) reject self-weight because transverse gravity introduces
  asymmetric weak-drilling imbalance.
- Materials are strictly elastic with derived `G = E / [2(1 + nu)]`; independent
  `shear_modulus` (`G`) and steel yield strength `fy` are rejected.

**Analysis, visualization, inspection and `.pyniteshell` persistence:**

- **Analyze** runs in a cancellable isolated process (`shell_analysis_child`),
  caching element stiffness/recovery operators and solving with sparse LU
  (`splu`) and precomputed unit-pressure fixed-end reactions (`FER`). Switching
  solved combinations via `select_shell_combination` requires no re-solve.
- View results in **3D Shell Contour** (with deformed overlay) or **2D
  Meridional Profile** (`meridional_profile`, plotting `u_r`, `u_s`, `u_mag`,
  `Mx`, `My`, `Mxy`, `Sx`, `Sy`, `Txy`, or `pressure` versus axial coordinate
  `s` grouped by shell part).
- Modeless **Inspect Results…** (`ShellInspector`) evaluates bilinear
  natural-coordinate probes $(\xi, \eta) \in [-1, 1]^2$ directly from the
  compact 4-corner snapshot (global `XYZ`, radius `r`, axial `s`, local unit
  axes, `Mx/My/Mxy`, `Sx/Sy/Txy`, applied and target pressure, and the withheld
  shear note), provides a sortable element-centre table, and writes
  provenance-stamped CSV via `write_shell_probes_csv` and
  `write_shell_nodes_csv`.
- Save/Open uses strict **`.pyniteshell` v1** JSON (`format: "pynitegui-curved-shell"`,
  `version: 1`, `units: "in-kip"`). Display-unit switches (`imperial`, `si`,
  `si_mm`, `imperial_ft`) and unit undo/redo retain the active solved snapshot;
  engineering edits clear stale results and inspection panels.

**Engineering scope and limitations:**

- **Strict unrelaxed six-component equilibrium gate:** every solved combination
  must pass independent 6-component global force and moment balance about
  `origin` (`FORCE_TOLERANCE = 1e-8 kip`, `MOMENT_TOLERANCE = 1e-6 kip-in`,
  `RELATIVE_TOLERANCE = 1e-7`). One failed combination rejects the entire
  snapshot.
- **Axisymmetric scope (PyNite `Quad3D` weak drilling stiffness):** PyNite's
  `Quad3D.ke_b()` places a grounded diagonal weak-drilling spring
  (`ke_rz = min_rot_diag / 1000`) at each corner's local `rz`. Under axisymmetric
  pressure, flat-annulus normal loading, and vertical (`axis == "Y"`)
  self-weight, `rz_local = 0` by symmetry and equilibrium closes to `< 1e-9`.
  Under asymmetric lateral loading (such as `cos(theta)` wind or lateral top
  shear) or horizontal-cylinder `-Y` self-weight, global beam-bending rotations
  align with side-wall element normals (`rz_local != 0`), leaking moment to
  ground proportional to element count (`O(N)` — worsening under mesh
  refinement). Brecon keeps the equilibrium gate unrelaxed, restricts curved
  shells to axisymmetric loading and vertical self-weight, and regression-tests
  rejection of asymmetric wind drilling imbalance.
- **Withheld raw Quad shear and separate resultants:** raw `Quad3D` transverse
  shear `Qx/Qy` remains withheld (`shears = None`, UI item disabled with
  `QUAD_SHEAR_LIMITATION`) because PyNite's raw Quad shear fails the independent
  thin-plate Navier refinement benchmark. Bending moments (`Mx/My/Mxy`,
  force-length per unit length) and membrane stresses (`Sx/Sy/Txy`, tension
  positive) are reported separately; combined shell face stresses, geometric or
  material nonlinearity, main-model curved-shell coupling, and MCP shell
  automation remain outside this workspace.

**Official Circular Bin (#18/20) and analytical benchmarks:**

- **Official PyNite - Circular Bin with Conical Hopper** (`official_circular_bin`):
  adapts `Examples/Circular Bin with Conical Hopper.py` (`7.5 ft` = `90 in`
  cylinder radius, `1.5 ft` = `18 in` hopper outlet radius, `20 ft` = `240 in`
  shell height, `10 ft` = `120 in` hopper height, `0.25 in` steel with
  `E = 29,000 ksi`, `nu = 0.3`, `rho = 490 pcf`, `6 in` = `0.5 ft` mesh size).
  Topology: **`2,610` Quads** (`450` Frustum + `2,160` Cylinder), **`2,646`
  merged nodes**, **`54` pinned springline supports** at `Y = 0`. Under
  **`1.4F`** hydrostatic water pressure (`62.4 pcf × (20 ft - Y)`):
  - Peak displacement `|u|max = 0.0160382 in` (outward `u_r max = 0.0137117 in`).
  - Vertical reaction sum `Sum RxnFY = +353.398 kip` (matching exact continuous
    open-bottom fluid weight `+354.040 kip` within `-0.181%` chord
    discretization).
  - Outward springline radial reaction sum `+157.414 kip` (`+2.915 kip/node`).
  - Cylinder hoop stress `Sx` up to `4.236 ksi` (frustum `Sx` `1.718–5.131 ksi`,
    `Sy` `0.232–2.840 ksi`).
  - Displacements and reactions match the pinned upstream `ft-lb` script to
    `< 1e-12 in` and `< 1e-10 kip` (`Quad3D.Cm()` derives `G` internally, so
    upstream `G = 11,200 ksi` vs derived `11,153.85 ksi` has zero effect).
- **Curved Shell - Pressurized Barlow Cylinder** (`shell_barlow_cylinder`):
  `R = 60 in`, `H = 120 in`, `t = 0.5 in`, `E = 29,000 ksi`, `nu = 0.3`, `32`
  circumferential Quads, `Radial roller` bottom support, `p = 0.01 ksi` internal
  pressure. Closed-form Barlow membrane solution `Sx = pR/t = 1.2000 ksi` (FE
  `1.1942 ksi`, `-0.48%` chord) and `u_r = pR^2/(Et) = 0.0024828 in` (FE
  `0.0024708 in`, `-0.48%`), axial stress `Sy ~ 0 ksi`, converging at `O(h^2)`
  across `16 / 32 / 64` divisions (`-1.92% / -0.48% / -0.12%`).
- **Curved Shell - Clamped Annular Plate** (`shell_annular_plate`): `a = 60 in`,
  `b = 20 in`, `t = 1.0 in`, `E = 3,600 ksi`, `nu = 0.3`, `5 in` mesh (`200`
  Quads), `Clamped` outer rim and `Free` inner rim under `q = 0.001 ksi` normal
  pressure. Roark/Timoshenko closed-form inner-rim deflection `w(b) = 0.466455 in`
  (FE `0.469536 in`, `+0.66%`; refines to `+0.31%` at `3 in` mesh), vertical
  reaction sum `+9.9476 kip` (continuous `+10.0531 kip`, `-1.05%`).
- **Conical frustum refinement:** uniform pressure on a pinned-top frustum
  (`R2 = 60 in`, `R1 = 20 in`, `H = 60 in`, `t = 0.25 in`) converges monotonically
  at `12 / 6 / 4 in` mesh sizes to the analytical vertical resultant and
  mid-frustum meridional/hoop membrane stresses below `1%`.

Curved-shell test commands:

```sh
uv run --locked python -B scripts/test.py surfaces
uv run --locked python -B -m unittest -v tests/test_shell_model.py tests/test_official_shell.py tests/test_qt_shell_workspace.py
```

### Optional MCP Automation

MCP `settings/set` accepts `analysis_method: "linear" | "p_delta" | "iterative"`
(plus iterative controls `iteration_limit`, `load_steps`, `member_tolerance`,
`translation_tolerance`, and `rotation_tolerance`). Read the schema
before editing. `run_analysis` uses this saved choice and returns
`unsupported_analysis` for P-Delta models containing unsupported entities.
`analysis_status.snapshot` and `read_results` include `analysis_method` and
`method_label`, alongside the snapshot identity. Poll normally until the job stops.

Install the optional extra and launch with it from the repository:

```sh
uv sync --extra mcp
uv run --extra mcp brecon
```

A normal installation needs no MCP/server packages. **Tools > Automation Server**
opens a native panel for this project window. The server starts off; choose a
port (default 8765), then **Start**. It binds only `127.0.0.1` and uses the official
MCP Python SDK's Streamable HTTP transport at `http://127.0.0.1:8765/mcp`.
Missing dependencies and occupied ports appear in the panel without installing
anything automatically. Use a separate port for each project window.

Use **Copy configuration** for clients accepting the common `mcpServers` format,
or copy the endpoint into a client's Streamable HTTP settings. **Require token**
starts checked. With it checked, clients need an `Authorization: Bearer <token>`
header; copy the token after Start. For example (replace the placeholder with the
copied token; use the actual port):

```json
{
  "mcpServers": {
    "Brecon": {
      "url": "http://127.0.0.1:8765/mcp",
      "headers": {"Authorization": "Bearer <copied-token>"}
    }
  }
}
```

For a connection that needs no token updates, stop the server, uncheck **Require
token**, then Start again. This preference is remembered in the app settings across
GUI restarts. The checkbox can only change while the listener is stopped. In this
mode no token is generated, Copy token is disabled and Copy configuration includes
only the URL. An LM Studio entry can then remain:

```json
"pynite": {
  "url": "http://127.0.0.1:8765/mcp"
}
```

Recheck **Require token** while stopped to restore authentication. When required,
every start generates a new token; tokens are never persisted. The panel masks the
token and logs only fixed request names/status codes, omitting arguments, model
values, paths and credentials. Status shows the last accepted
request and its count, rather than claiming a persistent client connection.
Closing the panel leaves the server running; **Stop** or closing the project
window stops access. Stop invalidates queued commands immediately. A solve already
started continues under the normal GUI controls; cancel it separately.

**MCP mode** gives the server exclusive control of this project while it runs.
Use the button in the status bar or Automation Server panel; it stays disabled
until the server is running. Entering switches to Select, cancels drawing and
discards unapplied inspector inputs without changing committed model data.
Finish any open modal editing dialog before entering. Menus, toolbars, canvas,
model/results panels and manual shortcuts are locked, while model updates and
solver progress still appear. MCP commands can edit/analyze without the normal
editor-busy check in this mode; tool permissions and session/revision guards still
apply. `read_model` reports `mcp_mode` so clients can see who controls the editor.

Click **Leave MCP mode** in the status bar or panel to return to manual control.
The Automation Server panel remains available for permissions, cancellation via
the client, and Stop. Stopping the server or losing its listener automatically
unlocks the editor. Closing the panel leaves MCP mode active, with the status-bar
release button available. Closing the project window releases the lock before
the normal cancellation and unsaved-change prompt. This mode is per-window,
starts off and is not saved in project files. Ordinary manual controls return
with their current result/analysis availability intact.

Both a permission group and its individual tool switch must be enabled. Model
and result reads start enabled; edits and analysis start disabled. Switches take
effect during discovery, on every call and again before GUI-thread dispatch.
The server always rejects non-loopback peers and invalid Host/Origin headers.
When Require token is checked, it also rejects missing, incorrect or duplicate
authorization headers. Token-free mode retains tool permissions, MCP mode and
revision/session checks. Requests are limited to 1 MiB,
batches to 512 KiB/500 operations, and the GUI queue to 64 commands. Queued
commands time out after 30 seconds; read the current model before retrying a
mutation whose response was lost.

| Tool | Behavior |
| --- | --- |
| `read_model` | Canonical project JSON, session ID and revisions. Exact schema included by default, even for empty collections; use `include_schema: false` to omit it after learning the fields. |
| `read_schema` | Current 2D/3D field types/defaults, support semantics, units, validation rules and valid batch examples. Requires the current session. |
| `read_units` | Display unit definitions and conversion factors. Requires the current session. |
| `apply_batch` | Validate the complete batch, update the GUI and create one undo step. Requires session and expected automation revision. |
| `run_analysis` | Start the existing background solver and immediately return its job ID. Poll `analysis_status` until `running: false`, then check state/error before reading results. Requires session and expected revision. |
| `run_modal_analysis` / `read_modal_results` | Separate explicit-mass frame vibration job and paginated frequency/shape/mass-source results; see Vibration Modes. |
| `run_pushover_analysis` / `read_pushover_results` | Separate first-order steel job and checked accepted-step results; inspect complete/termination and distinguish Partial from Current. See Steel Pushover. |
| `analysis_status` | Read the latest job's state, phase, identity and snapshot. Static jobs expose `available_combinations`, modal jobs `available_modes`, and steel jobs `step_range`. Optional job ID rejects replaced jobs. |
| `cancel_analysis` | Cancel the identified running job through the existing cancellation workflow. |
| `read_results` | Read paginated `nodes`, `members`, `joint_springs`, `surface_elements`, `active_states`, or `iterations` report rows with snapshot ID, units and current/stale analysis state. Supports solved combination, offset and limit (1–1000). |

The MCP reference resource `brecon://automation/reference` also documents both
dimensions. Tool descriptions name the exact support/member/load fields and direct
clients to the schema before editing. Since clients may not pass resources into a
model's context automatically, `read_model` includes the schema directly and
`read_schema` exposes it as a normal model-callable tool.

The GUI owns one project session per open window; it is not a chat/client session.
There are no create/list-session tools. Call `read_model` without a session ID,
inspect its `schema`, and use `read_schema` for examples. Later model reads may use
`include_schema: false` to reduce response size. Use the returned `session_id` for
subsequent calls and its `revision`
as `expected_revision` for edits/analysis. Opening another project changes the
session; unknown or old IDs return `stale_session`. Discover the new ID with
`read_model` instead of inventing one. Intervening GUI edits, undo/redo and display-unit changes invalidate the
expected revision. Engineering edits clear the active result; display-unit changes
preserve its snapshot identity and convert its report values. Failed or cancelled
reruns can retain previous results, so inspect `analysis_state` before treating a
snapshot as current. Supply `snapshot_id` to reject a replaced snapshot. Responses use
`{"ok": true, "data": ...}` or `{"ok": false, "error": {"code": ..., "message": ...}}`;
MCP tool errors also set `isError`. Remote analysis failures populate Model Findings
and job status without opening a warning popup.

Analysis starts asynchronously. Retain the returned `job_id` and poll
`analysis_status(session_id, job_id)` until `running` is false. Inspect `state` and
`error`; read results after a successful Current state. `phase` is human-readable
progress text, not a fixed enumeration. A replaced job returns `unknown_job`.
Select a result combination from `available_combinations` in status; omit the
combination to use the snapshot default. Model-defined combination names/factors
are also available in `read_model.model.combinations`. Static, modal and steel
workflows retain their own latest snapshot; status identifies the latest job.
There is no historical snapshot store or enumeration. Steel Partial histories
are readable checked prefixes, with `complete=false`; they do not establish the
full planned response. See the separate Steel Pushover contract below.

Batch inputs use canonical inch-kip units, degrees for angles and member fractions
for load positions. Ordinary supports are fields on nodes. Spatial `surface_supports` is a separate
geometry-owned outer-edge map; `put` replaces the whole map for that surface,
and surface deletion requires removing its dependent support/pressure maps in
the same batch. `put` merges existing entity
fields or creates an entity using its normal defaults; `delete` requires explicit
dependent-reference updates in the same batch. Numeric material/section edits clear
preset/catalog provenance unless explicitly supplied. Project validation runs once
after all operations, so a rejected batch creates no partial changes or undo step.
Operation-local failures include `error.operation_index`, a zero-based position
in the submitted operations list (including SDK argument validation when an item
has the wrong type). Whole-batch size/reference/constraint failures omit the index
because several cooperating operations may cause or resolve them. Every failure
leaves the model and undo history unchanged; correct the batch and resubmit it.

For example, after obtaining the current session and revision:

```json
{
  "session_id": "<read_model.session_id>",
  "expected_revision": 7,
  "operations": [
    {"op": "put", "collection": "nodes", "key": "N2", "value": {"x": 480}},
    {"op": "put", "collection": "load_cases", "key": "Wind"},
    {"op": "put", "collection": "combinations", "key": "Service", "value": {"Wind": 1}}
  ]
}
```

Entity collections are `nodes`, `members`, `loads`, `materials`, `sections`,
`joint_springs` and `combinations`; cases use `load_cases` with no value. For
`settings`, use `op: "set"` and a value containing only `unit_system`, `grid`,
`default_material`, `default_section`, `default_load_case`, `self_weight_case`,
`self_weight_factor`, `analysis_method`, `iteration_limit`, `load_steps`,
`member_tolerance`, `translation_tolerance` or `rotation_tolerance`. Spatial
projects also support `surfaces`, `surface_pressures` and `surface_supports`
collections and `settings.surface_analysis_enabled`. Surface `put` merges recipe fields and nested
recipe-local material fields; generator `parameters`, control lists and openings
replace whole values. Copying a full `read_model` recipe is supported; its fixed
format/version/unit metadata must remain valid. The schema describes all seven
generators, exact defaults, fields, pressure normals and mesh budgets.

Pressure-map `put` uses a surface ID as key and replaces its complete
`{case: pressure}` map, in canonical **kip/in2** regardless of display units.
Deleting a surface or load case requires explicit pressure-map cleanup and other
reference updates in the same batch. No dependent assignment is silently dropped.
For example, in an existing matching 3D frame (with a `Gravity` case):

```json
[
  {"op":"put","collection":"surfaces","key":"Floor1","value":{
    "plane":"XZ","origin":[0,144,0],"parameters":{"width":240,"height":180},
    "mesh_size":60,"thickness":6}},
  {"op":"put","collection":"surface_pressures","key":"Floor1","value":{"Gravity":0.001}},
  {"op":"set","collection":"settings","value":{"surface_analysis_enabled":true}}
]
```

This is the `operations` array for `apply_batch`; include the current session and
expected revision. Positive XZ pressure acts in -Y. Coupled batches require only
rectangular Quad surfaces and a conforming connected interface. Edit frame nodes,
mesh placement/controls, cases and assignments together when they depend on each
other. Alternatively stage geometry with coupling disabled, then enable it in a
complete valid batch. Existing geometry-only analysis guards remain in force.
Surface editing uses the same Model edits group/tool switch, revision/session
checks, GUI dispatch and one-step undo as other batch edits. Native MCP mode also
applies. Multistorey regressions check two slabs at separate levels, symmetric
base load transfer, combinations, refinement and frame/slab self-weight.

Model reads expose the entity fields for each project's 2D/3D dimension. Active
input drafts, gestures and editing dialogs block remote edits/analysis. Drawing
mode also blocks them: switch to Select mode first. `editor_busy` identifies the
blocker and how to finish/cancel it. The automation panel, read-only fields and
inputs in another project window do not count as unfinished model input. Accepted
edits follow the existing live-recalculation preference, including automatic solves
when live mode is enabled. Analysis progress/cancellation uses the existing isolated
worker and preserves previous results on failure/cancellation.

There are no arbitrary Python/shell execution, project file-management or separate
REST tools. The user opens and saves files normally. Optional viewport capture
remains a follow-up. The server controller and command bridge use only base desktop
imports; optional SDK/HTTP imports occur on Start. The HTTP thread queues commands
onto Qt's main thread, where permissions, session and revision are checked before
using the existing undo/analysis/report workflows.

Automation tests cover base imports without optional packages, missing-extra
messages, lifecycle/port conflicts, token rotation, HTTP authentication/Host/Origin
validation, request limits, permission revocation, queued cancellation, GUI-thread
dispatch, atomic edits/undo, stale revisions/sessions, result pagination and live
wire analysis success/cancellation. Install the extra to include SDK wire tests:

```sh
uv run --extra mcp python -B -m unittest discover -s tests -p 'test_qt_automation*.py'
```

### Optional Live Recalculation

Manual **Analyze (F5)** is the default in every window. Enable **Live
recalculation** in the Analysis toolbar or Edit menu to solve 750 ms after the
last completed engineering edit, including undo/redo. Unapplied inspector/table
drafts, selection and unit changes do not schedule new solves. Enabling it with
an unsolved nonempty model schedules that model; a valid snapshot is not rerun.
Live mode waits while a dialog, drawing mode, pointer gesture or modified numeric
editor is active. A completed automatic snapshot also waits before refreshing
the canvas; intervening engineering edits discard that deferred snapshot.

Automatic solves use the same isolated worker and cloned model as manual
analysis. An edit during an automatic solve cancels it and queues the latest
revision after cleanup and debounce. A manual solve is allowed to finish, but
its outdated reply is rejected before the queued solve starts. Pending, current,
failed and cancelled states are shown in Results. Automatic failures populate
Model Findings without opening a warning popup or retrying until another edit.

The stop button cancels a pending or running solve and waits for a new edit or
explicit Analyze. Switching live mode off cancels an automatic solve and clears
its queue; it leaves a manual solve running. Closing clears pending work before
the normal worker cleanup and unsaved-change prompt. Live mode is a per-window
editing preference and is not stored in project files. For large models, leave
it off and use Analyze when ready.

### Platform Checks

- macOS: the user reported successful operation on 2026-10-09. This is a smoke
  test, not an independently reproduced installation or full regression run.
  The supplied diagnostics show Qt 6.11.2 / Cocoa, a MetalSurface, and a ready
  WebGL 2.0 viewport using ANGLE's Apple M4 Max Metal renderer. Startup and
  next-launch preferences are auto, with platform defaults and no requested
  backend overrides. This records a working hardware-rendering path on that Mac;
  the macOS version, installation steps and individual workflows remain unrecorded.
- Linux: native NVIDIA/Wayland rendering and desktop interactions have been
  checked on the development host; backend-specific recovery is documented below.
- Windows: installation and native rendering checks remain pending.

## Spatial Frames

Use **File > New 3D Frame** for a new spatial project. **File > Examples > 3D Frames**
includes **3D Cantilever - Biaxial Bending and Torsion** and
**3D Space Frame - Gravity and Wind**. **Examples > Trusses > 3D Truss Tripod - Joint Load**
provides a pin-jointed spatial benchmark. **Examples > Slabs** contains the single-floor
and three-storey coupled slab examples.
The existing New command still creates a 2D project. Dimensions never change
implicitly. Use **File > Create 3D Copy** to convert an existing 2D definition into
an independent, unsaved 3D window; the original geometry, undo history, file and
result snapshot remain untouched. Save the copy to its own file and analyze it
again. Closing the source window does not close the copy.

- Conversion places the original XY geometry at the entered global Z offset.
  **Preserve planar constraints** (default) explicitly fixes DZ/RX/RY at every
  node and preserves the original global DX/DY/RZ restraints and springs. These
  are real, editable custom supports, not hidden solver stabilization, and retain
  the original in-plane linear response.
- **Use spatial supports** removes the planar adapter constraints: free nodes
  have six free directions, pins restrain XYZ translations, fixed supports
  restrain all six directions, rollers remain global Y-only, and custom supports
  keep only their explicitly defined in-plane restraints/springs. Review supports
  before analysis; a planar truss or Y-only-supported frame may be unstable out
  of plane. No missing stiffness is silently restrained.
- IDs, assignments, material/section provenance, units, grid, cases/combinations,
  load fractions/intensities and self-weight settings are copied. Angled and
  member-local planar forces become global spatial azimuth/elevation forces with
  the same actual XY components, including on reversed/vertical members. Generated
  self-weight is regenerated, not duplicated; member roll starts at zero.
- Frames, including local RZ hinges and DX/DY end releases, and axial-only trusses
  can be converted. Conversion preserves every connection release. Redundant planar truss
  moment flags become the spatial axial-only type. Conversion copies definitions,
  not analytical results, and does not infer new joints at crossings.

- The central viewport uses bundled Three.js and Qt WebEngine, offline. Drag to
  orbit in Select mode, use Pan for translation, and wheel to zoom. Fit and the
  isometric/front/top/right/back/bottom/left camera presets reframe the model.
- The lower-right orientation gizmo rotates with the camera. Click a signed axis
  to animate to that view while preserving the current zoom and orbit center;
  **ISO** restores the isometric fitted view. The native view selector follows
  gizmo choices and shows **Orbit** during free navigation. With the gizmo focused,
  X/Y/Z select positive axes, Shift+X/Y/Z select negative axes, and Home restores
  isometric. This uses the bundled Three.js r180 `ViewHelper`, under its MIT license.
- In Member mode choose an XY, XZ or YZ work plane and its perpendicular offset.
  Two clicks draw a snapped member. Existing picked nodes take priority over the
  work plane, allowing connections between different planes. Escape cancels a
  pending member. Add Node opens exact XYZ entry; Model Tables can define complete
  node/member connectivity numerically. All engineering edits support undo/redo.
- In Select mode, enable **Move nodes**, choose **XY**, **XZ** or **YZ**, then drag
  a node sphere. Only the two in-plane coordinates move; the perpendicular
  coordinate stays at that node's original value, independently of the drawing
  offset. The preview grid temporarily follows this plane through the node.
  In-plane coordinates snap to the canonical model grid in every unit preset.
  Clicks still select; dragging empty space still orbits. Box select takes priority
  and the two explicit toggles are mutually exclusive; Shift-drag still starts a box.
  Escape, lost pointer capture, camera/viewport changes or an incoming model redraw
  cancel the preview without changing the project. An edge-on work plane shows
  feedback instead of guessing coordinates; choose its matching front/top/right view.
  Preview hides analytical overlays, loads and local-axis arrows until release or
  cancellation. Release validates one atomic move and one undo command; duplicate
  node positions and zero-length members are rejected without dropping results.
  Stale revisions/coordinates, disabled tools and out-of-plane/off-grid requests
  are rejected. A successful move selects the node and invalidates results.
  Supports, IDs, assignments, roll and manual load fractions are retained;
  self-weight is regenerated using the new lengths. Moving does not merge nodes
  or connect crossings; use the explicit topology commands and reanalyze.
- Select a member and choose **Split...** in its inspector or **Edit > Split
  Selected Member**. Enter a fraction measured from its start. The first segment
  retains the original member ID; new segments preserve material, section and roll.
  Existing coincident joints retain their supports, springs and nodal loads.
  Point loads keep their physical XYZ stations and reference directions; a 3D
  point force/moment at a cut remains a member-end load on the preceding segment,
  preserving its ID and rolled local axes instead of resolving it into nodal loads.
  Partial uniform/varying distributed loads are clipped and interpolated onto
  the segments; new pieces get new load IDs and retain cases/angles. Self-weight
  is regenerated from segment lengths without double counting.
- **Edit > Connect Intersections** explicitly connects actual XYZ crossings,
  T-junctions and existing interior nodes by creating shared endpoints and segments.
  Skew lines and crossings seen only in projection do not connect. Collinear
  overlaps are rejected before any changes. Both topology commands are atomic,
  undo in one step and invalidate results; repeat analysis after editing.
  Drawing or analysis never silently connects a crossing, and solver-only
  physical-member segmentation remains outside this workflow.
- **Edit > Subdivide Selected Members** divides each selected frame into 2–100
  equal segments. It uses the same load/roll-preserving split rules, retains
  coincident nodes and applies the entire selection as one undoable edit.
  Axial-only trusses are rejected because subdivision introduces unbraced joints.
- In Select mode, enable **Box select** or hold Shift while dragging a rectangle.
  Left-to-right selects enclosed nodes and complete members; right-to-left also
  selects members crossing the box. Ctrl/Command adds to the current selection;
  an empty replacement box clears it. Escape cancels without changing selection.
  Selection uses projected undeformed nodes and straight member centerlines,
  including geometry behind other members, not visible diagram/deformation curves
  or load arrows. Geometry behind the camera/near-far clip is excluded. Ordinary
  clicks still pick individual entities; orbit resumes when box mode is off.
- With multiple entities selected, the inspector offers explicit **Keep existing**
  choices. Assign member materials/sections and optional roll, node support presets
  or custom global restraints, all six support-spring stiffnesses, and load cases
  or a signed magnitude multiplier. A custom support starts from each node's
  current effective restraints; untouched checkboxes retain those values. Scaling
  changes both intensities of varying loads and preserves their angles/stations.
  All chosen changes are validated together and applied as one undoable edit.
  Invalid combinations, such as a spring on a rigidly restrained DOF, reject the
  entire batch. Geometry and unselected properties remain unchanged.
- XYZ coordinates, grid and plane offset use the selected project length units.
  SI/imperial selection preserves the physical model and valid results. Y is
  vertical; automatic self-weight acts in global -Y using full 3D member length.
- Nodes have DX, DY, DZ, RX, RY, RZ global degrees of freedom. Fixed restrains all
  six; Pin restrains XYZ translations only; Roller restrains global Y only.
  Custom exposes all six restraints. Positive bilateral springs are available
  on each DOF; a spring and rigid restraint on the same DOF are rejected.
- Members use per-member materials/sections and a roll angle about their local
  x axis. Local x runs from start to end; local y/z follow PyNite's transformation
  including roll. The inspector gives local-axis vectors in global XYZ, and the
  Local axes toggle displays the selected member's triad. A/Iy/Iz/J remain section
  properties; changing roll rotates the section without swapping stored values.
- Loads accept global FX/FY/FZ/MX/MY/MZ and member-local Fx/Fy/Fz/Mx/My/Mz.
  Load dialogs label the reference explicitly. In Model Tables, uppercase means
  global and mixed case means local. Nodal loads use global directions only.
  Uniform/varying distributed forces support partial spans; magnitudes are force
  per full member length, not projected length. Distributed moments are excluded.
- **Global angle** enters nodal/member point forces or distributed member forces
  by signed magnitude, azimuth and elevation. Azimuth is measured in global XZ
  from +X toward +Z (0 = +X, 90 = +Z); elevation tilts toward global +Y
  (+90 = upward, -90 = downward). The preview lists global FX/FY/FZ, including
  both end intensities for varying distributions. Negative magnitudes reverse
  the chosen direction. One saved load retains its angles; resolution into
  solver components is automatic. Angles are also editable in Model Tables
  and included in model-definition reports. Angular moments and local-axis
  azimuth/elevation input are not offered.
- Background analysis solves all six DOFs without planar stabilizing restraints.
  Insufficient restraints report affected global directions. Named cases,
  combination factors, progress/cancellation and stale-result rejection are shared
  with the 2D workflow. Reactions and nodal motions are global; rotations are radians.
- Choose **Type = truss** in the spatial member inspector, bulk inspector or Model
  Tables for a bilateral axial-only element. PyNite releases both bending planes
  and torsion at one end; the element transfers axial force only. E and A determine
  stiffness; Iy/Iz/J and roll do not add bending/torsion stiffness. Truss members
  use thinner spring/axial-colored lines and a `[truss]` label. Bilateral is the default; select
  tension-only/compression-only behaviour with Iterative elastic for unilateral bars.
  Manual member loads are rejected; apply forces at braced/restraint-compatible
  joints. Conversion to truss never silently removes existing member loads.
  Self-weight is lumped half to each end joint; frame self-weight remains distributed.
  At a truss-only joint, unsprung/unrestrained rotations are inactive and reported
  as **n/a**. Numerical elimination of these unused rotations cannot restrain
  translations or transfer moments through trusses. Explicit rotational supports
  and springs can react joint moments; moments on an inactive rotation are rejected.
  A joint shared with a frame retains its frame rotation DOFs. Shear, torsion and
  bending truss results are zero; deformed truss lines interpolate joint translations
  linearly, without a bending curve. Splitting a truss introduces a joint that must
  be appropriately braced; an unbraced intermediate joint is a real mechanism.
- **Frame end releases** are staged in Properties, Model Tables or bulk editing:
  choose start/end local DX (axial), DY/DZ (shear), RX (torsion), RY and RZ (bending), then Apply. They are
  connection properties, independent of global node restraints and member roll.
  Use Linear elastic with no surfaces. Only one end may release RX; releasing
  either end already disconnects torsion transfer. Clear manual flags before
  changing to truss. DX cannot be released at both ends. Each DY/RZ or DZ/RY
  bending plane accepts at most two releases and cannot release both translations.
  Released P-Delta and released
  frame/surface coupling are rejected. With IDs visible, endpoint labels list
  the released axes; reports include both end definitions.
  At a released joint an unused rotation may be oblique to all global axes.
  Affected global nodal components are **n/a**, rather than zero. The inspector
  separately shows recovered local RY/RZ member-end slopes for solved released
  members; these can be nonzero even when the shared joint angle is undefined.
  A completely free uniform torsional angle has no unique physical value.
  Try **3D Frames > 3D Inclined Beam - Rotational End Releases** for a rolled, oblique example with
  zero end bending moments, nonzero beam-end slopes and signed combinations.
  **3D Frames > 3D Fixed-Guided Beam - Translational End Releases** releases end-j
  DX/DY/DZ, retaining its rotational connection. Both joints are fixed, but the
  member end slides. Properties and member reports show recovered local translations;
  MCP member reads include a `released_end_translations` table for members on that
  page. The deformed member line follows the member side of the connection.
  Joint translations must still have support/spring or incident-member stiffness:
  a free disconnected translation is rejected, even if it is unloaded. No
  translational coordinate gauges or automatic restraints are added.

[![Native standalone sliding-beam example with local end-release controls and recovered member-side translations](docs/assets/screenshots/spatial-translational-releases.png)](docs/assets/screenshots/spatial-translational-releases.png)

*The native Linux standalone check shows zero joint translations while the
released member end has nonzero local DX/DY/DZ. Deformation is amplified for display.*

[![Native inclined-beam example with local RY/RZ release controls and recovered member-end slopes](docs/assets/screenshots/spatial-rotational-releases.png)](docs/assets/screenshots/spatial-rotational-releases.png)

*The installed development app shows the solved front projection. The shared
free joint rotations are undefined; the inspector reports the beam-side slopes.*

- The viewport **Supports** toggle controls global rigid-restraint and bilateral
  spring symbols without changing the model or results. Each constrained DOF has
  its own symbol: translational rigid stems end at grounded pads, rotational rigid
  restraints use stopped rings, translational springs use coils and rotational
  springs use spirals. Rotation symbols sit farther along the same negative global
  axis to distinguish them from translation symbols. Symbol sizes are illustrative,
  not physical dimensions or stiffness magnitudes. Rigid restraints use the support
  color; springs use the spring/axial color in both themes.
  Hover a symbol to highlight its DOF in a six-row global support tooltip, or hover
  a node to inspect all DX/DY/DZ/RX/RY/RZ states. Spring stiffnesses use the selected
  force/length or moment/radian units. Clicking a symbol selects its node for editing.
  Hover details remain available on nodes when symbols or labels are hidden.
  Tooltips disappear during navigation/drawing and are not part of PNG exports;
  visible support symbols are included in the exported viewport image.
- Deformed shows all three translational components, sampled in rolled local axes
  and transformed to global XYZ. Auto uses 15% of the largest coordinate extent;
  True Scale uses 1x; Custom uses the chosen factor. Peak is the actual sampled
  translational displacement magnitude, not an exact optimization or twist angle.
  Fit includes displayed deformed paths. Torsional rotation is reported numerically;
  this line-member viewport does not render cross-section twisting.
  **Straight preview (approx.)** joins globally displaced member ends and omits
  interior bending. Its peak and Auto factor use nodal translations only. It
  avoids member span sampling when no force/moment overlay is active; an active
  diagram retains its full sampled numerical ordinates. Surface meshes retain
  their existing nodal deformation display. Return to **Sampled curves** for
  member bending shapes; probes, tables, reports and exports retain solver results.
- Diagrams opens a retained member snapshot with N, Vy, Vz, T, My, Mz, dy and dz.
  Curves use local solver signs, with N positive in compression, and sample both
  sides of point-load boundaries. Combination and member selectors are independent
  of subsequent model edits. Enter **Distance** or click a member plot to inspect
  all eight values at that station. **Left side / Right side** queries the solver
  immediately before/after interior load boundaries, rather than interpolating
  screen curves. End stations query the member endpoint. Units change without
  changing the physical station; changing members resets the station to zero.
  CSV includes all six global node responses and member end values/extrema.
  Printable numerical reports split wide results into readable tables.
- The retained diagram window's **Combination Envelopes** tab compares checked
  analyzed combinations independently of the single-combination selector. Node
  bounds cover all six global motions and reactions; member summaries use exact
  solver extrema of N, Vy, Vz, T, My, Mz, dy and dz over each entire member.
  **Member Curves** shows sampled lower/upper bounds and solver-based one-sided
  station values with their governing combinations. First checked combination
  wins ties. These are independent bounds, not one simultaneous load state.
  Export envelope summaries as CSV or select them in **Print Results**; both
  retain snapshot identity, selected combination factors and project units.
  Whole-structure report diagrams are single-combination views; the envelope
  sections remain numerical summaries, not ribbons depicting one governing state.
- The viewport **Result** selector overlays N, Vy, Vz, T, My or Mz across the
  entire undeformed frame for the currently selected result combination. **Scale**
  multiplies automatic diagram height: 1x maps the largest absolute sampled value
  to 15% of the largest model coordinate extent (at least one grid spacing).
  This is a display scale, not a change to forces or stiffness. **End values**
  and **Sampled extrema** independently control ordinate labels. An extremum can
  be at a member end; turn off both to hide all ordinate labels. **Node/member
  IDs** controls names on the model and ordinate labels. The existing **Labels**
  switch remains the master for context text (including model IDs, load descriptions
  and local-axis labels); numerical diagram labels use their own controls.
  **Loads** and **Supports** independently control their geometry. Hiding IDs
  does not remove load descriptions or the quantity/unit/sign legend. Fit includes
  diagram extents, and deformed shape can be
  displayed alongside them. Changing geometry clears stale result overlays.
- Diagram ordinates follow PyNite's local solver signs, with N positive in
  compression. Positive values offset toward local y for N, Vy, T and Mz, or
  local z for Vz and My, including member roll. The N/T offset direction is a
  plotting convention, not their force/moment vector direction. Point-load
  discontinuities retain both one-sided values. Legend ranges and value labels
  are sampled, not exact optimized extrema; use the member detail/CSV for
  solver-reported extrema. Units follow the current SI/imperial display choice.
- The save icon on the viewport result toolbar exports the current camera view
  as PNG, including visible geometry, diagram labels, signed-axis gizmo and the
  combination/unit/sign legend. The native controls and editing sidebars are
  excluded. For printable diagrams use **File > Export Results > Print Results**
  or the retained diagram window's export menu. Select N, Vy, Vz, T, My and/or Mz
  and check **Isometric**, **Front XY**, **Top XZ** and/or **Right YZ** views.
  Each component/view pair gets a page with snapshot ID, combination and units.
  Preview offers native printing/save-to-PDF. These are deterministic orthographic
  diagrams from the analyzed snapshot, not captures of the live orbit camera;
  they work without WebGL and always use a light, print-friendly palette.
  Report options also offer **Diagram node/member IDs**, **Diagram end values**
  and **Diagram sampled extrema**, alongside supports and factored loads. When
  printing from the main 3D view, these initialize from the visible choices;
  changing report checkboxes does not change the viewport. Direct report calls
  default to all labels on. Each report page records which label groups are shown.
  These choices affect annotations only; sampled ranges, shared scale, rolled
  local axes and numerical result tables stay intact.

  Diagram amplitude maps the largest absolute sampled ordinate across the whole
  model to the chosen percent of model extent (at least one grid spacing).
  Side/sign controls change only printed geometry and display labels, not solver
  tables, CSV or envelope bounds. Supports/springs and factored combination loads
  have separate visibility controls. Triangles identify rigid supports, squares
  bilateral springs, and labels identify global DOFs. Moment double arrows follow
  their global/rolled axes; normal-to-view forces/moments use a circle toward the
  viewer or cross away. Projected members and offsets can overlap or be edge-on;
  choose additional views. Dense labels are omitted instead of overlapped; use
  numerical model/results tables for exact definitions and solver extrema.

[![3D moment diagram with IDs and end-value labels hidden while sampled extrema remain visible](docs/assets/screenshots/spatial-diagram-readability.png)](docs/assets/screenshots/spatial-diagram-readability.png)

*The offline viewport retains the local-axis, combination and unit legend when
labels are reduced. Its curves and force values are unchanged.*

Current spatial scope includes linear elastic frames/trusses and opt-in
experimental rectangular Quad slabs, plus P-Delta elastic analysis of frame-only
models. Spatial translational/rotational releases are limited to linear frame-only models.
Separate Vibration Modes and first-order Steel Pushover workspaces cover their
stated frame-only scope. Main-model curved-shell coupling, asymmetric
curved-shell analysis, solids and RC plasticity remain unimplemented
(standalone axisymmetric curved-shell analysis is available under
[Experimental Curved Shells](GUIDE.md#experimental-curved-shells)).
Coupled slabs use solver-only frame segmentation at mesh nodes;
user-defined frame intersections still require explicit shared endpoints.
Multi-selection supports bulk assignments and
deletion; use Model Tables for coordinated geometry editing. Geometry requires explicit shared endpoints;
overlaps, interior nodes, crossings without a shared joint and disconnected groups
are rejected before analysis. Skew lines are not mistaken for intersecting members.
Dedicated support/spring symbols and hover details show global DOFs and selected-unit
stiffnesses; the inspector and model tables provide exact editing controls.

Qt WebEngine is included with the full PySide6 dependency. Three.js 0.180.0 and
OrbitControls are bundled unmodified under their MIT license in
`src/pynitegui/qt/viewport3d/vendor/`; no CDN is used. The Chromium sandbox is not
disabled by the application. On Linux Conda hosts with a mismatched Brotli common
library, a narrowly scoped loader retries the system library only for the known
missing-symbol import failure. Other import failures are displayed explicitly;
numeric model editing remains available but rendering is unavailable.

### Graphics Recovery

To close a terminal-launched session, use the window close button or press
Ctrl+C once. Terminal interrupts request normal Qt shutdown, including unsaved
changes prompts and analysis/server cleanup. Finish or cancel an open modal
editor first, then press Ctrl+C again. Repeated interrupts do not bypass a save
prompt. This requires a responsive Qt event loop; it cannot resolve a native
driver deadlock.

If the entire application is unresponsive, identify that session's process and
terminate only that process as a last resort. Forced termination can lose unsaved
work and does not run normal cleanup. On relaunch, check for autosave recovery;
recovery is not a substitute for saving. An EGL warning alone does not establish
that the application is frozen.

When a Linux graphics driver/EGL/Vulkan mismatch prevents WebGL2 from starting,
close Brecon after saving and launch with:

```sh
uv run brecon --software-rendering
```

This requests Chromium's CPU-based ANGLE/SwiftShader driver before Qt initializes,
disables GPU compositing, and requests software OpenGL for Qt. Qt can select its
platform-specific WebGL driver instead; the tested NVIDIA/Wayland configuration
uses Mesa llvmpipe, while offscreen Qt selects the NVIDIA driver with CPU compositing.
This is a compatibility mode, not a guarantee that every GPU operation is disabled.
No `QT_QUICK_BACKEND` override is applied because
Qt WebEngine's software GL driver is incompatible with that override on some hosts.
This mode does not install drivers, alter the operating
system, disable Chromium sandboxing, or enable the unsafe-WebGL fallback flag.
The view uses only bundled local content. Some EGL/driver warnings may remain even
when the viewport renders successfully. CPU rendering can be slower for large
models. Qt's `--disable-gpu` workaround alone is insufficient for this WebGL2
viewport; it may disable the context Three.js needs.

**View > 3D Rendering > Software (CPU Compositing)** saves this preference for normal future
launches; rendering changes require an application restart. A failed viewport
also offers **Use Software Rendering on Restart**, keeping model data and unsaved
work intact. **Automatic (GPU)** restores the normal backend on subsequent starts.
The command-line options `--graphics=software` / `--graphics=auto` override saved
preferences for one launch. Existing unrelated Chromium flags are retained;
explicit software mode replaces conflicting graphics-disable/backend flags.

Backend references: [Chromium SwiftShader driver documentation](https://chromium.googlesource.com/chromium/src/+/main/docs/gpu/swiftshader.md)
and [Qt WebEngine hardware acceleration](https://doc.qt.io/qt-6.10/qtwebengine-features.html#hardware-acceleration).
Terminal warning/output lines are not shell commands; paste only the command above.

### NVIDIA Hardware Rendering on Linux

Automatic rendering now applies the verified NVIDIA/Wayland configuration before
Qt starts when exactly one GPU drives connected displays, that GPU is NVIDIA,
both driver manifests exist, and no explicit graphics overrides are present.
On that setup, launch normally with `uv run brecon`; New 3D Frame needs no
additional terminal settings. A saved software preference remains respected:
select View > 3D Rendering > Automatic (GPU) and restart to use hardware rendering.
Connected hybrid/multiple-GPU displays, non-Wayland sessions, and explicit backend
settings are left untouched rather than guessed.

`nvidia-smi` confirms the NVIDIA driver is running, but Qt and its embedded browser
must also select compatible graphics backends. On the tested Ubuntu Wayland host
with a Quadro RTX 4000 and driver 580.178.04, automatic EGL selection chose Mesa
llvmpipe, causing WebGL2 to be blocklisted. Selecting NVIDIA EGL alone enabled
WebGL but left Qt unable to create its OpenGL context. Selecting NVIDIA EGL and
Vulkan together rendered the frame with GPU compositing enabled:

```sh
env -u QT_OPENGL -u QT_QUICK_BACKEND -u QTWEBENGINE_CHROMIUM_FLAGS \
  QSG_RHI_BACKEND=vulkan \
  __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json \
  VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.json \
  VK_LOADER_LAYERS_DISABLE='*MESA*' \
  uv run brecon --graphics=auto
```

Run from the project directory after saving and closing the existing app. These
environment settings apply only to this process; no system graphics configuration
or browser blocklist/sandbox is changed. `--graphics=auto` overrides a saved
software preference for this launch. The driver JSON paths must exist on your
distribution. Use the uv-managed environment from the setup instructions above;
the stale Conda-based environment on the test host has been replaced.
On this host, the managed-Python launch also required disabling Mesa Vulkan
layers: without that setting, the native Vulkan loader crashed during
`vkCreateInstance`. The layer setting is launch-scoped, not a system-wide change,
preserves unrelated layers, and does not disable the Chromium sandbox or GPU blocklist.

For diagnostics, add `QT_LOGGING_RULES='qt.webenginecontext=true;qt.webengine.compositor=true'`
to the command. Successful hardware rendering should report the Quadro as the
`QSG RHI Device`, NVIDIA in `GL Renderer`, and `GPU Compositing: Enabled`; viewing
the model must also succeed. A working context alone does not prove Qt can display it.
Use software rendering if this configuration does not work on another machine.

On GNOME Wayland, Qt currently omits its own client-side decorations for Vulkan
windows. Brecon supplies a compact title bar for affected main windows and
its own box/form-layout dialogs, with close, minimize/maximize where applicable,
title dragging and double-click maximize. Closing still uses the existing
unsaved-work confirmation. Other platforms/backends retain their native controls.
See [Qt's Vulkan decoration limitation](https://codebrowser.dev/qt6/qtbase/src/plugins/platforms/wayland/qwaylandwindow.cpp.html).

References: [Qt NVIDIA graphics integration](https://doc.qt.io/qt-6.10/qtwebengine-features.html#nvidia-on-linux),
[NVIDIA EGL vendor selection](https://github.com/NVIDIA/libglvnd/blob/master/src/EGL/icd_enumeration.md),
and [Vulkan driver selection](https://github.com/KhronosGroup/Vulkan-Loader/blob/main/docs/LoaderDriverInterface.md).
See also [Vulkan layer filtering](https://github.com/KhronosGroup/Vulkan-Loader/blob/main/docs/LoaderLayerInterface.md).

**View > 3D Rendering > Diagnostics** shows the observed WebGL renderer,
vendor, WebGL/shader versions and information source. Driver details may be
masked by the platform; unavailable values stay explicit. Startup preference,
next-launch preference and requested environment overrides are listed separately
from the observed Qt window surface and WebGL driver. Selecting Automatic is
not proof of hardware rendering, and Software describes requested compositing,
not a guarantee about the platform's chosen WebGL driver. Refresh rechecks the
active 3D viewport; a missing/failed viewport does not invent GPU details.
This panel does not query the compositor's physical GPU or a driver package version.

## Workflow

### Help and Workspace

The main menus follow **File, Edit, View, Tools, Help**. **Help > Documentation**
(or **F1**) opens the [Brecon website](https://praksharma.github.io/PyniteGUI/)
in your default browser. **Getting Started** opens its first-model walkthrough.
These links open only when requested; the editor does not require an online
connection. If your system cannot launch the browser, a dialog provides the
address to open manually.

![Help menu with documentation, shortcuts and support commands](docs/assets/screenshots/help-menu.png)

*Help commands in the current checkout. Native menu placement and shortcut symbols
vary by platform; the screenshots below use example projects and disposable settings.*

**Help > Keyboard Shortcuts** opens a searchable native reference built from the
current editor commands. It displays the platform's shortcut notation, includes
both redo bindings, and keeps Undo/Redo labels stable after edits. Single-letter
tools apply when the model view has focus; Escape cancels the current gesture.
The reference is available offline.

![Dark shortcut reference filtered to Fit and Fit Selection](docs/assets/screenshots/shortcuts.png)

*Search for `fit` to compare whole-model **F** and selection-only **Shift+F**.
The reference follows the application's light or dark appearance.*

**Help > About Brecon** shows the installed application version and
license, with buttons for documentation, the repository and issue reports.
About uses the repository link rather than personal author credits.
On macOS, the native menu may place About in the application menu.
**Copy Version Details**, available in Help and About, copies the application,
Python, Qt, PySide6, PyNite, NumPy/SciPy and operating-system versions for a bug
report. It does not submit an issue; **Report an Issue** opens the project's
issue page for you to review and write a report. About and Shortcuts windows
can stay beside the editor and reuse the same window when reopened.

![About window with version, license and Repository button](docs/assets/screenshots/about.png)

*About links directly to the repository. Copy Version Details prepares text for
your report; it does not send anything.*

The compact **Workspace** selector starts at **All tools**, preserving the full
command layout. Choose **Model** to show editing/loading commands and the
Structure/Properties docks, or **Results** to show result/deformation commands
and the resizable Results dock. File, view and analysis commands remain in both
focused layouts. The same choices are available under **View > Workspace**.
Results can be opened before solving; its existing empty/outdated state still
applies. Solving in **All tools** or **Model** preserves the Results dock's
current visibility: a hidden dock stays hidden, while an open dock updates in
place. Open it explicitly through **View > Results**, or choose the **Results**
workspace. Solving in that workspace shows Results. Workspace choice does not
change the analysis lifecycle or automatically switch profiles.

The adjacent checked button, also **View > Workspace > Show Command Toolbars**,
collapses or restores the command toolbars. The workspace selector remains
accessible. Collapse state follows workspace changes, so you can keep more room
for the model and restore the chosen profile's commands when needed.

Switching changes visibility only: it does not rebuild Properties, apply drafts,
change the active select/member/pan tool, edit the model, alter selection/undo,
fit the view or replace retained result windows. Planar zoom/centre are retained
through dock resizing; the spatial renderer receives no camera/scene request.
Existing 3D result controls and separate diagram windows remain available; the
workspaces do not add new result types. Profiles and collapse state are per-window
presentation choices, not saved model definitions or persistent preferences.

[![Results workspace with command toolbars collapsed, model view and result table visible](docs/assets/screenshots/results-workspace.png)](docs/assets/screenshots/results-workspace.png)

Use **View > Restore Default Layout** if a dock or toolbar has been hidden,
floated or moved. It restores the Structure and Properties panels and the
normal toolbar arrangement, selects All tools and shows the command rows; Results remains accessible when a result exists,
and Model Findings when there are findings. It does not change the project,
selection, undo history, result snapshot, display units or unapplied Properties
values. Model-view zoom remains under your control; **Fit (F)** is separate.
Layout recovery is a per-window presentation action, not an engineering edit.

**View > Fit Selection (Shift+F)** frames the currently selected nodes, members,
load application points/loaded spans or whole surface recipes. It uses undeformed
geometry with padding, preserves the current 3D viewing direction and does not
edit the project or replace a result snapshot. For a single node, a useful local
context remains visible. Fitting a selected hidden surface shows Surface Geometry;
fitting selected spatial loads shows their load arrows. **Fit (F)** remains the
whole-model command. Empty selections disable Fit Selection. Its shortcut also
appears in the searchable Help reference.

### Examples and Appearance

Use **File > Browse Examples** for a searchable native catalog. Filter by
category or type words from a title, description or expected check. Selecting a
row shows an undeformed geometry sketch, model size/method, loading summary and
combinations. Loads follow the editor's current display units; reference checks
state their own units explicitly. The sketch omits load arrows and uses a fixed
axonometric view for spatial models; inspect full supports/loads in the editor
after opening. It is not a solved result or an interactive analysis viewport.
Surface meshes and moment-release rings are included in the geometry preview.

[![Native example browser filtered to the Gerber beam with geometry and loading summary](docs/assets/screenshots/example-browser.png)](docs/assets/screenshots/example-browser.png)

*Open the image for full-size text. Search `Gerber` to review its internal hinge
and the three support reactions before opening the model.*

Browsing does not run analysis, edit the current project, replace its results or
discard unapplied Properties input. **Open Example** (or a double-click) loads a
fresh example in the current units after the normal unsaved-work prompt; Cancel
leaves the current model intact. A search with no matches clears the preview and
disables Open Example. The browser follows Light/Dark appearance and is unavailable
while MCP mode locks manual controls. The categorized **File > Examples** menus
remain available for direct loading.

- The unit selector also offers SI (mm, N) and Imperial (ft, kip). The mm/N
  preset uses N-mm moments, N/mm line loads, MPa stresses, and mm2/mm4 sections.
  The ft/kip preset uses kip-ft moments and kip/ft line loads, while keeping
  section properties in in2/in4 and material stiffness in kip/in2. Weight
  density follows the geometry volume units (N/mm3 or kip/ft3).
- File > Examples organizes fresh, editable models in **2D Frames**, **3D Frames**,
  **Trusses**, **Slabs** and **P-Delta** submenus. The beam, portal, continuous/pitched/
  two-storey frames, self-weight, elastic-base and release examples are in 2D Frames;
  cantilever/space frames are in 3D Frames. Both planar and spatial trusses share
  Trusses. Examples retain the current unit system and prompt before replacing
  unsaved work. They start as unsaved projects, not as files to overwrite.
- **Slabs > Three-Storey Frame and Slabs (Experimental)** has three 12-foot storeys,
  four fixed-base steel columns, a 20 by 15 foot perimeter frame at every level,
  and three 6-inch elastic concrete Quad slabs with a 60-inch mesh. The frame
  centrelines and slab midsurfaces share conforming joints. All floors carry
  0.001 kip/in2 Dead pressure; Floors 1/2 carry 0.0005 kip/in2 Live, and Floor 3
  carries 0.00025 kip/in2 Live. Positive XZ pressure acts downward. The default
  **Gravity** combination is Dead + Live: 183.6 kip total, **45.9 kip vertical
  reaction per base**. **Dead** gives 32.4 kip per base; **Factored** (1.2 Dead +
  1.6 Live) gives **60.48 kip per base**. These are illustrative factors. Only
  prescribed pressure loads are applied; automatic self-weight is off. Coupling
  is already enabled and the analysis method is Linear elastic. Use the Surfaces
  tree to select each floor and Deformed to see its displacement.
- **P-Delta > Slender Column - Gravity and Lateral Load** opens a 480-inch planar
  fixed-base column with eight 60-inch frame segments, a 60-kip downward Gravity
  tip load and a 1-kip horizontal Lateral tip load. **P-Delta elastic** is already
  selected. The default **Combined** result has approximately **3.9919 in** tip DX;
  **Lateral** alone gives **2.4925 in**. Choosing Linear elastic in Edit > Analysis
  Method gives 2.4925 in for Combined too. This demonstrates axial-load-dependent
  amplification without material yielding. Gravity alone has zero lateral sway.
  See Analysis and Force Diagrams for the second-order force-recovery/equilibrium
  limits; the strict force-residual check is not relaxed for this example.
- **P-Delta > Column - Imposed Base Motion** uses the same segmented column and
  loads, with base **DX +0.03 in** and **RZ +0.0007 rad**. Every combination keeps
  those movements. **Base motion only** has zero applied loads and a straight
  rigid-motion field, with tip DX **-0.306 in** and no member forces. Gravity
  amplifies the response to the base rotation; load factors do not scale it.
- **2D Frames > Official PyNite - Beam with Point Loads / Uniform Load /
  Factored Envelope** adapts the three corresponding
  [official beam scripts](https://github.com/JWock82/Pynite/tree/e3a0bbd912b6cf13140f01ca0ed3a2ee55069f45/Examples)
  from source revision `e3a0bbd912b6cf13140f01ca0ed3a2ee55069f45`.
  Each has a 168-inch span, custom Steel material (E = 29000 ksi, nu = 0.3,
  density = 0.0002836 kip/in3) and MySection (A = 20 in2, Iy = 100 in4,
  Iz = 150 in4, J = 250 in4). Both ends restrain X/Y with free in-plane
  rotations, matching the source's in-plane supports; automatic self-weight is off.
  The original 420-inch Simply Supported Beam remains a separate starter model.
- **Official point loads:** D = -5 kip and L = -8 kip at midspan. Choose
  **1.2D+1.6L** after analysis: both vertical reactions are **9.4 kip**, midspan
  local Mz is **-789.6 kip-in** and midspan dy is **-0.42692855 in**.
  **1.4D** gives 3.5 kip reactions and -0.15896276 in midspan dy.
- **Official uniform load:** -200 lb/ft over the whole beam, retained as
  -0.01666667 kip/in. **Combo 1** gives **1.4 kip** at each support, midspan
  Mz **-58.8 kip-in** and dy **-0.03974069 in**.
- **Official factored envelope:** preserve the executable source's positive
  D = +5 kip at 48 in and S = +8 kip at 108 in, plus L = -8 kip at 144 in.
  These signs intentionally follow the code rather than its misleading downward
  load comment. Analyze, open **Diagrams > Envelopes** and keep all three
  combinations checked. The Members summary gives minimum Mz
  **-222.17142857 kip-in** governed by **1.2D+1.6L**, and maximum Mz
  **+596.57142857 kip-in** governed by **1.2D+1.6S**.

The official beam adaptations use the existing planar, linear-elastic workflow.
The source scripts call the general iterative solver, but these bilateral elastic
models need no active-set iteration. Out-of-plane/torsional DOFs and renderer/PDF
calls are replaced by the GUI's existing planar editor, diagrams and print tools.
These earlier planar adaptations retain derived G = E/[2(1+nu)] (11153.846 ksi), whereas the scripts also specify
G = 11200 ksi; this does not affect their in-plane Euler-Bernoulli bending/axial
responses. Upstream `strength` combination tags are represented by explicitly
checking the same three combinations in Envelopes. Plot sampling/amplification
remain GUI controls. The upstream MIT notice is distributed in
`src/pynitegui/qt/licenses/pynite-examples.txt`; the application license is unchanged.

Three further official adaptations use the same pinned source revision and MIT
notice:

- **2D Frames > Official PyNite - Moment Frame with Lateral Load** retains the
  180 by 144 inch frame, W10x33 column and W8x24 beam properties, fixed bases,
  prescribed member-local D weights and 10-kip global-X wind at N2. Its method is
  **P-Delta elastic**, as in the executable upstream script. For **1.2D+1.0W**,
  N2 DX is **0.48084117 in**; N1 FY is **-2.10031058 kip** (uplift). For
  **0.9D+1.0W**, those values are **0.48079378 in** and **-2.27287188 kip**.
  Self-weight is represented by the source's explicit distributed loads, so
  automatic self-weight remains off. Original member IDs and the unsplit
  three-member layout are retained. The beam-example planar/G adaptation above
  also applies. A frozen reference from the pinned script and locked engine is
  stored in `tests/fixtures/official_moment_frame.json`; it is an adapter parity
  check, supplemented by separate load-resultant checks.
- **P-Delta > Official PyNite - P-Delta Column** converts the source's 20-foot
  column to 240 inches, with E = 29000 ksi, A = 10 in2, Iy/Iz = 100 in4,
  J = 200 in4 and a fixed base. **Combo 1** applies 100 kip downward and 5 kip
  laterally at N6. The source's six nodes become five explicit 48-inch members,
  replacing automatic physical-member subdivision. Tip DX is approximately
  **40.2722 in**; the analytical tangent reference is **40.2740 in**, approached
  by refinement. The base Mz is approximately **5227.21 kip-in**. This is the
  original elastic benchmark, distinct from the milder Slender Column example.
  Both official second-order examples keep the existing strict force-residual
  check: PyNite's approximate recovery can flag small residuals. An analytical
  comparison does not override the Equilibrium tab or imply plasticity.
- **Trusses > Official PyNite - Space Truss with Nodal Load** converts the
  source's metre/kilonewton geometry, loads and section/material quantities to
  canonical inches/kips. Select SI (m, kN) for comparison. The original A–E
  joints and AB/AC/AD/BC/BD/BE member IDs are retained. Loads at A are
  (10, 60, 20) kN in global X/Y/Z; C/D/E remain fixed. In the member axial
  results, **BC = -32.65333 kN**, **BD = -45.23538 kN** (tension) and
  **BE = +112.05467 kN** (compression). All six members use bilateral axial-only
  elements, replacing the source's released frame members (including its
  unreleased AB). This reproduces the statically determined bar forces; it is
  not a torsional/released-frame displacement benchmark. Original EA is kept,
  giving negligible elastic displacement; unused free-joint rotations are n/a.
  Source G is not used by axial-only bars. The isotropic GUI G therefore has no
  effect on these bar responses. Automatic self-weight is off.

- **Plates (Experimental) > Official PyNite - Clamped Rectangular Quad Plate**
  adapts `Rectangular Plate Bending - Qauds.py` (upstream spelling) at the same
  pinned source revision. It opens the existing separate plate workspace, also
  available through Browse Examples, without discarding or changing the frame
  editor. The undeformed preview does not solve. Inputs are editable and save to
  `.pyniteplate`, retaining your current display units.
  The XY plate is 10 × 20 ft, 1 ft thick, with a 1 ft mesh (200 Quads, 231 nodes),
  nu = 0.17, E = 57000 sqrt(4000) psi and density 150 pcf. All four edges are
  clamped. W applies +250 psf along global +Z, with self-weight off: total applied
  load **+50 kip**, normal support reactions **-50 kip**, and peak normal
  displacement **+0.00191955 in**. The source's thin-plate reference is
  **+0.00171054 in**; DKMQ retains transverse shear deformation. Do not interpret
  that difference as a failed convergence check or a cracked-concrete model.
  This example's primary combination is **Plate = 1.0W**, equivalent
  to the source's **1.0W**. Its existing transverse-only constraints additionally
  restrain interior membrane translations and drilling rotation. For this flat
  uniform-pressure benchmark they leave transverse nodal displacements,
  reactions and element-centre moments equal to the original full shell model;
  this is not a general membrane/shell equivalence. PyNite Quad uses E/nu rather
  than the supplied independent material G, so the source's G = 0.4E does not
  block this adaptation. Plate contours show element-centre values rather than
  the upstream renderer's smoothed corner extrema. Full upstream contour extrema
  and the source's renderer are not reproduced.

[![Official clamped rectangular Quad plate opened in its editable separate workspace](docs/assets/screenshots/official-quad-plate.png)](docs/assets/screenshots/official-quad-plate.png)

The official plate opens as an unsolved mesh preview. Use Analyze for its
transverse displacement and element-centre moment contours, or Save plate
for an editable copy. Its clamped/thick geometry is outside recovered-shear scope. The hydrostatic tank wall is
also available in this category; its illustrated loading/bending walkthrough is
in the rectangular plate section above.

- **Curved Shells (Experimental) > Official PyNite - Circular Bin with Conical
  Hopper** (`official_circular_bin`) adapts `Circular Bin with Conical Hopper.py`
  at the same pinned source revision. It opens the separate curved-shell
  workspace (`Tools > Curved Shell Analysis (Experimental)…`), preserving the
  main frame project and unsaved inputs, and saves to `.pyniteshell` v1.
  The 15 ft diameter steel bin (20 ft cylinder + 10 ft conical hopper to a 3 ft
  outlet, 0.25 in thickness, `E = 29,000 ksi`, `nu = 0.3`, `6 in` Quad mesh ->
  `2,610` Quads and `2,646` merged nodes, `54` pinned springline supports at
  `Y = 0`) carries **`1.4F`** hydrostatic water pressure (`62.4 pcf × (20 - Y)`),
  giving `|u|max = 0.0160382 in`, `Sum RxnFY = +353.398 kip` (continuous
  open-bottom resultant `+354.040 kip`, `-0.181%` chord discretization), outward
  springline radial reaction `+157.414 kip`, and exact upstream parity. Two
  closed-form analytical benchmarks — **Curved Shell - Pressurized Barlow
  Cylinder** (`shell_barlow_cylinder`) and **Curved Shell - Clamped Annular
  Plate** (`shell_annular_plate`) — live in the same submenu and in Browse
  Examples. See [Experimental Curved Shells](GUIDE.md#experimental-curved-shells)
  for full benchmark tables and axisymmetric scope limits.

The official catalog audit covers all 20 scripts: eighteen are adapted; two
still depend on capabilities outside the current app. No substitute model is
presented as a completed official adaptation.

| Remaining official example | Required capability before adaptation |
| --- | --- |
| Moment Frame - Pushover / Pushover Analysis | Combined P-Delta/plastic validation: both pinned scripts request P_Delta=True. The separate first-order steel workflow does not preserve that source assumption. |

**3D Frames > Official PyNite - Space Frame with Nodal Loads 1 / 2** now
preserves both original models at the same pinned revision, including independent
G = 10000 ksi with E = 30000 ksi and nu = 0.3. Both use the existing linear-elastic
spatial workflow with **Combo 1**, unchanged member directions/zero roll, nodal
forces/moments and automatic self-weight off. They open as editable, unsolved
projects from the menu or Browse Examples.

- [Space Frame 1](https://github.com/JWock82/Pynite/blob/e3a0bbd912b6cf13140f01ca0ed3a2ee55069f45/Examples/Space%20Frame%20-%20Nodal%20Loads%201.py)
  retains three 100-inch orthogonal arms, fixed nodes N2/N3/N4, A = 10 in2,
  Iy = Iz = 100 in4, J = 50 in4 and N1 FY = -50 kip / MX = -1000 kip-in.
  N1 translations are (+0.00007098258, -0.01399513491, -0.00235188934) in;
  rotations are (-0.00399609044, +0.00001780069, -0.00010334290) rad.
- [Space Frame 2](https://github.com/JWock82/Pynite/blob/e3a0bbd912b6cf13140f01ca0ed3a2ee55069f45/Examples/Space%20Frame%20-%20Nodal%20Loads%202.py)
  retains the 120/120/240-inch spatial bent frame, fixed N1/N4, A = 100 in2,
  Iy = 200 in4, Iz = 1000 in4, J = 100 in4 and N2 FY = -5 kip,
  N2 MX = -1200 kip-in, N3 FZ = +40 kip. Computed N2 DY is -0.06223193794 in
  and N3 DZ is +1.82176235817 in. The script's printed textbook targets
  (-0.063, +1.825) differ slightly from its executable model; they are not exact
  acceptance values for the current engine.

Regression checks compare all nodal translations/rotations/reactions and member
end forces against both hash-checked upstream-source results and a separately
assembled Euler-Bernoulli stiffness calculation. Reference capture is repeatable
with `scripts/capture_official_space_frames.py`; the committed fixture includes
source revision, SHA256 and engine version, and tests run offline. This adds
material input and examples, without adding a solver method.

![Official spatial-frame example in the native example browser](docs/assets/screenshots/official-space-frame.png)

- View > Appearance selects Light or Dark. The preference is saved between app
  sessions, separately from project files. It updates all open editor/diagram
  windows, including the grid, engineering symbols, labels, tables, and plots,
  without changing units, undo history, results, inspection positions, or plot
  zoom/navigation history. Printed reports remain light for paper/PDF output.
  Properties scroll when the dock is too short for all fields.
- Choose Imperial or SI from the unit selector at the bottom-right, or use
  Edit > Units. All dimensional inputs, inspectors, coordinate readouts, load
  labels, property tables, results, and open diagrams use the selected system.
  Switching is undoable, preserves the physical model and valid results, and is
  saved with the project. New projects keep the currently selected system.

**2D Frames > Gerber Beam - Internal Hinge** has nodes at x = 0, 120, 180 and
300 in, with a pin at N1, rollers at N2/N4 and a shared internal hinge at N3.
Three members carry -0.01 kip/in global-Y distributed load. The suspended
120-inch right span supplies 0.6 kip at the hinge and 0.6 kip at N4. On the
left assembly, equilibrium gives N2 FY = **2.25 kip** and N1 FY = **0.15 kip**.
Local end moments at the shared hinge are zero; local Mz over N2 is +54 kip-in.

**2D Frames > Three-Hinged Polygonal Arch** has nodes (0,0), (60,60),
(120,96), (180,60), (240,0) inches, pinned bases and a shared crown moment hinge.
Each of the three upper joints carries -5 kip FY. Vertical base reactions are
**7.5 kip** each; horizontal thrust is **+6.25 kip** at N1 and **-6.25 kip** at
N5. Crown-end moments are zero. Both examples use Linear elastic, default steel
and W18x35 properties, and no automatic self-weight. The hinge releases both
adjacent member-end moments while retaining shared translations; its unused
joint RZ is n/a. These are straight-segment frame examples, not curved elements.
**Create 3D Copy** preserves their RZ hinges. Use its planar-restraint option to
compare the same in-plane response; review all supports before a six-DOF solve.

See the [illustrated first-model walkthrough](https://praksharma.github.io/PyniteGUI/start/first-model/)
for views of the three-storey slab and P-Delta examples, including the expected
reactions and tip displacement to check after analysis.

### Drawing and Selection

- Choose Member (M), then click two points. Coordinates snap to the project grid
  or an existing node. Escape or right-click cancels an unfinished member.
- Choose Select (V) and click a node or member, or select it in the structure
  tree. Edit properties in the inspector and press Apply.
- In Select mode, Ctrl/Shift-click toggles nodes/members on the canvas. Drag an
  empty area to box-select nodes and any members that cross the rectangle;
  Ctrl/Shift adds that box to the current selection. Escape/right-click cancels
  the box without changing the selection. A plain empty click clears it. The
  tree supports Ctrl-click toggles and Shift-click ranges, including manual
  loads. Edit > Select All (Ctrl+A) selects all geometry and visible manual loads;
  generated self-weight remains read-only. Selected geometry and load arrows
  are highlighted, and selections stay synchronized with the tree.
  Multiple items show a bulk inspector: assign member materials/sections and
  end hinges, node supports/custom restraints, or load cases and a signed
  magnitude multiplier. The multiplier scales both distributed-load intensities,
  preserving fractions, angles, and directions. Keep existing and partially
  checked boxes leave properties unchanged; checked sets on and unchecked sets
  off. Choose custom before editing restraint boxes; unmodified restraints retain
  each node's effective previous support. Apply validates all selected edits in
  one transaction; Delete Selection removes selected items and their dependents
  in one undo step. Selection alone never invalidates results; actual bulk edits
  do. Single-node dragging and single-entity commands still require one target.
  Hiding a load case removes its loads from the selection without clearing
  selected geometry. Opening another project clears the selection.
**Named groups and levels (development after RC2)**

Open **Edit > Groups and Levels**. On Groups, select nodes/members in the model,
enter a name, then **Save current selection**. Saving an existing name replaces
its contents; Rename and Delete are undoable. Groups store explicit node/member
IDs. Splitting/subdividing a grouped member replaces its membership with all
segments. Geometry deletion removes obsolete references, leaving an empty group
available for reuse. Creating a 3D copy preserves groups and levels.

**Select** restores the saved selection. **Isolate** shows its members and nodes,
including member endpoints as visible context, and hides other geometry/loads
in the canvas and tree. The window title identifies isolation; use **View > Show
All Geometry** or the dialog's **Show all** to restore visibility. Entering drawing
mode also clears isolation so new geometry cannot be created invisibly. Surface
meshes are hidden during frame-group isolation. Isolation does not remove any
entities from analysis or from numerical result tables, exports or retained
result windows. Hidden members connected to a moved joint still move with it.

On Levels, save named **global Y** elevations in the current display units.
**Select at level** selects coincident nodes and members whose two ends are at
that elevation, without selecting vertical columns that merely cross it.
In 3D, **Use as XZ plane** sets the drawing plane/offset to that level.
Optional **Snap drawing and node drags to named levels** chooses the nearest
elevation within 20% of grid spacing before grid snapping; ties choose the lower
level. Existing-node snaps take precedence, and the fixed coordinate of a 3D
work plane remains fixed. Typed coordinates are explicit and are not snapped.
Changing a level does not move existing nodes. Snapping is off by default.

Groups, elevations and the snap flag save with the project, survive undo/redo
and display-unit changes, and preserve a valid analysis snapshot. They are
editing metadata: they add no diaphragm, rigid-floor assumption, restraint,
load or solver constraint. MCP reads expose this metadata but do not edit it;
MCP geometry deletions prune group references atomically.

![Native groups and levels editor](docs/assets/screenshots/groups-levels.png)

### Model Tables

- Edit > Model Tables opens draft Nodes, Members, and Loads tables. Enter signed
  coordinates and load values directly (scientific notation is accepted), choose
  endpoints/materials/sections/cases, and set custom restraints or end hinges.
  Add rows or remove selected rows to build/edit the model numerically. IDs are
  generated and read-only; references to newly added rows are available immediately.
  OK validates all three tables and applies one undoable edit; Cancel discards
  the draft. Removing a referenced row requires explicitly removing or reassigning
  its dependent members/loads before OK. Invalid input never partially changes
  the active model. Untouched numbers preserve their full stored precision.
  Coordinates use the selected length unit; each load row shows its magnitude
  units, and the end-intensity header identifies distributed-load units. Changing
  load type/direction reinterprets the entered magnitude in those units. Positions
  are member fractions, angles are degrees, and end intensity/fraction apply to
  distributed loads only. Preset restraint checkboxes show the effective supports
  but are editable only for custom supports. Generated self-weight is not listed
  as a manual load; configure it separately in Edit > Self-Weight.
### Topology and Model Checks

- Select a member and choose Split in its inspector, or Edit > Split Selected
  Member, to divide it at a fraction measured from its start node. The first
  segment keeps the original member ID. Point loads and moments retain their
  physical locations; a load at the split becomes a nodal load at the new joint.
- Edit > Connect Intersections splits crossing members and T-junctions into
  explicit segments sharing one node. Existing interior nodes are also connected.
  Splitting and connecting are each a single undoable edit.
- Edit > Check Model reports overlapping members, interior-node connections that
  need splitting, and disconnected groups in the **Model Findings** dock.
  Select a finding and press **Select affected geometry** to highlight its
  referenced entities in the canvas and tree. **Zoom to affected geometry**, or
  double-clicking a finding, also frames the affected area in 2D/3D. Analysis failures
  also populate this dock, including recognized node/DOF instability references.
  General failures without a specific reference remain readable with selection
  and zoom disabled. Referenced loads are revealed when navigating to them.
  Navigation does not edit the model. Engineering edits clear findings;
  unit changes preserve them. Analysis also runs the model checks.

[![Model Findings highlights node N5 inside column M1 and zooms to the connection](docs/assets/screenshots/model-findings.png)](docs/assets/screenshots/model-findings.png)

*Open the image for full-size text. To reproduce this connectivity finding,
open **File > Examples > 2D Frames > Portal Frame - Distributed Load** and add
a node at (0, 72 in), inside M1. Run **Edit > Check Model**, then double-click the
first finding. N5 and M1 are selected and framed together. Use **Edit > Connect
Intersections** to make the joint explicit, then check again before analysis.*

- **Edit > Subdivide Selected Members** divides selected frame members into
  2–100 equal segments in one undoable edit. The first segment retains the member
  ID; outer-end releases, assignments, load locations/cases and distributed
  intensity profiles are preserved. Existing coincident nodes retain their
  engineering properties. New internal frame connections are rigid. Axial-only
  trusses are rejected because subdivision creates unbraced intermediate joints;
  use explicit split/connect operations with appropriate bracing instead.
### Member End Releases

- Select a member and check Released for its Start or End moment RZ in
  the inspector, then press Apply. Hollow circles mark released member ends.
  These releases disconnect in-plane moment transfer at the member connection;
  they do not change node supports or disconnect axial/shear translations.
  Splitting and connecting preserve releases at original outer ends only;
  newly created internal connections stay rigid.
- Member properties also offer axial DX and transverse shear DY releases at
  either end, in member-local axes. Two crossbars mark an axial release; a hollow
  square marks a shear release. Hover for the released directions. The editor
  rejects internally unstable combinations: DX at both ends, DY at both ends,
  or more than two DY/RZ releases on one member. Joint mechanisms are still checked
  during analysis. Clear axial/shear releases before converting a frame to truss.
- Assign a node support using Support, or select a node/member and use Load (L).
### Autosave and Recovery

- The desktop app keeps a separate autosave snapshot of unsaved changes every
  30 seconds in Qt's per-user application-data recovery directory. These files
  never overwrite your project. After an interrupted session, startup offers
  Recover/Discard; File > Recover Autosave reopens that list. Snapshots owned by
  another running process are excluded. Saving or intentionally closing clears
  this window's snapshot; a cancelled close retains it. Unsaved recovered work
  stays marked dirty. File > Recent Projects remembers the latest ten files.
### Supports and Springs

- Choose custom in the node Support inspector for independent global horizontal
  (DX), vertical (DY), and rotational (RZ) restraint checkboxes. Checked means
  restrained. Existing free/pin/roller/fixed presets remain available. Custom
  support symbols show horizontal/vertical restraint lines and a square for
  rotational restraint; hovering identifies the restrained degrees of freedom.
- Node properties include Spring DX, DY, and RZ stiffness. Zero means absent;
  positive values create bilateral springs along global X/Y or about global Z.
  Translational stiffness uses force/length; rotational stiffness uses moment/rad
  in the selected unit system. A rigid restraint and a spring cannot occupy the
  same direction: explicitly free that direction or set its spring to zero.
  Springs and releases are also editable atomically through bulk properties and
  Model Tables, with normal undo/redo and result invalidation.

**Inclined rollers (development after RC4):** in a 2D node's Properties, choose
Support **inclined** and enter **Roller tangent (deg)**, then Apply. The angle is
counterclockwise from global +X, between -180° and +180°. The roller fixes
translation along `normal = (-sin alpha, cos alpha)` and leaves its tangent and
RZ free: 0°/180° restrain DY; 90° restrains DX. The canvas symbol, tree, tooltip
and printed definition show the inclination. Model Tables and bulk properties
provide the same staged edits, with one undo and normal result invalidation.

Use **File > Examples > 2D Frames > Beam - Inclined Roller** for a ready-to-solve
120 in beam with a pin and a 30° roller under -0.01 kip/in. Service reactions
are N1 **FX +0.346410 / FY +0.6 kip**, N2 **FX -0.346410 / FY +0.6 kip**;
the rigid normal reaction is **+0.692820 kip**. Reverse flips the reactions.

![Native inclined-roller symbol, staged tangent-angle field and normal reaction](docs/assets/screenshots/inclined-roller.png)

Reactions in ordinary tables remain **global totals**. Existing bilateral springs
keep their global axes; rigid and spring reactions are computed separately and
summed. A spring cannot occupy a global direction fixed exactly by the roller's
normal. Other global springs can act along the permitted motion. Properties shows
the signed rigid normal force; MCP node reads include paginated `inclined_supports`
metadata, separate global FX/FY/MZ (2D) or FX/FY/FZ/MX/MY/MZ (3D) rigid/spring
vectors, normal force and explicit display units. A total reaction with springs need not point along the roller normal.

**3D normals:** choose Support **inclined**, then set **Normal azimuth (deg)**
from global +X toward +Z (-180° to +180°) and **Normal elevation (deg)** toward
+Y (-90° to +90°). Unlike the 2D tangent angle, these specify the **normal**:
`normal = (cos(el)*cos(az), sin(el), cos(el)*sin(az))`. Translation along that
normal is fixed; two tangent translations and all rotations are free. Azimuth 0°
and elevation 90° give the ordinary global-Y roller. The viewport pad faces the
normal, its two rollers identify permitted sliding, and hover lists the normal
beside the six global directions. Orthographic reports project the same direction
and print its global XYZ components even when it points out of the view.

Optional global restraint checkboxes add constraints to a 3D inclined support.
They are also available in Model Tables and bulk edits. Changing a preset to
inclined starts with no additional restraints; select those you need explicitly.
An exactly redundant normal does not create an extra reaction: its separate normal
force is reported as zero and the additional global restraints own that reaction.
Nearly dependent constraints are rejected. Rigid/spring vectors include all
additional global support forces and couples.

Try **File > Examples > 3D Frames > 3D Cantilever - Oblique Roller Normal**:
azimuth 60°, elevation 30°, normal `(0.433013, 0.5, 0.75)`. It includes normal,
reversed and zero load combinations and a Properties readout of the solved normal
force. This native offscreen capture shows the staged controls; the separate
viewport checks verify its rendered orientation and pick identity.

![Native spatial roller normal controls and solved normal force](docs/assets/screenshots/spatial-inclined-properties.png)

Inclined supports work with **linear frames, axial trusses and supported end
releases** in both dimensions, including shared nodes in the existing experimental
coupled-shell workflow. All existing surface/release compatibility and shell
force/moment rejection gates still apply. **Create 3D Copy** preserves the physical
normal; Preserve planar constraints additionally fixes DZ/RX/RY. Its source is
unchanged. Previewed transforms retain support directions in global axes;
support copying is explicit and conflicts at reused joints remain rejected.

**P-Delta** supports inclined rollers within the existing frame-only scope. Each
combination starts with an elastic preload, updates PyNite's geometric stiffness,
and repeats until free physical forces/moments close (at most 30 updates).
This extra convergence step matters when an oblique reaction changes axial strain;
it also closes the engine's axial geometric-stiffness contribution, so results can
differ slightly from its ordinary two-step solve. Effective constrained stiffness
must remain positive definite. Failure or nonconvergence rejects the snapshot.
As for other P-Delta results, global equilibrium checks forces only; undeformed
moment arms do not include second-order effects. P-Delta with trusses, released
translations, spatial rotational releases or surfaces remains unsupported.
Imposed support movements are available in linear analysis and supported frame-only
P-Delta as described below; unilateral contact uses Iterative elastic, while plastic connections remain
separate tasks.

Production uses sparse node-local free coordinates and unchanged engine member
stiffness/fixed-end vectors. Global physical displacements drive ordinary member
recovery. Constrained rigid-body checks, dense/sparse stiffness checks, a
pre-cancellation projection roundoff bound, free physical equations and independent
global equilibrium for every combination must pass. No penalty stiffness or unused-
rotation gauge grounds a physical mechanism. Independent cantilever flexibility,
pin/roller nodal/member fields, six-DOF spatial compliance, signed/zero combinations,
global springs, released-end recovery, trusses, conversion, shared surface nodes,
independent dense P-Delta compliance/axial references, sparse stability and actual
worker transport are regression-tested. The earlier **test-only**
dense feasibility report remains reproducible separately (153 reference cases and
six rejected configurations); it does not publish application snapshots:

```sh
uv run python -B scripts/benchmark_inclined_supports.py --output /tmp/inclined-support-feasibility.json
```

The prototype's quadratic-energy identity concerns equivalent nodal equations;
it does not validate total distributed-load strain-energy recovery. Nonlinear
connections remain separate work; production second-order support movements are
covered below.

**Imposed support settlements and rotations (development after RC4):** select a
supported node and enter **Imposed DX/DY/RZ** in 2D, or **DX/DY/DZ/RX/RY/RZ** in
3D. Only directions with explicit rigid global restraints are offered. Translation
uses the current length unit; rotations use **radians**, with the right-hand sign
rule. Apply commits the complete edit with one undo. Model Tables and bulk
properties offer the same quantities. Removing a restraint through the native
controls clears its inapplicable motion; MCP edits must clear incompatible values
explicitly in the same batch.

For an inclined roller, **Imposed normal** is signed along its displayed global
normal: `normal dot displacement = settlement_normal`. It does not prescribe
motion along the tangent. A 3D inclined support can also have global prescribed
movements on its additional rigid restraints. Redundant constraints must prescribe
the same motion; incompatible global/normal or shared-edge prescriptions reject
the model/analysis. Exact redundant normals still have zero separate normal
reaction, with the global restraints owning that reaction.

These are **model-level prescriptions**, applied unchanged in **every load
combination**, including a combination with all load factors zero. A reverse load
combination reverses the loads; it does not reverse the settlement. Linear load
increments superpose about the same prescribed-motion state; adding complete
combination responses would count the settlement twice. Bilateral springs retain
zero rest displacement: their reactions remain `-k * global displacement`, not
`-k * displacement relative to the imposed motion`. Spring rest-position movement,
case-specific prescriptions and staged construction are not provided.

Try **File > Examples > 2D Frames > Beam - Support Settlement and Rotation**.
The 120 in fixed-ended beam carries -0.01 kip/in; its right support moves
**DY -0.1 in** and **RZ +0.001 rad**. **Settlement only** sets the applied-load
factor to zero but retains those support motions. Its reactions are:

| Node | FY (kip) | MZ (kip-in) |
| --- | ---: | ---: |
| N1 | +16.433333 | +862.75 |
| N2 | -16.433333 | +1109.25 |

**Service** adds +0.6 kip at each end, +12 kip-in at N1 and -12 kip-in at N2
from the distributed load. **Reverse load** reverses only those load contributions.
The native offscreen capture shows prescribed inputs and scaled solved deformation.

![Native settlement and rotation inputs with the solved beam](docs/assets/screenshots/support-settlement.png)

**Scope:** linear frames, trusses and supported releases in 2D/3D, plus prescribed
frame joints in the existing experimental coupled-surface workflow. Generated
mesh-edge support motions remain zero unless the joint has an explicit compatible
frame-node prescription. Existing surface/release, drilling and independent
force/moment gates remain active. **P-Delta** also supports rigid-support motions
within its existing frame-only scope: no trusses, surfaces, released translations
or spatial rotational releases. Planar moment releases retain zero member-end
moments; a prescribed disconnected joint rotation does not rotate that member end.

The constrained solver adds a particular physical motion to the free-coordinate
solution and subtracts its stiffness contribution from the free load vector.
It checks physical joint equations and independent global equilibrium for every
combination, including the zero-load state. Independent beam stiffness/Hermite
fields, six-DOF compliance, zero-force rigid-body motion, ground-spring laws,
released-end recovery, trusses and shared-node checks cover this workflow.

For **P-Delta**, each geometric-stiffness update acts on both the free response
and the prescribed motion. Support shortening can therefore create axial preload
and second-order response even with no applied loads. Each complete combination
is solved independently; neither load-response nor settlement-response
superposition is valid in general. Springs retain their global zero rest positions.
Physical free equations must converge and the effective stiffness must remain
positive on every free mode; otherwise no snapshot is accepted. The usual P-Delta
force-only global equilibrium convention remains, since undeformed moment arms
omit second-order effects.

Try **File > Examples > P-Delta > Column - Imposed Base Motion**. The native
example shows the prescribed base inputs and amplified sampled deformation;
read numerical nodal values in Results. **Combined** tip DX is about **3.51866 in**,
**Gravity** about **-0.473713 in**, and **Base motion only** is **-0.306 in**.

![P-Delta column with imposed base translation and rotation and amplified deformation](docs/assets/screenshots/pdelta-support-motion.png)

Independent checks compare refined fields with the exact elastic beam-column
equation `EI*w'''' + P*w'' = q`, including compression/tension, base translation/
rotation, imposed shortening, uniform loads and ground springs. A separate spatial
reference integrates Hermite strain energy and enforces affine constraints with
Lagrange multipliers, closing axial compatibility through a scalar root. The
engine's geometric matrix includes an axial `N/L` term: for force-controlled
uniform axial response the strain-derived tension-positive preload satisfies
`N + N^2/(EA) = applied axial force`. This is the engine's small-strain geometric-
stiffness convention, not a finite-strain material law. Mesh refinement remains
necessary; interior P-Delta member recovery remains approximate. Buckling,
nonconvergence and unsupported entities still reject the analysis.

Support tooltips, the model tree, 3D hover and printed definitions identify the
imposed motions and their units. MCP node-result pages include
`imposed_support_movements` with explicit display units and the model-level note;
normal and unused-rotation metadata remain available alongside it. `read_schema`
provides the exact `settlement_*` fields and a valid batch example. Inputs are
canonical inches/radians. Movements copy only when **Copy supports** is chosen;
collision checks include their values, and global orientations stay global.
Changing a prescription invalidates results; changing display units retains the
snapshot and converts its labels.

### Joint Springs

Development after RC4 adds massless axial springs between two **existing joints**
in planar and spatial models. Open **Tools > Joint Springs…**, add a spring,
choose its start/end joints, enter positive axial stiffness in the displayed
force/length units, and choose **Bilateral**, **Tension only** or **Compression
only**. Stiffness is entered directly: the spring uses no material, section or
EA/L calculation. Multiple explicitly named springs between the same joints act
in parallel and their stiffnesses add when active.

The dialog stages all changes. **OK** creates one undo step; **Cancel** discards
changes. The Structure tree lists the definitions, and the 2D/3D canvas and
example browser show zigzag symbols. Edit springs through this dialog; their
symbols and tree rows do not participate in node/member selection or member
station probes. Supports and nodal loads are still edited on their joints.

![Staged joint spring definitions](docs/assets/screenshots/joint-springs-editor.png)

The small-displacement law uses the original unit chord `n` from start to end:
`extension = n · (u_end − u_start)`, and active force is `k × extension`.
Extension and reported spring force are **tension positive**. Reversing the
endpoint order preserves both quantities and the response. This differs from
compression-positive frame member N. Inactive springs report zero actual force
and retain their signed trial extension for inspection. The zigzag is a symbol;
its bends do not change the axial stiffness or create intermediate joints.

Bilateral links support **Linear elastic** and **Iterative elastic**. One-way
links require **Iterative elastic**: the axial force switch tolerance applies,
not the displacement tolerance used by global ground springs. Every combination
starts independently; contacts may deactivate and reactivate. Zero-force contacts
receive the same directional stability check as unilateral bars, without residual
stiffness. Two opposing one-way springs can restrain both signs of motion; a
single unloaded one-way spring with a free opening direction is a mechanism.

Spring-only networks are allowed. Translational stability remains a physical
requirement; unsupported rotations with no incident rotational stiffness are
reported as undefined, and loads on those rotations are rejected. Springs have
zero initial force and no mass or self-weight. Nodal forces may be applied at
endpoints; loads cannot be assigned along a spring. Initial gap/slack, damping,
rotational links, large-displacement axes and spring rest-position movement are
not implemented. Joint springs with P-Delta, modal analysis, steel pushover,
surfaces or spatial frame end releases are rejected pending separate validation.

After analysis, the **Joint springs** result tab lists stiffness, action, active
state, extension and tension-positive force for the selected snapshot/combination.
**Active state** and **Iterations** also describe one-way switching. Export the
joint-spring CSV through **File > Export Results**, or include member and
joint-spring results in a printable report. Units follow the selected display
system without rerunning analysis. Active symbols are green and inactive symbols
are grey/dashed. Spring forces are tabular; member force diagrams and member
curve probes apply to frame/truss members.

![One-way spring results, including inactive link force](docs/assets/screenshots/joint-springs-results.png)

**File > Examples > Joint springs** contains three independent hand checks:

| Example | Check |
| --- | --- |
| Series Network | `k = 100, 200 kip/in`, 10 kip at C: B DX = +0.1 in, C DX = +0.15 in, both forces +10 kip. |
| Opposing One-Way Pair | Parallel tension k=200 and compression k=300 kip/in: +10 kip gives +0.05 in; Reverse gives −0.0333333 in; Zero is stable with zero force. |
| 3D Oblique Network | Three orthogonal oblique directions with k=100/200/300 kip/in; independently solve `R diag(k) Rᵀ u = (10,20,−30)` kip and balance all reactions. |

Definitions belong to their endpoint IDs. Moving a joint changes the original
chord but keeps the entered k. Native joint deletion deletes incident links;
undo restores them. Copy/repeat/rotate/mirror includes links when **both endpoints**
are copied and shows them in the geometry preview. Reusing both existing endpoints
can deliberately create additional parallel stiffness: review the new spring
count before Apply. Two-node merging rewrites link endpoints and rejects any
collapsed spring. Crossing a spring or placing a node on its interior does not
split or connect it. 2D-to-3D conversion preserves the definitions and explicit
support mapping. Spring IDs must differ from node/member IDs.

MCP exposes typed `joint_springs` in `read_schema`/`read_model` and atomic
`apply_batch` puts/deletes. A full new value is, in canonical inch-kip units:

```json
{"name":"S1","start":"A","end":"B","stiffness":100.0,"behavior":"bilateral"}
```

Use `read_results(kind="joint_springs")` with the usual snapshot, combination and
pagination checks. Atomic node deletions must explicitly remove or update every
incident spring in the same batch. Native and MCP edits share validation,
revision checks, undo and analysis identity. Memberless spring-only networks also
support static deformation animation (**Tools > Animate Static Deformation…**),
orthographic 3D report rendering, and opening the Diagrams dialog for combination
comparisons and drift checks.

Programmatic Python example for creating and solving a 2D joint-spring network:

```python
from pynitegui.qt.analysis import analyze
from pynitegui.qt.joint_springs import JointSpring, result_table
from pynitegui.qt.model import Load, Project

project = Project()
a = project.node_at(0.0, 0.0)
b = project.node_at(60.0, 0.0)
c = project.node_at(120.0, 0.0)
project.nodes[a].support = "pin"
project.nodes[b].support = "roller"
project.nodes[c].support = "roller"
project.joint_springs["S1"] = JointSpring("S1", a, b, stiffness=100.0, behavior="bilateral")
project.joint_springs["S2"] = JointSpring("S2", b, c, stiffness=200.0, behavior="bilateral")
project.loads["L1"] = Load("L1", c, "FX", 10.0)
project.validate()

result = analyze(project)
headers, rows = result_table(project, result)
for row in rows:
    print(dict(zip(headers, row)))
```

### Moving Nodes

- In Select mode, drag a node to move it with snapping. Dashed connected members
  preview the move; releasing creates one undoable edit. Escape/right-click
  cancels. Coincident nodes and collapsed members are rejected without changing
  the model. Moving geometry invalidates analysis results.
### Point and Distributed Loads

- The selector above the structure tree shows all load cases, one case, or hides
  loads. It filters load arrows and tree entries only; analysis still includes
  all loads according to the selected combination.
- For an angled point force on a node or member, choose Direction > Angle,
  then enter a signed magnitude and an angle in degrees. Angles are global,
  counterclockwise from +X: 0 points right, 90 up, -90 down, and 180 left for
  positive magnitudes. A negative magnitude reverses the chosen direction.
  The live FX/FY preview shows each component on its own line in the selected
  force units. One angled load is saved
  and edited as a single object; its components are resolved automatically for
  analysis. Negative combination factors reverse the force normally.
- Member loads can be Point or Distributed. Distributed loads use start/end
  intensities in kip/in or kN/m and start/end fractions along the member. Equal intensities
  give a uniform load; different intensities give a linear ramp, including
  triangular or sign-changing loads. Choose FX/FY for global axis loading or
  Angle for a global angled distribution; one angle applies to both endpoint
  intensities. Negative intensities reverse that direction. Intensities remain
  force per unit member length, not projected length. Select a load in the tree
  to edit it in the inspector.
  Splitting clips each loaded region and interpolates its endpoint intensities,
  preserving the original distribution without creating artificial nodal forces.
- Member forces also offer Local x, Local y, and Local angle for both point and
  distributed loads. +local x runs from the member start node to its end node;
  +local y is 90 degrees counterclockwise from that direction in the XY plane.
  Local angle is counterclockwise from +local x. These definitions are resolved
  to global FX/FY at the solver boundary, independently of PyNite's internal
  3D axis orientation. The preview always shows global components. Local loads
  rotate with member geometry, including when its endpoints are reversed.
  Split segments retain the local reference. A point force at a split becomes
  a global angled nodal load with the same vector, since a node has no unique
  member-local axes. Reassigning a local point load to a node in the inspector
  also preserves its current global vector.
### Load Cases and Combinations

- Edit > Load Cases and Combinations manages named load cases and linear
  combinations. Assign each load a Case in its creation dialog or inspector.
  Set Default chooses the case for new loads without reassigning existing loads.
  Renaming a case updates all references; a case used by loads, combinations,
  or the default cannot be deleted until those references are removed.
  Add or edit a combination by checking its included cases and entering factors.
  At least one combination is required; zero and negative factors are supported.
### Materials and Sections

- Edit > Materials opens reusable material definitions. Add or edit a name, E,
  Poisson ratio, and density. G defaults to E/[2(1+nu)]; enable **Specify independent G**
  to enter a positive finite frame/truss shear modulus in the displayed stress units.
  The effective value and Derived/Independent mode are shown in material tables
  and reports. Disable the checkbox to restore derived G. Select
  a member, choose Material in its inspector, and press Apply to assign it.
  Set Default controls newly drawn members without changing existing assignments.
  Renaming a definition updates its references; assigned/default materials cannot
  be deleted until members are reassigned and a different default is chosen.
  Library provides five reference presets: US/EU typical steel, generic aluminum,
  and C30/37 concrete with plain or reinforced-concrete weight. Search, preview
  E/Poisson ratio/G/weight density, and Add to Project. Imports do not reassign
  members or change the default. Source distinguishes Library from Custom;
  renaming retains the preset, while numerical edits make it custom.
- Edit > Sections manages reusable area, Iy, Iz, and J definitions. Choose
  Section in a selected member inspector and press Apply. Section defaults,
  renaming, deletion protection, and undo work like material definitions.
  Library opens a searchable, family-filtered AISC starter catalog. Choose the
  in-plane strong or weak bending axis and Add to Project, then assign the
  definition to members or Set Default. Imports never replace existing sections;
  duplicate names receive a suggested suffix. The Source column distinguishes
  catalog definitions from custom properties. Renaming preserves provenance;
  changing any numerical property makes the definition custom.
  Edit > Grid changes the drawing grid spacing.
### Analysis and Force Diagrams

**Edit > Analysis Method** (also in the Properties menu) selects **Linear elastic**
(default), **P-Delta elastic**, or **Iterative elastic (unilateral)** for the project. This is saved, undoable and shared
by manual, live and MCP analysis. Changing the method invalidates results. The
Analyze tooltip, result snapshot, diagram windows, CSV and printable result reports
identify the solved method; changing combinations preserves it.

**Iterative elastic** supports 2D/3D frames and axial-only trusses with one-way
behaviour. Select a truss member and set **Axial behaviour** to **Tension only** or
**Compression only** in Properties, Model Tables or bulk edit. Frame members remain
bilateral. Give a global support spring positive stiffness, then select its
**spring action**: both directions, positive displacement only, or negative
displacement only. The direction describes global translation/rotation; spring
reaction opposes displacement from its zero rest position. This is elastic
contact/lift-off, not yielding. Linear and P-Delta reject one-way definitions.
Coupled surfaces and spatial frame end releases are outside this method's scope.

The method dialog sets maximum iterations (1–500 per load step), load steps
(1–100), and switch tolerances in the displayed force/length units and radians.
Defaults are 30 iterations, one step, 1e-9 kip axial force, 1e-10 in translation
and 1e-12 rad rotation. Each **complete combination starts independently** with
all contacts active; every iteration can activate or deactivate contacts.
Applied loads ramp over the steps; imposed support motions stay unchanged.
Values within tolerance are neutral and retain their previous active state.
There is no artificial residual stiffness. Cycles, nonconvergence, missing
stiffness, nonfinite response and failed force/moment balance reject the snapshot.
At neutral contact, a separate directional stability check rejects free motions
that can open every unloaded contact. Unresolved mechanisms above 600 free
coordinates are rejected rather than accepted without certification.

Results provide **Active state** and **Iterations** tabs, matching CSV exports,
and MCP `read_results(kind="active_states"|"iterations")` with pagination.
Trial axial force is **tension positive**, unlike the usual compression-positive
member N output; inactive bars carry zero actual axial force. Spring trials are
global displacement (length/radians), not reaction; joint-spring trials use axial force. Trial values, neutral flags
and activation history belong to the analyzed snapshot and combination. Nonlinear
results must never be made by superposing independently solved cases.

Try **File > Examples > Iterative elastic**: the official 300 in foundation beam
with 24 negative-DY springs, tension-only cross-braced frame, and spring-supported
braced frame. The source revision/license are shared with the other official
examples. Foundation nodes at x=144/156 in displace about -0.19876689 in under
-40 kip; reversing the load releases all soil and recovers a pinned beam.
The cross-braced frame activates Brace1 and releases Brace2 for positive wind.
For the ground-spring frame N1 moves +0.00393088 in and N4 -0.00406912 in in
1.2D+1.0W. Its fixed source anchor nodes are exactly condensed into global ground
springs. Separate general joint-spring entities are described under Joint Springs. Gravity-only ground
support is unstable and rejected. All preserve the source's material G, explicit
loads and factors; foundation physical-beam segmentation becomes 25 editable
12 in members, while the brace types explicitly suppress bending.

![Official tension-only braced frame and converged active states](docs/assets/screenshots/iterative-braced.png)

P-Delta is available for 2D/3D **frame-only** models, including bilateral support
springs, imposed rigid-support motions and supported planar moment releases.
Coupled/uncoupled surfaces, truss members, released member translations and
spatial rotational releases are rejected for this method. The
[PyNite procedure](https://pynite.readthedocs.io/en/latest/PDelta.html) preloads
**each complete combination independently**, then adds its geometric stiffness;
nonlinear combinations are never made by superposing solved cases. Progress names
the combination and geometric-stiffness/second-order phases. This adapter exposes
no artificial convergence percentage or displacement tolerance: the locked engine
uses an elastic preload and a geometric-stiffness solve for ordinary bilateral frames.
Inclined/prescribed support constraints additionally update geometric stiffness
until their free physical equations close, with a maximum of 30 updates and
unchanged instability/equilibrium rejection.
Failure, nonfinite values or nonpositive effective stiffness reject the snapshot.
The usual worker cancellation and stale-reply checks apply throughout.

Use explicit intermediate joints along slender members and compare refinements to
resolve member curvature. Loads retain their defined directions. This is elastic
second-order frame analysis, not a general large-rotation solver, a buckling-load
finder or material plasticity. Concrete frames use only the assigned elastic
stiffness; no concrete cracking, reinforcement yielding or plastic slab effects
are introduced. The equilibrium tab retains the usual force residual/tolerance
checks but omits undeformed-geometry moment balance for P-Delta and explains why.
PyNite's approximate second-order force recovery can leave force residuals above
those strict numerical tolerances; these remain visible rather than being hidden
by relaxed tolerances. Inspect them and refine the model. Numerical envelopes
compare independently solved combinations, never combine their responses.

Steel plasticity uses the separate **Tools > Steel Pushover** workspace documented
below. Its accepted first-order steel I-section scope does not combine with
P-Delta or supply reinforced-concrete/plate plasticity. Concrete cracking,
reinforcement yielding and slab plasticity require a separate validated formulation.

- Use Pan (P) to drag the view, the mouse wheel to zoom, and Fit (F) to frame it.
- Analyze (F5) runs PyNite in an isolated worker process supervised off the GUI
  thread. The status bar shows a busy indicator and actual phases: checking the
  model/supports, building the model, solving combinations, checking stiffness,
  and collecting the snapshot. It does not invent a percentage or completion
  time. The stop icon cancels even during numerical solves or diagnostics and
  waits for worker cleanup; editing remains available while analysis runs.
  A rerun retains the last valid results until a new snapshot succeeds. Cancelled
  or failed reruns do not remove them; engineering edits still invalidate results
  normally, and stale worker replies are rejected. Unit-only changes can be made
  during a solve without changing the physical model. Closing while analysis
  runs cancels the worker first, then uses the normal unsaved-change prompt.
  Reactions and nodal displacements
  appear in Results. Choose a combination above the result table to update
  reactions, displacements, deformation, and factored load annotations without
  another analysis. Deformed overlays the displaced members. Its toolbar offers
  Auto (maximum displayed displacement is 15% of the model extent), True Scale
  (1x), and Custom amplification. The current factor and actual maximum sampled
  displacement are shown separately; scaling never changes analysis results.
  The maximum is sampled at 41 positions per member, not an exact extremum search.
  **Straight preview (approx.)** instead joins displaced member ends without
  sampling interior bending, reducing display work for large frames. Its labelled
  nodal maximum and Auto factor describe only those end translations. A loaded
  beam whose end positions stay fixed can therefore look undeformed in this
  approximate mode. **Sampled curves** restores the existing bending shape.
  Switching changes no model definitions, solved values, numerical probes or
  reports. The choice survives combination, unit and theme changes and is disabled
  while deformation/results are unavailable.

  [![Cantilever straight deformation preview with undeformed reference and nodal-only maximum](docs/assets/screenshots/straight-deformation-preview.png)](docs/assets/screenshots/straight-deformation-preview.png)

  The straight red preview connects displaced ends; the original member remains
  visible as a reference. Switch back to Sampled curves to inspect bending.
  Fit (F) includes the visible deformed shape. Diagrams opens whole-structure axial, shear, and bending moment
  diagrams with one common amplitude scale for every member.
  Whole Structure also offers Default/Opposite side and Reverse display signs.
  Side changes placement only; sign reversal changes plotted values and labels
  the convention in the title (+ tension for reversed axial diagrams).
  These per-window controls survive unit/combination/theme changes but do not
  change Member Detail, numerical tables, CSV, analysis results, or saved models.
  Whole-structure labels use screen-space collision checks, prioritize member
  IDs, and add leader lines when moved away from their values. If no readable
  placement exists, a crowded label is omitted; zooming/resizing retries it.
  Labels stay within the plot and use the same placement logic in print images.
  Numerical tables and Member Detail remain the authoritative way to inspect
  every value; label placement never changes geometry or computed results.
  New diagram windows start with the standard convention. Member Detail
  provides axial force, local shear, bending moment, and transverse deflection
  plots for any member, sharing one distance axis.
  Supports and Loads toggles show/hide rigid restraints, spring symbols/stiffness,
  and combination-factored manual/generated loads on Whole Structure. Moment
  arrows respect the global clockwise/counterclockwise sign. Symbols share their
  geometry with the editor; spring/load labels avoid other text and symbols.
  Member Detail shows end support/spring and local-release context plus loads on
  that member and its end joints; longer load summaries are available by hovering.
  Joint loads in this context describe applied loads, not the member's share.
  Printed diagram choices inherit these toggles. Envelopes do not depict a single
  load state because their bounds can come from different combinations.
  In Member Detail, enter a distance or click a plot to inspect N, Fy, Mz, and dy.
  Left/Right side selects one-sided values at point-load jumps. Dashed cursors
  align all four plots. Member Results lists start/end values and solver minimum/
  maximum values for each member in local axes and current units; each extrema
  column is independent, not a set of forces at one common station.
  Diagram windows have their own combination selector and retain the analyzed
  snapshot even when the editor changes. The inspector always edits original
  case values, not the factored values displayed after analysis.
**2D Whole Structure** also has independent **Node/member IDs**, **End values**
and **Sampled extrema** checkboxes beside the existing Supports/Loads controls.
IDs affects node/member names; load descriptions follow Loads. End values shows
ordinates at member endpoints. Sampled extrema shows the minimum/maximum among
plotted samples, which can occur at endpoints too. Turn off both numerical
controls for a curve-only drawing. Coincident labels are deduplicated and dense
labels still use collision handling. These are display settings: Member Detail,
tables, CSV and solver results remain unchanged. Controls
survive combination/unit/theme changes. Use result tables for solver extrema;
sampled labels are not an independent exact-extremum search. Whole-structure 3D
overlays and orthographic print projections now have matching independent
ID/end-value/sampled-extrema choices. The 3D view retains its context Labels master.

[![2D diagram window with independent ID, end-value and sampled-extrema controls](docs/assets/screenshots/diagram-controls.png)](docs/assets/screenshots/diagram-controls.png)

*End values is off here; Sampled extrema remains on, so an endpoint that is also
a plotted extremum can still have a numerical label.*

**Main-canvas member results**

After analysis, the resizable **Results** dock provides a compact **Canvas**
selector: Model, Deformation, Axial N, Shear Fy and Moment Mz in 2D; spatial
frames offer N, Vy, Vz, T, My and Mz. Use the existing combination selector above
it. These controls change the main view without opening a diagram window or
rebuilding unapplied Properties inputs. Separate Member Detail/diagram windows
retain their own analyzed snapshot and selections. Model hides force overlays;
Deformation uses the existing amplification/shape toolbar. The legacy Deformed
control can still add a deformed reference beside a force overlay.

**Offset diagrams** use local solver signs and the indicated positive local
axis for placement, with one automatic geometric scale across members; Diagram
scale multiplies that display amplitude. N is positive in compression. This
local-axis convention is independent of Whole Structure's canonical placement
and optional sign reversal in the separate 2D diagram window.

**Signed colour map** colours the undeformed member spans instead of offsetting
them. Negative values are blue/dashed, positive values orange/solid and zero
values grey/dotted. The numerical legend shows units, the current sampled range
and a symmetric negative/zero/positive colour scale. That scale uses the largest
absolute member sample over **all analyzed combinations in the same snapshot**;
changing combination therefore preserves colour meaning. Diagram amplitude is
disabled for colour maps. Sign crossings split at zero and coincident one-sided
samples at load jumps do not create a false connecting span. The range describes
samples, not a replacement for solver-extrema tables. Unit/theme changes retain
the selection and canonical scale. These are member-force/moment maps, not slab
stress contours. The existing 3D PNG export includes the rendered map/legend;
printed reports retain their existing diagram options.

Select a member or click its undeformed reference geometry to inspect it. The
**From start** field sets a precise distance along that member; **Left side** and
**Right side** choose the one-sided solver value at load/segment boundaries.
The dock lists signed local force/moment/displacement values with units, and a
probe marks the undeformed station in 2D/3D. Spatial clicks project the picked
reference point onto the member axis. Additive selection preserves the current
probe; the member selector can choose a different inspected member. Probe
stations remain at the same physical distance through combination/unit changes.

The existing analysis-status label identifies current, outdated and retained
results. Engineering edits invalidate the main-canvas results and probe as
usual; no stale field is presented as current. Canvas controls never analyze,
change model definitions or replace the numerical result snapshot. Surface-only
stress inspection remains a separate engineering milestone.

[![Main-canvas signed shear map and exact member station inspection in the Results dock](docs/assets/screenshots/canvas-colour-results.png)](docs/assets/screenshots/canvas-colour-results.png)

[![Spatial member colour map with shared numerical scale and station probe](docs/assets/screenshots/spatial-colour-results.png)](docs/assets/screenshots/spatial-colour-results.png)

**Static deformation animation**

After solving, choose **Tools > Animate Static Deformation…** or the animation
button in the Results toolbar group. The separate native window retains that
analysis snapshot and method, even if the editor is changed or reanalyzed.
The combination selector switches only among that snapshot's solved states.
Member paths are sampled once per combination with the existing recovery rules;
solved surfaces use nodal wireframes. No solver calls are made during playback.

Use **Play/Pause**, **Reset**, or set **Displacement fraction** from 0 to 1 to
inspect a frame. A smooth loop cycles from the reference to the fully amplified
shape and back. **Loop (display seconds)** is a display duration, not physical
response time. This is not a dynamic/modal result, and it does not depict
cross-section twisting. Dashed reference geometry stays fixed. Axis limits
include the full displayed excursion and remain fixed during playback; standard
plot pan/zoom and 3D rotation remain available. Auto scales peak motion to 15%
of the largest model extent; True scale uses 1x and Custom uses the entered
factor. The reported sampled/nodal peak is unamplified.

Changing combination or amplification pauses and resets the fraction. Changing
duration pauses; pause/resume retains phase. Unit/theme changes preserve the
fraction and cached canonical data. Hiding or closing the window, or changing
MCP control mode, pauses playback. Model/result edits never change the retained
field; the main animation action is disabled when current results are invalid.

The plot Save button pauses playback before opening the file dialog, freezing
the frame and its metadata together. It exports the current PNG/SVG frame with snapshot identity,
method, units, combination, amplification and fraction metadata. The visible
plot title records the fraction and amplification; its footer identifies the
analysis. This exports a still frame, not a movie. Playback and export do not
edit model definitions or numerical results.

[![Native static deformation animation with fixed reference and amplified displacement field](docs/assets/screenshots/static-deformation-animation.png)](docs/assets/screenshots/static-deformation-animation.png)

### Steel Pushover

Development adds **Tools > Steel Pushover**, a separate native workspace for
first-order plastic response of unreleased bilateral 2D/3D frames. F5 and the
saved linear/P-Delta/Iterative elastic choice retain their existing meanings.
Static snapshots, modal results and pushover histories have independent identities.
This implements PyNite's steel I-section axial/biaxial-bending interaction surface
at explicit member ends. It does not supply reinforced-concrete plasticity,
P-Delta/plastic interaction, hardening, shear or torsional yielding, connection
failure, fracture or a post-mechanism path. A section label alone does not certify
that the interaction law is appropriate for that section or connection.

**Define the plastic sections**

In **Materials**, enable **Assign steel yield stress for I-section pushover** and enter positive `fy` in the
displayed stress unit. In **Sections**, enable the steel plastic profile, enter
positive plastic section moduli `Zy` and `Zz` about the member's local axes, and
select a material with explicit yield strength. Moduli display in cubic section
length units, for example in³ or mm³. Members assigned this profile must use its
bound material. Renaming a material updates bindings; deleting a bound material
is blocked. Supplied plastic properties have custom provenance: elastic material/
section catalogs do not certify yield strength or plastic moduli automatically.

Material `fy` alone does not enable plasticity. Sections without a plastic profile
remain elastic in a mixed frame. All profiles remain elastic under static and
modal analysis. Standalone surface/plate materials remain elastic-only.

**Configure the path**

Choose an elastic **preload combination** and a separate **full push pattern**.
The path is `preload + λ × push`, with λ increasing from zero to one. Combination
factors retain their full signed values; the step count divides the entire push
pattern uniformly. The preload must remain strictly inside the yield surface,
including conservative interior section checks. Member loads, generated self-weight
and nodal loads may form the preload.

Push increments accept joint forces/moments and member-end point loads. Member-end
loads transfer exactly to the same joint with their defined global/local direction
and roll. Interior point loads and distributed member loads in the push pattern
are rejected: their incremental fixed-end-force/plastic recovery is not validated.
Define an explicit nodal push pattern; do not replace distributed loads without
checking the intended physical loading and discretization.

Select a free control node/DOF and a positive **absolute stop limit** in length
units or radians. Motions include preload. If the preload already reaches the
limit, the history contains step zero only. Select the supported nodes and global
reaction component to sum for the capacity curve. Force reactions retain global
signs. Reaction moments include force lever arms about the first model node; that
origin is recorded in snapshot metadata. The curve includes total preload effects,
not just the increment. **Plot magnitudes** changes the plot only; tables and
archives always preserve signed quantities.

Use 1–2000 load steps, bounded step retries and dimensionless yield-surface
overshoot tolerance (default 0.01; maximum 0.02). Increasing the tolerance does not
establish accuracy. Compare refinements of both increments and explicit member
nodes at potential hinge locations. A conservative interior interaction bound
can require more nodes even when no endpoint has reached yield. Model/history
size is bounded; reduce steps or model size if the request exceeds that limit.
Inclined/imposed supports, unilateral entities, trusses, surfaces and frame-end
releases are excluded from this initial plastic workflow.

**Inspect checked steps**

The workspace contains Capacity, Joint motions, Reactions, Member-end actions and
Equilibrium tables. Select any accepted step, including zero for preload. The
capacity plot shows the full checked history and selected step. The adjacent
**undeformed end-yield map** marks member ends at the interaction surface; it is
not a plastic-rotation or deformed-member plot. Member forces are **local
node-on-member end actions**: the two ends do not share the usual internal-force
cut convention. `Φ` is dimensionless and blank for elastic-only sections. An end
at Φ ≥ 1 reaches the yield surface; that alone does not quantify ductility.

Every recorded increment passes finite-value, free-joint equilibrium, independent
global force/moment balance, end/interior interaction and tangent checks. The
plastic tangent is checked against the physical elastic stiffness scale, avoiding
false stability from cancellation roundoff. Failed increments are not recorded.
A newly formed mechanism may end the history at its last checked limit point.

**Current** means the full pattern or configured displacement stop was reached.
**Partial** means only the checked prefix is available: inspect `termination`,
`message`, `accepted_factor`, and `complete=false`. It does not establish the full
requested response. Reasons include a mechanism/limit state, excessive yield
overshoot, unresolved interior yielding or nonconvergence. If no push step can be
accepted, the job fails. Cancellation and model changes cannot create a current
snapshot. A previous native snapshot stays visible with an explicit previous/
outdated label; MCP rejects stale reads. Jobs share the usual busy, cancellation
and session/revision lifecycle.

Export the selected table as CSV, a stamped PNG/SVG of the capacity/end-yield map,
or a JSON snapshot containing source model, configuration, engine version,
termination and every canonical accepted-step array. Pushover settings/results
live in this workspace and archive; frame project files retain the profile inputs.

**Hand-check examples**

**File > Examples > Steel pushover** provides three editable checks and opens the
workspace with matching settings:

- **Plastic Redistribution:** a 240 in propped beam, two explicit members, fixed
  left end, pinned right end, central downward 24 kip push. E = 29000 ksi,
  Iz = 100 in⁴, fy = 50 ksi and Zz = 20 in³ give Mp = 1000 kip-in. First yield
  occurs at `16 Mp/(3 L) = 22.222222 kip`; the ideal mechanism load is
  `6 Mp/L = 25 kip`. Before yield, central flexibility is `7 L³/(768 EI)`;
  after the fixed-end hinge forms it is `L³/(48 EI)`. The independent final
  displacement is **−1.142068966 in**. With 500 increments the checked response
  is approximately **−1.141969655 in**; compare 100, 500 and finer steps.
- **Mechanism Limit:** the same beam with a requested 26 kip push and 1000 steps.
  Expect **Partial / limit_state** near 25 kip. This deliberately requests a
  response beyond the ideal mechanism; the application does not continue it.
- **Weak-Axis Plasticity:** spatial planar constraints and a 90° member roll put
  bending about local y, with Iy = 30 in⁴ and Mp = fy Zy = 500 kip-in. A 12 kip
  push gives first yield at 11.111111 kip and collapse at 12.5 kip. The independent
  final displacement is **−1.903448276 in**. Inspect local My and global reactions.

![Steel redistribution capacity curve, checked steps and end-yield locations](docs/assets/screenshots/steel-pushover.png)

The two pinned official pushover scripts additionally request P-Delta. They remain
pending until that combined formulation is independently validated; the three
examples above are explicit first-order checks, not substitutes claiming identical
source assumptions. See [PyNite's pushover description](https://pynite.readthedocs.io/en/latest/pushover.html)
for its interaction/increment concepts; Brecon's accepted scope is the one above.

**Combined P-Delta/plastic prerequisite (development study, 2026-11-03)**

The locked PyNite 3.0.0 public pushover API has no P-Delta option. The newer
3.2.1 API has it, but availability alone does not establish the combined workflow.
Brecon continues to request first-order pushover explicitly when that option
exists. Choosing P-Delta for the ordinary frame solve does not change the
separate Steel Pushover workspace.

A test-only study checks the elastic prerequisite before attempting plastic
qualification. It uses a 120 in cantilever with EI=2,900,000 kip-in² and a 1 kip
lateral tip force. Large axial area and deliberately high yield strength isolate
bending/geometric response: every measured interaction stays below 1e-10, so these
are mathematical elastic checks rather than a steel section/design example.
Compression ratios N/Ncr=0, 0.1 and 0.3 use `Ncr=pi² EI/(4 L²)`. Two paths apply
either constant compressive preload followed by lateral push, or simultaneous
axial/lateral increments from zero.

Independent references solve `EI*d4w/dy4 + N*d2w/dy2=0`: a closed-form
trigonometric/hyperbolic field is cross-checked against a state-transfer solution
and separately assembled Gauss-integrated Hermite energy. Controls include
2/4/8 explicit members, 20/100/400 increments, signed/zero lateral forces, XY/YZ
and translated origins. The ordinary elastic P-Delta solver and zero-axial
first-order pushover are separate controls. Global moments use actual deformed
lever arms, including axial shortening. The elastic displacement-field gate is
0.1%; the independent moment residual gate is 0.012 kip-in for the 1 kip/120 in case.

| Fine-mesh case, N/Ncr | Raw engine field error | Isolated half-axial diagnostic |
| --- | --- | --- |
| Constant preload, 0.1 | 12.20% | Below 0.000003% |
| Constant preload, 0.3 | 73.49% | Below 0.00003% |
| Simultaneous ramp, 0.3, 400 increments | 6.63% | 16.49% |

The raw pushover geometric stiffness receives the **difference** between opposite
member-end axial actions, twice the physical axial force for a uniform-force
member. A test-only half-axial patch isolates this defect and restores constant-
preload convergence, but does not fix the ramp. With changing N, that diagnostic
approaches `integral_0^1 H*C(lambda*N) d lambda`, rather than the static equilibrium
value `H*C(N)`. At N/Ncr=0.3 it is within 0.05% of that incomplete compliance
integral after 400 increments, while remaining about 16.5% away from the correct
displacement field. Joint force closure alone misses this error; deformed moment
balance also fails. Increment refinement is insufficient.

![Raw P-Delta pushover fails the elastic prerequisite; a half-axial diagnostic fixes constant preload but still fails changing-axial-load equilibrium](docs/assets/screenshots/combined-pushover-prerequisite.png)

[Download the 62-record prerequisite report](docs/assets/combined-pushover-prerequisite.json).
It records engine/source hashes, controls, moments and full-precision errors.
`diagnostic_checks_passed: true` means the controls/reference checks succeeded;
**`elastic_prerequisite_passed: false`**, **`combined_plastic_validated: false`**
and **`production_ready: false`** retain the rejection. The patch is isolated and
restored on normal and exceptional exits; application code never imports it.
No installed dependency or production solver is modified. The two official
P-Delta/plastic scripts remain pending, along with corrected equilibrium,
plastic interaction/unloading/tangent/stability and accepted-step validation.
See the [upstream API implementation](https://github.com/JWock82/Pynite/blob/main/Pynite/FEModel3D.py)
for the optional engine path; the measured report is specifically for 3.2.1.

Reproduce with a Python environment containing PyNite 3.2.1 and this project's
dependencies (the locked 3.0 environment instead reports its missing API):

```sh
python -B scripts/benchmark_combined_pushover.py --output /tmp/combined-pushover.json --figure /tmp/combined-pushover.png
python -B scripts/test.py test_combined_pushover test_pushover
```

**Bounded elastic correction (development study, 2026-11-03)**

A separate test-only candidate now resolves both identified defects for the
elastic cantilever cases. It uses the physical tension-positive mean member-end
axial action, `N=(f_jx-f_ix)/2`, and re-equilibrates the complete load target at
each fraction. It does not sum displacement increments from a changing compliance.
The original negative report, figure and hashed helper files remain unchanged.

The unknowns are free joint motions and one mean axial action per explicit
member. With the engine's elastic and unit geometric operators, the residuals are
`r_u=assemble((Ke+N*Kg_unit)*u)-P` and `r_N=N-(f_jx-f_ix)/2`. A full analytical block
Jacobian includes derivatives with respect to both motion and axial action.
Scaled linear solves and a residual-decreasing line search close both equations;
all stored states must have resolved positive effective elastic stiffness and
remain strictly below endpoint yield. Failure returns no trial result. The
candidate owns this solve and does not patch an installed dependency or call its
incremental pushover path. This is an elastic algebraic correction, not a plastic
return mapping or a general finite-rotation frame formulation.

Independent checks retain the same 0.1% displacement-field and 0.012 kip-in
moment gates. At N/Ncr=0.3, eight explicit members give **2.63e-7 relative field
error** (about **0.0000263%**) for both constant preload and simultaneous ramp,
and about **0.000617 kip-in** deformed-moment residual. The tip displacement is
approximately **0.282600207 in**, versus the continuum **0.282600282 in**.
One, 20, 100 and 400 increments give the same endpoint within numerical precision.
The earlier half-axial ramp's approximately 16.5% error is removed in these cases.

![Total-state elastic correction restores mesh convergence and increment-independent equilibrium while preserving the original negative baseline](docs/assets/screenshots/equilibrated-column.png)

[Download the 36-record corrected elastic report](docs/assets/equilibrated-column.json).
It records **`bounded_elastic_checks_passed: true`**, while retaining
**`plastic_validated: false`** and **`production_ready: false`**. Source and engine
hashes, plus the frozen prior-report hash, identify the measured implementations.
The scope is a 120 in cantilever with EI=2,900,000 kip-in², deliberately large
axial area and high strength, N/Ncr=-0.3/0/0.1/0.3, 2/4/8 members, XY/YZ and
translated origins. Signed/zero loads, independent Hermite energy, rotations,
axial closure, analytical-Jacobian central differences, nonproportional elastic
load reversal and length/force scaling are separately checked. Yielding,
nonpositive effective stiffness, nonconvergence, nonfinite loads, member loads,
springs, releases and imposed motions are rejected. Dense Newton matrices are
not retained in the bounded step history.

Passing these elastic cases is necessary but does not validate plastic yielding,
material unloading, biaxial interaction, plastic tangents, limit points or general
frames. The application keeps its checked first-order workflow, and both official
combined P-Delta/plastic examples remain pending. The elastic load-reversal test
is not a material unloading test.

```sh
python -B scripts/benchmark_equilibrated_column.py --output /tmp/equilibrated-column.json --figure /tmp/equilibrated-column.png
python -B scripts/test.py test_equilibrated_column test_combined_pushover test_pushover
```

**Local steel-section return map (development study, 2026-11-04)**

The next prototype adds actual local yielding, elastic unloading and reverse
yielding for the stated interaction polynomial. It operates at one force point,
with resultants `(N, My, Mz)` conjugate to axial strain and two curvatures. These
are section variables; no mapping to member-end rotations or a plastic-hinge
length is supplied. Application Steel Pushover keeps its existing formulation.

The local candidate uses an additive elastic/plastic strain decomposition and
backward-Euler associated flow with a nonnegative plastic multiplier. Its four
consistency equations solve the three normalized returned resultants plus that
multiplier in the elastic compliance metric. Signed gradient and Hessian terms
retain the force signs. The algorithmic material tangent is the derivative of
that converged system at fixed committed history. These are standard local flow
and complementarity concepts; see the [GetFEM small-strain plasticity theory](https://getfem.org/userdoc/model_plasticity_small_strain.html).

Committed plastic strain and accumulated dissipation are immutable. A failed
return leaves them untouched. Each successful plastic update checks consistency,
strain decomposition, nonnegative plastic work, tangent symmetry/positivity and
resolved positive tangential yield-surface curvature. The elastic stiffness and
capacities are normalized before solving; length/force scaling and reflected
force axes preserve the response. This is perfect plasticity without hardening,
fracture, reinforced-concrete cracking or a general cyclic steel material model.

**Measured scope:** C=diag(EA, EIy, EIz) for E=29000 ksi, A=10 in², Iy=30 in⁴,
Iz=100 in⁴, with capacities `(500 kip, 500 kip-in, 1000 kip-in)`. Three pure-resultant
cycles each use 1, 10 and 40 subdivisions per path segment. Across 927 local
updates, forces, plastic strain and dissipation match independent scalar
perfect-plastic references; normalized force error is below 3e-15. Endpoint work,
elastic-energy change, plastic work and backward-Euler numerical dissipation
close separately. Unloading recovers the elastic tangent; reversal reaches the
opposite yield force with the correctly signed plastic strain increment.

Twenty-four mixed returns cover three local branches in all eight sign octants.
An independent SLSQP optimizer with numerical constraint derivatives converges
from all 192 starts for these cases; normalized returned-force agreement is
within 5e-8. Central-difference force derivatives agree with the algorithmic
tangent to better than 2e-10 relative error. Multiple agreeing starts are a
bounded cross-check, not a proof of global uniqueness.

**Excluded region:** the original polynomial's elastic domain is not globally
convex. Let `a=sqrt((sqrt(18)-2)/7)`. The two points
`1.0002*(a+0.1, 0, a-0.1)` and `1.0002*(a-0.1, 0, a+0.1)` each have
Phi approximately **0.998458**, while their midpoint has Phi approximately
**1.000544**. Thus two elastic points can have an inelastic midpoint. Independent
second differences also confirm negative tangential curvature near this region.
The local return-map candidate explicitly rejects nonpositive/unresolved surface
curvature. It preserves the given equation; no convexification or replacement
law is silently introduced. A local curvature guard does not certify the global
yield domain or all return-map branches.

![Local steel-section yielding and reversal match exact scalar references; the nonconvex interaction region is explicitly excluded](docs/assets/screenshots/section-return.png)

[Download the 33-record local section report](docs/assets/section-return.json).
It records **`bounded_local_section_checks_passed: true`**, alongside
**`global_yield_domain_convex: false`**, **`frame_plastic_validated: false`** and
**`production_ready: false`**. New source hashes and frozen prior-report hashes
preserve the earlier evidence. The research code imports no application solver
and modifies no installed engine.

General constitutive qualification, branch selection through the nonconvex region,
member/hinge compatibility, geometric/material frame tangents, interior yielding,
limit states and both official combined P-Delta/plastic examples remain pending.
Existing first-order benchmarks establish their documented cases; they do not
establish a globally convex associated section law or the new frame formulation.

```sh
python -B scripts/benchmark_section_return.py --output /tmp/section-return.json --figure /tmp/section-return.png
python -B scripts/test.py test_section_return test_equilibrated_column test_pushover
```

**Constant-resultant segment compatibility (development study, 2026-11-11)**

A test-only adapter now connects section strains/curvatures to segment extension
and rotations through an explicit plastic-zone length. This checks the next
compatibility step without assuming a full frame element. The three conjugate
pairs are N/extension, My/rotation-y and Mz/rotation-z. Resultants are constant
along the segment: uniform axial force or pure end couples, not a transverse-load
bending diagram.

For segment length L, zone length lp and section stiffness C, compatibility is
`u = L*C^-1*f + u_p`. The equivalent elastic stiffness is therefore `C/L`.
The plastic zone contributes `lp*C^-1*f + u_p`; the elastic remainder contributes
`(L-lp)*C^-1*f`. Adding a second full-length elastic beam would double-count
flexibility. Plastic section strain/curvature is `u_p/lp`. Plastic dissipation
is total segment work, while its zone density is that work divided by lp.

Independent scalar bar and pure-couple references check all three axes through
yield, unload and reverse yield for lp=3/12/60/120 in and L=120 in. For the
strong-axis example, EI=2,900,000 kip-in² and Mp=1000 kip-in give elastic yield
rotation 0.0413793103 rad. At 1.5 times that rotation, every tested lp gives
M=1000 kip-in, plastic rotation 0.0206896552 rad and plastic work 20.6896552 kip-in.
Plastic curvature varies with lp; total rotation, force and work remain identical
for this perfect-plastic, constant-resultant problem.

Checks cover elastic energy partition, endpoint-work balance, a mixed-force
consistent tangent differentiated with respect to segment deformations, and
immutable history when a return is rejected. The existing nonconvex-region
rejection carries through. These are five new regression checks, not a general
hinge-length calibration or a 12-DOF member. Moment gradients, hinge location,
member-end sign/rotation transformations, interior yielding, geometric/material
frame tangent and combined P-Delta/plastic qualification remain open. The
application solver and official-example status are unchanged.

```sh
python -B scripts/test.py test_segment_compatibility test_section_return test_equilibrated_column
```

**Bending-gradient and zone-location compatibility (study, 2026-11-11)**

A separate test-only planar Euler–Bernoulli compatibility kernel now integrates
linear internal bending moment with explicitly located, piecewise-constant
prescribed plastic-curvature zones. For signed nodal end moments q, its internal
moment basis is `B=[-(1-x/L), x/L]`. Basic rotations subtract chord rotation;
flexibility is `integral(B^T*B/EI dx)` and prescribed plastic basic rotation is
`integral(B^T*kappa_p dx)`. Elastic nodal stiffness recovered through the chord
transformation matches the standard four-coordinate beam matrix and rigid modes.

For a 120 in cantilever with a 12 in zone at prescribed curvature 0.001 rad/in:

| Zone (in) | Plastic tip rotation (rad) | Plastic tip translation (in) |
| --- | --- | --- |
| 0–12 | 0.012 | 1.368 |
| 54–66 | 0.012 | 0.720 |
| 108–120 | 0.012 | 0.072 |

These follow independent integrals `theta_p=integral(kappa_p dx)` and
`w_p=integral((L-x)*kappa_p dx)`. Equal plastic rotation therefore does not imply
equal translation. Splitting a zone into adjacent pieces preserves compatibility.
Multiple signed zones, force/length scaling and `q dot v_p=integral(M*kappa_p dx)`
are checked. This last quantity is prescribed-curvature work, not a claim of
nonnegative constitutive dissipation; no flow rule generates these curvature fields.
Overlapping, nonfinite and out-of-member zones are rejected.

The kernel does not solve plastic section forces, distributed member loads,
P-Delta, a nonlinear tangent or a frame. It verifies one planar kinematic bridge
needed by later member integration; constitutive/global branch selection and
combined frame qualification remain open.

```sh
python -B scripts/test.py test_beam_gradient test_segment_compatibility test_section_return
```

**Generated pure-bending plasticity (member study, 2026-11-11)**

A test-only two-node planar material element now generates plastic curvature
from four imposed nodal bending coordinates. Cubic Hermite kinematics give a
linear curvature field. The pure-Mz restriction of the section law reduces to
elastic/perfect-plastic clipping at ±Mp; axial force and minor-axis moment are
excluded. Unlike the preceding prescribed-curvature study, each update computes
its plastic curvature and dissipation from the committed material history.

Committed curvature is stored as an immutable continuous piecewise-linear field
on normalized member coordinates. Each trial splits intervals exactly where the
elastic trial curvature crosses ±Mp/EI. Three-point quadrature then integrates
nodal internal forces, stored energy, dissipation and the consistent material
tangent over those intervals. Only roundoff-collinear knots are merged; history
size and imposed curvature are bounded. Changed member configurations, nonfinite
motion and invalid history are rejected without advancing the input state.

For L=120 in, EI=2,900,000 kip-in² and Mp=1000 kip-in, an imposed field
`kappa(s)=(Mp/EI)*(1.8-2.6*s)` produces a positive plastic-loading region extending
to x=36.9230769 in. Independent clipped-moment integration verifies the equivalent
nodal forces and plastic work. Uniform-curvature cycles match exact scalar yield,
unload and reverse-yield references. Nonuniform histories match the earlier full
section return map pointwise and close the endpoint-work/elastic-energy/plastic-
dissipation identity, including numerical dissipation. Moving-front force
finite differences verify the material tangent away from branch-switch points.
Rigid modes, symmetry, unit scaling and rejected-state ownership are also checked.

These are displacement-based finite-element material integrations for imposed
kinematics. A single element does not enforce pointwise stress equilibrium through
a yielded front or solve a member boundary-value problem. A fully yielded tangent
can vanish; it is not a certified stable frame solution. Global equilibrium,
mesh refinement, axial/biaxial interaction, geometric tangent, P-Delta and official
combined examples remain pending. Application analysis behavior is unchanged.

```sh
python -B scripts/test.py test_plastic_bending_member test_beam_gradient test_segment_compatibility test_section_return
```

**Global propped-beam equilibrium and failed mesh gate (study, 2026-11-11)**

A test-only assembly now solves the pure-bending elements together for nodal
transverse loading on a fixed/pinned propped beam. Newton iterations assemble
internal force and material tangent; a line search closes free-coordinate
residuals. Every trial uses the previous committed element histories, and only
a converged state with a resolved positive supported tangent returns a new
immutable global history. Applied nodal couples are excluded from this bounded
workflow. No axial force, frame geometry update or P-Delta is supplied.

Elastic solutions match the independent central-load propped-beam displacement,
reactions and moments on all tested meshes. After yielding, total force/moment
balance closes, elastic unloading preserves plastic curvature/dissipation, and
10/40 proportional load increments agree. However, the ideal-hinge reference
is not yet reproduced accurately enough:

| Segments | Midspan displacement at 24 kip (in) | Fixed-support moment (kip-in) |
| --- | --- | --- |
| 2 | -1.046001625 | 1077.337041 |
| 8 | -1.048773831 | 1075.033044 |
| 32 | -1.093774694 | 1037.943302 |
| Independent ideal-hinge reference | -1.142068966 | 1000 |

The reference uses L=240 in, EI=2,900,000 kip-in², Mp=1000 kip-in, first yield
`16*Mp/(3*L)` and mechanism load `6*Mp/L`. The 32-segment displacement and support
moment still miss separate **1% gates** by about 4.23% and 3.79% respectively.
The regression explicitly retains these failed qualification gates; passing
numerical equilibrium is not member validation. The displacement-based material
field limits plastic localization and pointwise end-moment admissibility even
when the assembled nodal equations close.

A further check found that positive discrete tangent alone can accept a load
above the physical mechanism. An independent kinematic work bound now rejects
that overload: unit midspan displacement with base/interior hinge rotations
2/L and 4/L has plastic work capacity `6*Mp/L`. For the central-load benchmark,
the 26 kip request is rejected before committing a trial state. For other
transverse nodal patterns this is only a necessary mechanism bound, not a general
capacity certificate. Nonconvergence, invalid loads and mismatched mesh histories
also leave committed histories untouched.

Results retain `production_ready=false`. Resolving localization, pointwise
stress admissibility and the 1% mesh gates remains required before broader
member/frame integration or combined P-Delta/plastic qualification. Application
analysis and both pending official combined examples remain unchanged.

```sh
python -B scripts/test.py test_plastic_beam_chain test_plastic_bending_member test_segment_compatibility test_section_return
```

**Explicit point-hinge propped-beam formulation (study, 2026-11-11)**

A separate concentrated-plasticity prototype now reproduces the ideal-hinge
reference without the preceding distributed-curvature mesh error. It adds one
zero-length plastic rotation at the fixed end of an otherwise elastic beam.
The plastic end moment is work-conjugate to that rotation. An exact active-set
solve enforces elastic unloading or signed yield at ±Mp, global equilibrium and
nonnegative plastic rotation work. This is an explicit change of localization
model; the earlier distributed-curvature implementation and its failed gates
are preserved unchanged.

The elastic strain energy is evaluated with the base hinge rotation subtracted
from the first member's elastic end rotation. The supported elastic equations
and active plastic consistency equation are solved together. Every recovered
member-end moment is checked against capacity. A second hinge or the independent
25 kip mechanism bound terminates this bounded formulation without returning a
trial state. Positive supported tangent alone is not used as a capacity certificate.

For the same L=240 in, EI=2,900,000 kip-in², Mp=1000 kip-in propped beam at 24 kip:

| Segments | Midspan displacement (in) | Fixed-support moment (kip-in) |
| --- | --- | --- |
| 2 | -1.142068966 | 1000 |
| 8 | -1.142068966 | 1000 |
| 32 | -1.142068966 | 1000 |

Both 1% gates pass; the largest measured relative displacement error in this
comparison is below 2e-12. The result is independent of tested mesh and load-step
count. Plastic base rotation is approximately 0.00220689655 rad and accumulated
plastic work is 2.20689655 kip-in. Independent pre/post-yield displacement and
reaction formulas, elastic unloading, reverse yield, the differentiated supported
tangent and incremental energy balance are verified. A fixed committed history
is used when differentiating or evaluating a trial.

Scope remains central transverse loading of this planar propped beam, small
deflection, scalar perfect-plastic base moment and elastic remaining members.
There is no axial/biaxial interaction, arbitrary hinge placement, general frame,
P-Delta or application integration. `production_ready=false` remains explicit.
Passing this point-hinge benchmark does not qualify the distributed-curvature
formulation or resolve the nonconvex general section-law region.

```sh
python -B scripts/test.py test_point_hinge_beam test_plastic_beam_chain test_plastic_bending_member test_section_return
```

**Configurable scalar point hinges (study, 2026-11-12)**

A separate test-only extension accepts one to four configured `(element, end)`
hinge interfaces and full nodal transverse-force/rotation-couple load vectors on
this same propped beam. Each physical node may have one hinge interface. The
chosen element's elastic end rotation subtracts its plastic rotation; the shared
nodal rotation belongs to the other side. Therefore a couple applied at a split
node acts on that shared side. Swapping element sides preserves translations and
rotations away from the split node when no couple acts there; it changes the
couple's physical attachment when one does. Duplicate node interfaces are rejected.

All elastic, positive-yield and negative-yield active sets are enumerated (at most
81). Each candidate solves global equilibrium and active moment consistency
simultaneously, checking moment bounds, signed plastic increments and normalized
supported stability. Elastic energy is computed from the actual span elastic
rotations; dissipation is the sum of Mp times absolute plastic rotation increments.
The algorithmic supported tangent condenses the active hinge equations. Trial
histories are immutable and rejected candidates never replace committed history.

With base and midspan interfaces configured, the same independent pre/post-yield
reference passes across 2–32 segments and 1/20 load increments. At 25 kip the two
hinges form a mechanism; the equations detect it without the previous prototype's
hardcoded central-load bound. An exactly incipient mechanism is conservatively
rejected when releasing every yield-boundary hinge makes the supported system
singular; this does not distinguish all possible one-sided unloading branches.
Nodal couples, an interior hinge, interface-side conventions, four configured
interfaces, unit scaling, unloading/reversal, tangent differentiation and energy
balance are tested. Four configured interfaces do not imply four stable active
hinges: this propped beam loses stability when two relevant hinges release.

Only specified interfaces have a yield capacity. Remaining spans are explicitly
elastic, so this extension does not certify a uniformly plastic member or detect
unconfigured interior yielding. Small-deflection planar scalar bending, common
Mp, fixed/pinned supports and bounded enumeration remain research restrictions.
General frames, axial/biaxial interaction, P-Delta and application integration
remain open; `production_ready=false` is retained. Earlier distributed-curvature
qualification failures remain unchanged.

```sh
python -B scripts/test.py test_configurable_point_hinges test_point_hinge_beam test_plastic_beam_chain test_plastic_bending_member test_section_return
```

**Connected planar configured-hinge frame (study, 2026-11-12)**

A separate research assembly extends the concentrated-hinge equations to connected
straight-member planar frames. Nodes have two translations and one joint rotation;
local axial EA/L and Euler–Bernoulli bending stiffness transform into the global
coordinates. Specified member-end plastic rotations subtract from that member's
joint rotation, with the corresponding local nodal forces assembled back at each
joint. Only configured interfaces have plastic capacity; all spans remain elastic.
A nodal couple acts on the shared joint rotation. Multiple distinct member-end
hinges at a joint are permitted, but unresolved rotational gauges and mechanisms
are rejected rather than regularized.

The bounded implementation accepts 2–32 nodes, 1–48 members, zero prescribed
support motions and up to four configured scalar hinges with individual positive
capacities. Its signed active sets enforce moment consistency, nonnegative plastic
increments, full free-DOF equilibrium and positive normalized supported stability.
An exactly incipient singular state is conservatively rejected by releasing all
yield-boundary hinges; this is not a general directional stability classification.
Immutable histories, local-force recovery, elastic energy, dissipation and the
condensed algorithmic tangent are checked separately.

The independent reference is a symmetric one-storey portal with height/span 120 in,
EA=290,000 kip, EI=2,900,000 kip-in² and four column-end Mp=1000 kip-in interfaces.
Its slope-deflection reference reduces symmetry to roof drift, common roof rotation
and opposite column axial extensions; it is not the assembled prototype matrix.
First base yield occurs at approximately 29.11479945 kip total lateral load. At
32 kip both bases yield, while both column roof moments remain 920 kip-in:

| Quantity | Reference-matched prototype |
| --- | --- |
| Roof horizontal drift | 1.469241379 in |
| Left/right roof vertical translation | +0.006344828 / -0.006344828 in |
| Common roof rotation | -0.006450575 rad |
| Each base plastic rotation | 0.004795402 rad |
| Total plastic dissipation | 9.590804598 kip-in |
| Each base horizontal reaction | -16 kip |
| Each base moment reaction | 1000 kip-in |

The four-hinge sway mechanism has independent virtual-work limit 4Mp/H, or
33.33333333 kip; the active-set equations reject this limit and overloads without
a portal-specific load guard. The reference holds for 1/20/100 monotonic load
increments. Subdividing each column into 2/4/8 members preserves the response.
Checks also cover joint and global force/moment balance, unloading and reverse
yield, work/energy, frozen-history tangent differentiation, unequal-capacity
sequential yield, hinge ordering, coordinate rotation/translation, member direction
reversal, inch-kip/mm-N scaling and an independent axial/bending cantilever.

This qualifies these first-order scalar-hinge benchmarks, not general plastic
frame behaviour. There is no axial–moment interaction, biaxial response, distributed
or unconfigured interior yielding, geometric stiffness, P-Delta, follower loading,
general frame branch qualification or application integration. The earlier
nonconvex section law and distributed-curvature qualification failures remain
separate open work. `production_ready=false` remains explicit.

```sh
python -B scripts/test.py test_planar_hinge_frame test_configurable_point_hinges test_point_hinge_beam test_plastic_beam_chain test_plastic_bending_member test_section_return
```

**Bounded corotational scalar-hinge frame (study, 2026-11-12)**

A separate geometrically nonlinear research formulation now combines the configured
scalar end hinges with a conservative corotational frame. Each member uses its
current chord length l and change in chord angle φ. Elastic generalized strains
are the extension l−L and the two end rotations β = θ−φ−α, where α is the
configured plastic end rotation (zero at other ends). Its energy is
EA(l−L)²/(2L) + βᵀ Kθ β/2, with Kθ = (EI/L)[[4,2],[2,4]].
Axial force is EA(l−L)/L; it is not the sum of two signed end axial magnitudes.

Nodal forces, hinge moments and the full material/geometric Hessian are analytic
derivatives of that same energy, including current-chord length and angle
second derivatives. Active-set Newton equations enforce dead nodal-load equilibrium
and signed hinge moment consistency simultaneously. A fixed residual scaling and
backtracking control trial steps. Supported stability, plastic increment signs,
capacity bounds and immutable history are checked before a result is returned.
A numerical failure is reported as unresolved stable equilibrium, not automatically
classified as a physical collapse. Exactly singular yield-boundary states retain
the earlier conservative rejection policy.

Independent elastic evidence uses a cantilever under compression P=0.2Pcr with
Pcr=π²EI/(4L²), L=120 in, EI=2,900,000 kip-in², EA=10,000,000 kip and a 0.01 kip
lateral tip force. The continuum beam-column displacement is
F(tan(kL)−kL)/(Pk), k=√(P/EI). The small-deflection reference and the finite-strain
prototype are compared in a small-motion regime:

| Column segments | Tip displacement (in) | Relative reference error |
| --- | --- | --- |
| 1 | 0.002377197 | 4.00% |
| 2 | 0.002446161 | 1.21% |
| 4 | 0.002468276 | 0.318% |
| 8 | 0.002474122 | 0.0821% |
| 16 | 0.002475604 | 0.0223% |

The continuum value is 0.002476155 in. The one-element coarse result fails a 1%
comparison; refinement is required because member geometry uses current chords.
The remaining fine-mesh difference includes finite axial strain. Tension is also
checked against the independent hyperbolic counterpart and reduces lateral drift.
Recovered axial forces agree with the applied compression rather than doubling it.
The unstable straight solution above 1.1Pcr is rejected by supported stability.

For the preceding portal with 50 kip downward dead load at each roof node, a
30 kip total lateral load gives approximately 1.334965741 in roof drift using one
member per column. Both base moments yield at 1000 kip-in; column roof moments
are approximately 866.307 and 866.355 kip-in. Column subdivision into 2/4/8 members
gives drifts 1.331966528/1.333756694/1.334366429 in. The last refinement difference
is below 0.1%; this is an internal consistency gate, not an independent nonlinear
portal solution. The independent portal oracle remains the first-order study.

Tests also check finite rigid-body objectivity, energy-gradient and complete
Hessian differentiation, generalized work integration, elastic preload/ramp
agreement at identical total loads, gravity-plus-hinge unloading/reverse cycles,
external work versus stored energy/dissipation, frozen-history condensed tangent,
deformed-coordinate force/moment equilibrium, units, coordinate changes and member
reversal. Failed iteration/geometry/stability trials do not commit histories.

Scope is bounded to dead nodal loads, straight planar Euler–Bernoulli members,
zero support motions, at most four scalar hinges, axial strain magnitude ≤1% and
nodal/chord/plastic rotation magnitude ≤0.25 rad. These are research limits, not
material calibration. Remaining spans are elastic. There is no axial–moment yield
interaction, biaxial law, distributed plasticity, follower loading, general limit-
point continuation or GUI integration. This is a distinct corotational energy law,
not a correction or parity claim for PyNite's combined polynomial P-Delta/plastic
solver. Earlier negative evidence is preserved and `production_ready=false` remains.

```sh
python -B scripts/test.py test_corotational_hinge_frame test_planar_hinge_frame test_configurable_point_hinges test_point_hinge_beam test_plastic_beam_chain test_plastic_bending_member test_section_return test_equilibrated_column
```

**Independent nonlinear hinged-cantilever statics (study, 2026-11-12)**

An independent scalar oracle now checks yielding and unloading of one corotational
member under positive upward tip tension T and lateral dead force F. A fixed base
has one scalar plastic hinge and the free tip carries no moment. Let ψ be clockwise
chord rotation from the initial vertical axis and K=3EI/L. Eliminating the free-end
moment gives M=K(ψ−α), tip rotation θ=−ψ−M/(2K), and these current-chord balances:

- N=F sinψ+T cosψ and Q=F cosψ−T sinψ.
- l=L(1+N/EA), x=l sinψ and y=l cosψ.
- M=lQ; elastic unloading keeps the committed α fixed, while signed plastic
  loading enforces M=±Mp and α=ψ−M/K.

A bracketed scalar root enforces moment equilibrium without importing the frame
assembly, energy/Hessian implementation or Newton solver. Implicit differentiation
uses dR/dψ=Kbranch+lN−LQ²/EA, with Kbranch=K during elastic unloading and zero
during plastic flow, to obtain the full tip compliance for changes in F at fixed
T/history. The oracle checks signed plastic increments and positive branch slope
within |ψ|≤0.2 rad and 1% axial strain. T must be positive. These restrictions do
not provide general branch uniqueness or a continuum plastic-column solution.

For L=120 in, EA=290,000 kip, EI=2,900,000 kip-in², Mp=1000 kip-in and T=40 kip:

| Load/history | Tip x (in) | Tip vertical displacement (in) | Base moment (kip-in) |
| --- | --- | --- | --- |
| F=5 kip, virgin | 0.931648336 | 0.012951195 | 562.798823 |
| F=12 kip, yielded | 10.857442937 | -0.475190211 | 1000 |
| F=0 after F=12 | 8.637457232 | -0.294708897 | -345.498289 |
| F=-12 after unloading | -10.857442937 | -0.475190211 | -1000 |

The prototype agrees with this independent statics/compliance oracle through
three tension levels (20/40/80 kip), positive/reverse yield, unloading, changes in
tension and 1/20 load increments. The [48-record comparison report](docs/assets/corotational-cantilever.json)
includes source hashes, explicit gates, moments, plastic rotations, dissipation,
energy, physical axial force, active branches and tip compliance. Maximum measured
translation error is below 1.5e-9 in, moment error below 8.6e-7 kip-in and compliance
error below 1.2e-9 in/kip or rad/kip. Separate tests verify numerical differentiation
of the oracle, deformed moment balance, work/energy, unit scaling and rejected
histories. These are numerical comparison errors, not engineering accuracy claims.

The expanded comparisons exposed a cold-start issue: a released hinge candidate
could start from an unresolved zero-tension tangent even when the combined applied
load has a stable yielded solution. A converged elastic trial now supplies only
initial geometry when that initial active tangent is unresolved. Plastic variables
always restart from committed history; trial overstress is never accepted as a
committed state. The accepted solution still passes equilibrium, yield, multiplier
and supported stability gates. Tightened force equilibrium also keeps unloading
moments inside the original comparison threshold.

This independently validates the bounded single-member corotational hinge law.
It does not supply an independent nonlinear portal oracle, axial–moment interaction,
distributed plasticity, PyNite combined-source parity or GUI integration. Earlier
coarse-column and distributed-curvature failures remain preserved.
`production_ready=false` remains explicit.

```sh
python -B scripts/test.py test_corotational_cantilever_reference test_corotational_hinge_frame test_planar_hinge_frame
python -B scripts/benchmark_corotational_cantilever.py --output /tmp/corotational-cantilever.json
```

**Single-actuator displacement continuation (study, 2026-11-12)**

A separate research driver now prescribes one free global translational DOF and
solves the remaining free DOFs together with signed scalar hinge consistency.
Fixed dead preload is retained; the required additional nodal actuator force is
recovered from equilibrium at the controlled DOF. A positive supported Hessian is
required only on the remaining displacement/active-plastic unknowns. The actuator
force derivative is its Schur complement and may be negative. This allows an
imposed-displacement response beyond a load peak without claiming load-control
stability.

`constrained_stable` records this local constrained Hessian check.
`load_control_stable` separately checks the fully free supported Hessian, releasing
all yield-boundary hinges conservatively. Neither is a general stability proof.
At an exact yield transition the actuator derivative belongs to the selected
active set; there need not be a unique two-sided tangent. Prescribed support
motions, rotational control, multiple actuators and arbitrary distributed pushover
patterns are not implemented by this driver. Its inherited force-control entry is
disabled to prevent mixing controlled and force-controlled histories.

The independent imposed-drift cantilever reference eliminates the free-end moment
and uses current-chord statics, not the frame energy or Jacobian. For vertical dead
force T (positive in tension), M=K(ψ−α) on elastic unloading and M=±Mp on plastic
loading, with K=3EI/L. The positive current-length root solves
l²−A l−B=0, where A=L(1+T/(EA cosψ)) and B=LM tanψ/EA. A bracketed scalar solve
then enforces x=l sinψ. Required force is F=(M/l+T sinψ)/cosψ and tip rotation is
−ψ−M/(2K). Differentiating these relations gives actuator stiffness without dividing
by a zero force-control tangent. The reference bounds |ψ|≤0.2 rad, axial strain
magnitude ≤1% and plastic rotation magnitude ≤0.25 rad.

For L=120 in, EA=290,000 kip, EI=2,900,000 kip-in², Mp=1000 kip-in and T=−40 kip
(compression), the first-yield peak occurs at x=1.654892274 in and F=7.783513472 kip.
On increasing positive drift:

| Imposed x (in) | Required F (kip) | Actuator slope (kip/in) | Load-control tangent |
| --- | --- | --- | --- |
| 0.5 | 2.351393576 | 4.702897292 | Positive |
| 1.0 | 4.702952370 | 4.703392970 | Positive |
| 2.0 | 7.668786233 | -0.332361482 | Not positive |
| 5.0 | 6.673376105 | -0.331348279 | Not positive |
| 10.0 | 5.018139345 | -0.331033207 | Not positive |

The independent statics reference agrees through compression, zero vertical load,
tension, reverse cycles and 1/20 displacement increments. Work from the recovered
actuator and fixed dead load matches stored energy plus plastic dissipation to the
stated integration tolerance. Frozen-history finite differences check the actuator
slope; deformed force/moment balance, unit scaling, elastic no-hinge behaviour and
transactional failure are verified. The same force as a displacement-held softening
pose also has a different stable pre-yield solution under force control; the driver
does not conflate these branches.

A connected portal check applies 50 kip downward at each roof node and controls
only the left roof's horizontal displacement. Two base hinges yield before four
column-end hinges become active. At 2 and 3 in controlled drift, required lateral
loads are approximately 31.680033824 and 30.851639059 kip, with negative actuator
slopes and nonpositive load-control tangent. Joint/deformed global balance and
actuator derivatives are checked. This is numerical continuation evidence; there
was no independent nonlinear portal oracle at that checkpoint (the following
study adds a bounded three-member reference). An unresolved larger step is a
numerical rejection, not a certified collapse limit.

Scope remains the frozen corotational scalar-hinge law, bounded geometry and
elastic spans. One other free DOF is required besides the actuator. Histories
include control and preload configuration; rejected candidates never commit them.
There is no arc-length continuation, general snap-back/bifurcation following,
axial–moment interaction, distributed plasticity, PyNite combined-source parity or
GUI integration. All prior reports and negative evidence remain unchanged, and
`production_ready=false` remains explicit.

```sh
python -B scripts/test.py test_displacement_hinge_frame test_corotational_cantilever_reference test_corotational_hinge_frame test_planar_hinge_frame
```

**Independent nonlinear portal joint statics (study, 2026-11-12)**

An independent reference now checks the same bounded three-member portal law
through yielding, displacement-held softening and reverse cycles. It forms each
member's current chord directly. With unit chord n, transverse unit vector t,
current length l, extension force N=EA(l/L−1) and end moments Mi/Mj from the two
chord-relative elastic end rotations, its j-end force is
N n−(Mi+Mj)t/l. The i-end force is opposite; the two end couples remain Mi and Mj.
No assembled frame stiffness, energy gradient/Hessian or prototype solver is
imported by the reference.

Column and beam end forces/couples balance independently at the two roof joints.
One left-roof horizontal displacement is prescribed; five remaining roof DOFs
and active plastic rotations are solved by a separate numerical root method.
Signed moment consistency and plastic increments, final geometry bounds and a
finite-difference constrained Jacobian positivity check select a resolved local
branch. The actuator force and its implicit derivative come from those joint
balances. This is independent numerical implementation of the stated member law,
not an independent continuum-plasticity model or proof of branch uniqueness.

The [23-record comparison](docs/assets/portal-joint-statics.json) uses the 120×120 in
portal, EA=290,000 kip, EI=2,900,000 kip-in², Mp=1000 kip-in at all four column ends,
50 kip roof gravity at each node and a left-roof horizontal actuator:

| Left-roof x (in) | Required actuator force (kip) | Slope (kip/in) | Active hinges |
| --- | --- | --- | --- |
| 0.5 | 13.587640667 | 27.1767002 | None |
| 1.3 | 29.778652150 | 5.8456159 | Both bases |
| 1.5 | 30.947857890 | 5.8464522 | Both bases |
| 2.0 | 31.680033824 | -0.8293528 | All four column ends |
| 3.0 | 30.851639059 | -0.8274647 | All four column ends |
| 5.0 | 29.200088633 | -0.8241987 | All four column ends |

Both implementations agree on all six roof motions, support forces/couples,
hinge moments, active sets, committed plastic rotations, energy, dissipation and
actuator slope. Positive/reverse cycles use 1/10 displacement increments. Cold
5-inch and staged 3→5-inch steps are checked separately. Maximum recorded roof
translation discrepancy is below 8.3e-12 in, actuator-force discrepancy below
1.7e-8 kip, moment discrepancy below 7.0e-9 kip-in and slope discrepancy below
3.0e-7 kip/in. These are numerical agreement measures, not engineering accuracy
claims. The report contains explicit gates and source hashes; earlier reports
and their source hashes remain preserved.

The reference exposed a prototype initialization failure at larger imposed
steps. Updating only the controlled joint could stretch the still-unmoved beam
past the trial strain bound before Newton could move its other end. On an invalid
initial trial, an elastic displacement predictor now updates the remaining
geometry. Plastic variables always restart from committed history. The same
unchanged geometry, equilibrium, capacity, multiplier and constrained stability
checks must then pass. This resolves the verified cold/staged 5-inch cases without
relaxing bounds or treating a numerical rejection as a physical collapse.

Qualification remains the particular three-member corotational scalar-hinge
portal and tested loading paths. There is no validation of arbitrary portal
proportions/frames, axial–moment interaction, biaxial or distributed plasticity,
global branch uniqueness, general bifurcation/arc-length behaviour, continuum
plastic-beam accuracy, PyNite combined-source parity or GUI integration.
`production_ready=false` and `general_frame_plastic_validated=false` remain explicit.

```sh
python -B scripts/test.py test_portal_statics_reference test_displacement_hinge_frame test_corotational_cantilever_reference test_corotational_hinge_frame
python -B scripts/benchmark_portal_statics.py --output /tmp/portal-joint-statics.json
```

**Work-conjugate load-pattern continuation (study, 2026-11-17)**

The research displacement driver now supports a fixed translational dead-load
pattern p on free DOFs. Physical loads are preload + λp and the prescribed
work-conjugate displacement is q=pᵀu. Pattern weights are dimensionless, λ has
force units, and incremental external work is λ dq + preloadᵀdu. The pattern
cannot contain nodal moments or loads on restrained DOFs and must be finite and
nonzero. It remains constant throughout the history; changing the pattern or
preload requires a new history.

An orthogonal change of supported translation coordinates aligns the normalized
pattern with the existing single-actuator coordinate. The frozen member energy,
plastic variables, acceptance limits and constrained solver are reused. Internal
residuals, stiffness and hinge couplings transform consistently. Physical nodal
loads, motion, reactions, residuals and committed history are returned after the
solve. The reported pattern tangent is dλ/dq, not the internal transformed
coordinate's slope. Plastic rotations and dissipation do not change basis.

For equal roof forces, set each roof horizontal pattern weight to 0.5. Then q is
the average roof horizontal displacement and λ is total applied lateral load.
For the preceding 120×120 in portal under 50 kip downward at each roof node:

| Average roof q (in) | Total lateral λ (kip) | dλ/dq (kip/in) | Active hinges |
| --- | --- | --- | --- |
| 0.5 | 13.625462016 | 27.251536841 | None |
| 1.3 | 29.795327170 | 5.848032865 | Both bases |
| 2.0 | 31.676451547 | -0.829228265 | All four column ends |
| 2.5 | 31.262080393 | -0.828263474 | All four column ends |

The softening states pass the local constrained check and fail the load-control
tangent-positivity check, as expected. The earlier independent portal reference
uses one left-roof actuator; it does not independently certify this distributed
pattern. Tests instead verify exact single-actuator equivalence, physical force-
control parity on stable branches, deformed global equilibrium, frozen-history
pattern derivatives, reverse cycles and work/energy. Mixed horizontal/vertical
patterns and inch-kip/mm-N conversion are checked. Under p→cp and q→cq, physical
response is unchanged, λ→λ/c and dλ/dq→(dλ/dq)/c², including negative c. This
scaling/sign check prevents silently changing the physical force distribution.

This is deliberately work-conjugate control, not an arbitrary load pattern with
an independently selected top-drift DOF. It remains a bounded planar scalar-hinge
research adapter: no rotational patterns, follower loads, arc-length/snap-back,
axial–moment yield interaction, distributed plasticity, general-frame/source
qualification or GUI/MCP integration. `production_ready=false` remains explicit;
earlier source-hashed reports and negative evidence remain unchanged.

```sh
python -B scripts/test.py test_pattern_displacement_frame test_portal_statics_reference test_displacement_hinge_frame test_corotational_cantilever_reference test_corotational_hinge_frame
```

MCP exposes `run_pushover_analysis` with session/revision, preload/push, control
node/DOF, canonical stop limit (in or rad), reaction nodes/component and numerical
controls. Poll `analysis_status` until `running=false`. Inspect Current/Partial
and snapshot `complete`/`termination` before calling
`read_pushover_results(kind="capacity"|"nodes"|"member_ends"|"equilibrium", step=...)`.
Step defaults to the last accepted; pagination and snapshot guards apply. The
existing `cancel_analysis` cancels this job. No arbitrary code execution is added.

### Reinforced Concrete Research

**Research milestone, 2026-11-17 — no RC solver or workspace is exposed.**

Reinforced-concrete frames and slabs need a material and section formulation
separate from the steel interaction-law study. Existing concrete presets remain
elastic. A test-only monotonic fibre-section envelope now provides a bounded
starting point for that work; it is not full concrete plasticity.

Each supplied fibre has a positive area A, coordinate y and concrete/steel material.
Plane sections use ε(y)=ε0−κy. Resultants are N=ΣAσ and M=−ΣAyσ; their consistent
2×2 tangent is ΣAEt[1,−y]ᵀ[1,−y]. Stress and axial strain are tension-positive.
Moment is work-conjugate to the stated curvature convention. Fibre areas must
represent the intended material geometry: the helper does not generate bar holes,
remove displaced concrete or infer reinforcement from a section catalogue.

The explicit benchmark material laws are:

- Concrete compression magnitude fc>0 and peak strain magnitude εc>0. For
  −εc≤ε<0, r=−ε/εc and σ=−fc(2r−r²); Et=2fc(1−r)/εc. Tensile stress is zero
  from the outset. Strains beyond the compressive peak are rejected.
- Reinforcement has elastic modulus E, yield magnitude fy and post-yield tangent
  bE, 0≤b<1. Its monotonic stress envelope is elastic up to |ε|=fy/E and then
  sign(ε)[fy+bE(|ε|−fy/E)]. Steel strain magnitude is bounded to 0.02.

These are stateless envelope queries. Reversing curvature checks mathematical
symmetry, **not** cyclic unloading or hysteresis. Zero concrete tensile strength
does not simulate crack initiation or tension stiffening. No plastic dissipation,
confinement, crushing, bond slip, shear failure or design-code resistance is claimed.
The peak compression limit applies at entered fibres, not all unsampled points.

For a prescribed curvature and axial force, a bracketed scalar solve determines
ε0 inside every fibre's admissible strain interval. It rejects unattainable axial
loads and zero axial tangent rather than continuing onto an unqualified branch.
The fixed-N flexural tangent is the Schur complement Kκκ−KκεKεκ/Kεε. There is
no member, geometric-nonlinearity or structural equilibrium solver in this module.

**Independent checks and illustrative section**

The benchmark has a concrete rectangle of area 240 in² distributed over y=±10 in
and two additional 1 in² steel fibres at y=±8 in. Total supplied area is 242 in²;
this is a mathematical composite-section benchmark, not a gross 12×20 in RC
section with correctly displaced bar concrete. Defaults fc=4 ksi, εc=0.002,
E=29,000 ksi, fy=60 ksi and b=0.01 are test inputs, not recommended design data.
With 96-point concrete integration and N=0:

| Curvature (1/in) | Axial strain ε0 | Moment (kip-in) |
| --- | --- | --- |
| 0.00005 | 0.0003048894 | 339.227283 |
| 0.00010 | 0.0006045792 | 674.788682 |
| 0.00020 | 0.0013024410 | 1005.092720 |
| 0.00030 | 0.0021221580 | 1023.083047 |

Tests compare uniform compression/tension to hand resultants, fully compressed
bending to independent continuous integration, and N=0 moment–curvature points
to a separately integrated continuous section/root solve (0.2% comparison gate).
They also check material/section/condensed derivatives, reinforcement yield,
24/48/96-fibre refinement, signs, reference-origin covariance, inch-kip/mm-N
conversion and rejection beyond the stated domain. No ultimate section capacity
or experimental calibration is inferred from these numerical checks.

**Backend evaluation and next gates**

OpenSees is a candidate for a separate RC backend because its documented
[fibre sections](https://opensees.berkeley.edu/wiki/index.php/Fiber_Section)
combine uniaxial materials with fibre areas/locations. Its
[Concrete01](https://opensees.github.io/OpenSeesDocumentation/user/manual/material/uniaxialMaterials/Concrete01.html)
includes degraded unloading/reloading and no tensile strength;
[Concrete02](https://opensees.github.io/OpenSeesDocumentation/user/manual/material/uniaxialMaterials/Concrete02.html)
adds tensile-softening parameters. Its
[Steel01](https://opensees.github.io/OpenSeesDocumentation/user/manual/material/uniaxialMaterials/Steel01.html)
includes cyclic hardening behaviour. Those full models are **not** implemented or substituted by the envelope
prototype. The following assessment separately exercises a pinned external engine.
No OpenSees dependency is added to Brecon.

Before selecting a production backend: verify supported-platform packaging and
licensing/distribution, isolate mutable solver sessions, compare material cycles
and section results against a pinned engine, define physical reinforcement and
confinement input, and qualify member/frame equilibrium and stability. RC slabs
need separate membrane/plate/shell, cracking-direction and reinforcement-layer
benchmarks; a beam fibre section does not qualify slab behaviour. Persistence,
undo, UI, MCP, exports and design interpretation must follow those engineering
gates. `production_ready=false` remains explicit; the main RC TODO stays open.

```sh
python -B scripts/test.py test_rc_fibre_section
```

**Pinned external RC backend assessment (2026-11-17)**

An optional, isolated research assessment now runs **OpenSeesPy 3.8.0.0** with
**openseespymac 3.8.0.0**, engine **3.8.0**, on native macOS arm64 / Python 3.12.13.
This is a real external-engine run, not a stub or an application dependency.
Each bounded JSON request launches a fresh Python process with a 30-second timeout;
only fixed material/section/member jobs are accepted, with no user program text.
The host rejects failure codes, malformed JSON and unexpected engine contracts.
No session or mutable material state is shared across jobs.

The [recorded assessment](docs/assets/opensees-rc-evaluation.json) includes engine,
package, platform and licence-notice hashes, raw results, source hashes and explicit
gates. Its checks are:

- Steel01 signed yield/unload/reverse cycles match a separately implemented
  linear kinematic-hardening return calculation. No optional isotropic hardening
  is enabled.
- Concrete01 virgin compression matches the ascending parabola and one descending
  linear point. Zero tensile stress, changed reloading response after compression
  and exact fresh-process replay are checked. The concrete cycle is characterized,
  **not** certified against an independent Karsan–Jirsa unloading oracle.
- Four zeroLengthSection cases at N=0 and curvatures 0.00005/0.0001/0.0002/0.0003
  1/in match the same 20 concrete fibres plus two steel fibres used by the local
  monotonic reference. These are virgin single-increment comparisons; they do not
  assert parity for arbitrary cyclic section paths.
- Four 120-inch, five-point Lobatto forceBeamColumn cantilevers under constant
  end couple match section moment, axial extension ε0L, tip rotation κL and
  transverse displacement κL²/2. A Linear geometric transformation is used.
  Global axial/shear reactions and section N/M at **all five** integration points
  are checked; solver success status alone is insufficient.

Maximum sampled section/member moment discrepancy from the local envelope is
below 3.2e-11 kip-in. Internal force-based section moments have residual up to
2.51e-5 kip-in and axial force up to 3.20e-6 kip; their explicit gates are 1e-4
kip-in and 1e-5 kip respectively. These residuals are reported rather than hidden
behind the much smaller global reaction errors. This verifies the constant-couple
benchmark, not general nonlinear members, RC frames or geometric instability.
The same area/geometry limitations of the mathematical section benchmark above
still apply.

The installed build does not expose `testSection`; actual finite-element section
and member models are used instead. Rotations are imposed with the solver's
DisplacementControl integrator under a reference end moment, following the
[official RC moment–curvature workflow](https://opensees.berkeley.edu/OpenSees/manuals/ExamplesManual/HTML/3886.htm).
The ordinary test suite validates the stored report, source records and host
failure/timeout handling. It **does not rerun OpenSees**. Reproduction requires a
separate native macOS arm64 environment, for example:

```sh
uv venv --python 3.12 /tmp/brecon-opensees
uv pip install --python /tmp/brecon-opensees/bin/python openseespy==3.8.0.0 openseespymac==3.8.0.0
python -B scripts/benchmark_opensees_rc.py --python /tmp/brecon-opensees/bin/python --output /tmp/opensees-rc-evaluation.json
python -B scripts/test.py test_opensees_rc_evaluation test_rc_fibre_section
```

The packaged OpenSeesPy notice states conditions for commercial redistribution;
the [upstream licensing documentation](https://opensees.github.io/OpenSeesDocumentation/developer/license.html)
also distinguishes redistribution rights. This assessment records those notices
but does not approve bundling, compatibility or distribution. No engine, wheel or
licence grant is bundled with Brecon, and no OpenSees dependency is added.
Windows/Linux, other Python versions, distribution terms, independent concrete
cycle parity, physical reinforcement/confinement, lateral-load members, frames,
RC slabs and app integration remain explicit gates. The assessment is scoped to
macOS arm64 and rejects other platforms rather than claiming untested support.
`production_ready=false`, `bundling_approved=false` and
`other_platforms_validated=false` remain explicit.

### Vibration Modes

**Tools > Vibration Modes** opens a separate native workspace for small free
vibrations of an elastic 2D/3D frame. Its frequencies, periods and normalized
shapes have their own snapshots; the static Results dock is preserved. Choose
an existing **mass-source combination**, global force component X/Y (also Z in
3D), positive gravity and 1–50 modes. Inputs are staged in this workspace rather
than saved as a static analysis-method choice. Exported modal JSON includes the
complete frame definition, settings and canonical shapes for reproducibility.

A selected force component supplies **weight**, converted to isotropic mass as
`abs(factored component)/gravity` for each physical load separately. Mass-source
factors must be nonnegative. Loads orthogonal to the chosen direction and moments
contribute no mass. Density adds mass only when generated self-weight belongs to
the selected combination; density is never silently treated as mass density.
Member point/partial/linearly varying weights use their real stations and
consistent Euler–Bernoulli centreline interpolation. Split a sign-changing
individual distributed weight before analysis. Generated self-weight also adds
physical polar rotary inertia using `(Iy + Iz)/A`; other inferred point/line
weights are located on the member centreline and supply no torsional radius.

Gravity defaults to standard gravity, **386.08858267716533 in/s²** (9.80665 m/s²).
The form displays acceleration in the workspace's labelled length unit per s²;
MCP inputs are always canonical in/s². Multiplying gravity by four doubles the
natural frequencies for unchanged weights; multiplying weights by four halves
them. The mass-source table exposes every included load and converted quantity.

This workflow uses PyNite's checked elastic stiffness and Brecon's independently
validated consistent mass/eigen adapter. The locked PyNite 3.0.0 member-load
lumping can produce a negative end mass: at x=60 in on a 120 in span, a unit mass
gets -59/120 at one end and 60/120 at the other. Its global mass assembly also
adds small artificial inertia at zero-mass DOFs. Those paths are not used here.
Brecon solves `M phi = mu K phi`, with `omega² = 1/mu`, so zero-mass coordinates
need no artificial inertia. Positive physical stiffness, finite resolved modes,
eigen-equation residuals and mass orthogonality remain acceptance gates. A request
exceeding the number of resolved mass-carrying modes is rejected; reduce the count.

Current scope is **unreleased bilateral frame members** with rigid/inclined
supports and optional bilateral global ground springs. Surface/plate mass, truss
or released-frame mass recovery, vibration about one-way contact states and imposed
support motions are excluded. Modes use first-order elastic stiffness, even when
the frame's static method is P-Delta. There is no geometric preload, buckling,
damping, response spectrum, time-history or earthquake-response calculation.

The **Frequencies** table reports Hz and seconds. Choose a mode to view its
node table and amplified member shape, or click its frequency row. Translational
reference modes have maximum absolute global nodal translation component 1;
translations are ratios, and rotations are rad per displayed length of reference
amplitude. Rotation-reference modes use maximum nodal rotation component 1;
translations are displayed length/rad and rotations are ratios. Signs and display
amplitudes are arbitrary. Spatial section ticks make axial twist visible. These
quantities must not be interpreted as static displacements, reactions or forces.

Use the plot toolbar for pan/zoom and PNG/SVG export with visible snapshot stamps
and embedded metadata. Export the current table as CSV, or the full modal snapshot
as JSON, including source model, configuration signature, engine version, mass
sources and normalized shapes. JSON is an analysis archive; regular frame saves
remain `.pynite.json`. Opening the modal workspace does not alter the frame or
its undo history. Edits during analysis reject the outdated reply; later model
edits mark modes outdated. Display-unit changes preserve the frequencies and
physical snapshot. Cancel uses the shared analysis controls and isolated worker.

Try **File > Examples > Modal > Official PyNite - Three-Storey Modal Column**
(or Browse Examples). This opens the editable 30 ft W12x26 column and the modal
workspace with **Mass = D + D-SW**, three 2 kip joint weights, generated steel
self-weight and the source's **32.2 ft/s² = 386.4 in/s²** gravity. At the pinned
source revision the first three frequencies are approximately **1.15622542,
7.47866382 and 20.16831186 Hz**. All source geometry, E/G, sections, density,
supports and mass factors are preserved; canonical conversion and normalized
shapes match a pinned upstream fixture. Independent point-mass, continuum-beam,
torsional-polar-inertia, orientation/roll, exact-normal support and 603-coordinate
mass/spring-chain references cover the adapter separately.

![Official three-storey modal column with natural frequencies and its first mode](docs/assets/screenshots/modal-column.png)

MCP clients call `run_modal_analysis` with session/revision guards, combination,
mode count, direction and canonical gravity. Poll the existing `analysis_status`
using its job ID until `running=false` and `state=Current`. Its `analysis_kind`
is `modal`, with a modal snapshot and `available_modes`. Read
`read_modal_results(kind="frequencies"|"shapes"|"mass_sources", mode=1, ... )`
using snapshot ID and pagination. The existing `cancel_analysis` cancels either
job kind. Static `run_analysis`/`read_results` remain separate. A model edit or
failed/incomplete modal job cannot supply current modal results. Switching display
units in the main window dynamically updates the open Vibration Modes workspace's
gravity and amplitude spinboxes, unit labels, tables and mode-shape plot axes.

Headless Python snippet for running modal analysis and formatting unit-aware tables:

```python
from pynitegui.qt.examples import example_project
from pynitegui.qt.modal import ModalSettings, analyze_modal
from pynitegui.qt.modal_results import modal_table

project = example_project("official_modal")
result = analyze_modal(project, ModalSettings(combination="Mass", modes=3, direction="Y", gravity=386.4))
headers, rows = modal_table(result, project.units, "frequencies")
for row in rows:
    print(dict(zip(headers, row)))
```

### Combination Envelopes

**Compare Combinations** in the 2D and 3D diagram windows overlays two solved
combinations for a chosen member and local result component. A is solid and B
is dashed; both use the same numerical axes and scale. Choose a distance or
click the plot, then select Left side or Right side at a concentrated load.
The probe shows both signed values and the governing combination by largest
absolute value; A wins ties. This is a station comparison, not a solver-extrema
search. Selecting the same combination twice is allowed as an identity check.

Both selectors belong to the retained analysis snapshot and method. They are
independent of the window's single-combination selector, and changing the editor
or solving again cannot replace either curve. The snapshot status above the tabs
indicates when the retained result differs from the editor. Unit and theme
changes retain the comparison and physical probe distance. The plot toolbar
saves PNG/SVG with both combination names, snapshot identity, units and probe
context. The comparison does not rerun analysis or edit the model.

[![Two factored beam combinations on a shared moment scale, with exact midspan probe values](docs/assets/screenshots/combination-comparison.png)](docs/assets/screenshots/combination-comparison.png)

The official point-loaded beam compares 1.4D with 1.2D + 1.6L. The probe reports
the signed moment for each; the larger absolute moment governs.


- Diagrams > Envelopes compares checked combinations from that analyzed
  snapshot without another solve. The main combination selector does not change
  the envelope selection. Nodes lists displacement/reaction bounds; Members
  lists solver-provided extrema for N, Fy, Mz, and dy over entire members. Each
  minimum and maximum identifies its governing combination. Ties use the first
  checked combination in list order; undefined truss-joint rotations remain n/a.
  These are independent bounds, not a simultaneous force/displacement state.
  Member Curves shows sampled min/max envelopes in local axes, including both
  sides of load jumps. Curve peaks are sampled, not exact extrema searches; use
  Members for solver extrema. Enter a distance or click a curve to inspect exact
  one-sided station bounds and their governing combinations. Left/Right side
  chooses the side at point-load jumps. Axial N remains positive compression;
  Whole Structure placement/sign controls do not change envelopes.
  The envelope export icon saves the visible summary rows as CSV with units, source,
  snapshot identity, selected combinations/factors, self-weight metadata and the
  active scope/component/threshold specification.
  Its export menu also offers Print all envelope summaries, opening report choices with an
  envelope-only selection and the currently checked combinations. General Print
  Results can include envelopes alongside model definitions, single-combination
  results, and force diagrams. Report combination checkboxes are independent
  copies: changing them does not change the diagram window's selection.
  Printed envelopes contain node/member summary bounds and governing
  combinations, not sampled curves. Selected factors, units, conventions, and
  analysis identity are included; undefined rotations remain n/a. In mixed
  reports, single-combination sections and envelope sections are labelled
  separately. Unit/theme changes retain the selection. Envelope choices are
  window-local, not saved in the project.

**Scoped envelope summaries (development after RC2)**

Use **Summary scope** for all entities, an explicit member ID, the editor's
node/member selection captured when the retained diagram window opens, or a
saved group captured at that time. The group and selection scopes remain fixed
if the editor later changes. Group scopes use explicit saved IDs, not the extra
end nodes shown as isolation context. **Component** distinguishes global node
results from local member results and displays the correct units.

Choose **Minimum ≤**, **Maximum ≥**, or **Absolute extreme ≥** and enter a
threshold for one component. Equality is included; the absolute filter considers
both signed bounds, without discarding their signs or governing combinations.
Switching display units preserves the physical threshold. Choosing All components
resets the value filter so unlike units cannot be compared. The count shows how
many summary rows remain, and CSV export is disabled for an empty filtered set.
Double-click a member row to open that member's existing envelope curves and
station probe. Filtering does not change plot zoom, checked combinations,
numerical results or the retained snapshot. Curves and printed summaries retain
their full scope; the CSV explicitly follows the visible summary filters.

These filters reuse the existing envelope extrema; they do not find a new global
critical station or return all threshold-crossing positions. In particular,
the locked PyNite deflection-extrema API samples the span, so deflection bounds
inherit that approximation. The separate Governing Stations view below searches the solver segments directly;
summary filtering does not replace that search.

![Envelope summary filters with a signed moment threshold](docs/assets/screenshots/envelope-filters.png)

**Governing stations (development after RC2)**

In Envelopes, choose one **Member** component in the summary filters, then open
**Governing Stations > Find governing stations**. The scope and value filter
admit member IDs using the existing summary rows; the query then searches each
admitted member's full span across the checked combinations. It reports global
minimum, maximum and absolute extreme, retaining signed values, member ID,
governing combination, distance from member start and Left/Right/Interior side.
The threshold selects members, not threshold-crossing locations. Both sides of
point-load/moment jumps and physical-submember boundaries are evaluated directly.
Double-click a row to set the existing member curve, component, station and side;
the curve still displays all checked combinations, with governing combination
identified in the query row. Query CSV includes scope/member IDs, units,
combination factors, analysis method, snapshot identity and numerical query method.

The search obtains stationary points from derivatives of the engine's continuous
segment formulas, including the quadratic-denominator P-little-delta recovery.
It uses normalized polynomial/rational reconstruction with floating-point roots
and independent residual checks, rather than the plotted sampling grid or the
engine's 100-point deflection-extrema scan. Singular/non-finite segments and
formulas outside the verified contract fail with an explanation. Axial-only
truss forces/translations use their supported constant/straight fields. Ties
within numerical tolerance retain the first checked combination, then the first
member in model order and first candidate station. Queries are limited to 5,000
member/combination pairs. Filter, combination and unit changes clear query rows
and disable export until the search is repeated. No analysis is run or modified.

![Governing station locations from a retained snapshot](docs/assets/screenshots/governing-stations.png)

**Plain storey drift**

The **Storey Drift** tab in retained 2D/3D diagram windows starts empty. Choose a
lower node, upper node and horizontal global direction, then **Add pair**. Repeat
for each storey and column you want to check. Global Y defines elevation; the
upper node must have a strictly greater Y coordinate. Pairs may be offset in
plan and are never inferred to belong to a rigid floor. 2D supports X drift;
3D supports X or Z. Duplicate pair/direction entries and invalid heights are
rejected without losing existing pairs. Select any row and **Remove selected
pair** to remove that pair across all combinations.

For each pair and selected combination the table reports height h, the lower
and upper nodal translations, their signed difference Δ = u_upper − u_lower,
and the dimensionless signed ratio Δ/h. **Governing |ratio|** marks the largest
absolute ratio for that pair/direction; its row retains the actual signed value
and combination. The first analyzed combination wins ties. Select one solved
combination or all; this selector is independent of the window's main selector.
All values come from the same retained snapshot and method. Unit changes convert
lengths while leaving ratios and pairs unchanged. Pair selections belong to the
window and are not saved as model definitions or groups.

This is static displacement post-processing. It applies no seismic-code
amplification or limit, provides no pass/fail decision and adds no solver
constraints. **Export CSV** records exactly the current table, with source
basename, snapshot ID/time/signature, method, units and conventions. Exports are
atomic; a failed write preserves an existing destination.

[![Explicit node-pair drift for both columns of a two-storey frame](docs/assets/screenshots/storey-drift.png)](docs/assets/screenshots/storey-drift.png)

Each column has its own lower/upper pairs; the table makes no rigid-diaphragm
assumption.

### CSV and Printable Reports

The **Save** icon in each native plot's pan/zoom toolbar offers **PNG** or **SVG**
for the displayed figure: 2D Whole Structure/Member Detail, spatial Member Detail
and combination-envelope Member Curves. It exports the current view, including
display settings and inspection lines. PNG is raster; SVG is vector. Both add a
visible analysis-ID/method/combination/unit stamp. Embedded image metadata also
records the analysis time, model signature, plot/member/inspection context and
source project basename (not its full path). Envelope images identify the checked
combinations, independently of the single-combination selector. Select at least
one combination before saving an envelope.

[![Exported moment diagram with visible analysis snapshot stamp](docs/assets/screenshots/snapshot-diagram.png)](docs/assets/screenshots/snapshot-diagram.png)

*The footer belongs to the exported image; saving leaves the live figure's
zoom, inspection lines and layout intact.*

Retained diagram windows export their retained analysis, even if the editor has
changed. The stamp describes that snapshot and does not certify the current
editor model. Saving does not analyze or edit the model. Cancel writes nothing;
an unsuccessful save preserves an existing destination file. Choose a .png or
.svg filename; if no extension is entered, the selected format supplies it.
**Other Matplotlib formats** retains the backend's existing formats (enter their
extension, such as .pdf); these receive the visible stamp, while embedded analysis
metadata is provided for PNG/SVG.
The offline 3D viewport's separate PNG capture remains a viewport screenshot,
not this native Matplotlib plot-export workflow.

Print options include independent diagram IDs, end values and sampled extrema
for both 2D and spatial projections. Native diagram/view choices initialize the
report checkboxes when available; changes in the report dialog stay local to
that report. Default programmatic reports still show all three label groups.

- File > Export Results saves node reactions/displacements or member end/extrema
  values as CSV in the selected units and combination. Files include source,
  analysis ID, UTC timestamp, model signature, and unit system. Undefined joint
  rotations export as n/a; CSV/report metadata also identifies the self-weight
  case and multiplier when enabled. Extrema have no common station, so x is blank.
  Text identifiers that could be interpreted as spreadsheet formulas are
  prefixed with an apostrophe; numeric loads/results retain their signs.
  Print Results first opens content choices for model definitions, node/member
  results, and selected axial/SFD/BMD diagrams, then opens native print preview.
  Model definitions include nodes/effective supports, frame/truss assignments
  and local releases, spring stiffnesses, materials/section properties and provenance, manual and generated
  unfactored loads, defaults, and load combinations. Diagrams use the selected
  analyzed combination, snapshot ID, units, and explicitly labelled display
  side/sign/amplitude. Printing from a diagram window starts with its current
  diagram settings. Charts use a light print palette even in dark mode and have
  their own pages. Reports can be printed or saved to PDF through the print
  dialog. Cancelling content selection does not open preview or change the model.
### Result Snapshots

Snapshots also retain the solved analysis method. Switching units or combinations
preserves the method; changing the project method requires a new solve.

- Diagram windows show their analysis ID, analysis time, original editor revision,
  and whether their model matches the current editor. A new analysis of the same
  model is distinguished from the earlier snapshot. The export icon in a diagram
  window exports/prints that snapshot, even after editor results are invalidated.
  Unit and combination changes retain the snapshot ID; engineering changes
  require a new analysis before exporting from the main editor.
### Saving and History

**File > Recent Projects** refreshes when the File menu opens and shows up to ten
unique project paths. Full paths appear in tooltips/status text. Unavailable
files are labelled and disabled, retaining entries for temporarily disconnected
drives until you choose **Remove Unavailable Entries**. **Clear Recent Projects**
clears only the history list. Neither action deletes project/recovery files or
changes the open model, its dirty state or undo history. Recent-file opens still
use the normal unsaved-change prompt. A file that disappears after the menu opens
reports its unavailable location before prompting to discard work. Malformed
history preferences are ignored instead of preventing startup.

![Recent Projects menu with an unavailable slab file and history cleanup actions](docs/assets/screenshots/recent-projects.png)

*Example history: Portal is available; Slabs is unavailable. Remove Unavailable
Entries removes the grey entry; Clear Recent Projects empties the list. Project
files remain on disk.*

- Save/Open uses versioned `.pynite.json` project files. Ctrl+Z and Ctrl+Shift+Z
  undo and redo model edits. Delete removes the selected entity and its dependent
  members/loads. Unsaved changes are marked in the title and checked on exit.
- File > Examples > 2D Frames > Simply Supported Beam loads a 420-inch beam with a 10-kip downward
  midspan load. Each support should react with 5 kip. In SI the same physical
  example displays a 10.668 m span, 44.4822 kN load, and 22.2411 kN reactions.

## Previewed Modelling Tools

These tools are development changes after RC2. They share the temporary
**Modelling Tools** dock and the existing model canvas; there is no new main
workspace. Open **Edit > Transform Selection**, **Tools > Beam / Frame
Generator**, or **Edit > Merge Two Nodes**. The tool selector switches forms
inside the dock. Length entries use the project's displayed units.

**Preview → Apply → Cancel**

Preview captures the current definition and selection, validates a separate
candidate and draws changed/new geometry as dashed accent lines with node
markers. Existing geometry remains visible; in 3D the ghost geometry cannot be
picked or box-selected. Use Fit to include the preview. Supports and loads are
listed in the preview summary rather than drawn as candidate symbols. Apply
commits the reviewed candidate as one undoable edit and invalidates numerical
results. Cancel, Escape or hiding the dock clears the preview without changing
the project. Editing inputs or the model clears it too; a candidate cannot be
applied to a changed definition. Reopen the tool after changing units or opening
another project to rebuild its inputs in the new context.

**Move, repeat, rotate and mirror**

Select nodes and/or members first. Members include their end nodes; moving a
shared node also changes incident unselected members, whose count is reported
before Apply. Move uses a global offset. **Repeat / linear array** makes 1–50
additional copies at successive multiples of a global XYZ step, like a CAD
linear pattern. Rotate uses a global axis and reference point; Mirror reflects
across the plane normal to the selected global axis through that point. Planar
models remain in XY: rotation about Z and reflection normal to X or Y. Rotate
and Mirror optionally retain the originals.

Separate switches copy manual loads and global supports/springs; both default
off. Copied member loads retain their normalized start/end stations, intensities,
cases and local/global direction definitions. End IDs/order, sections, materials,
member type and planar releases retain their meaning. Global forces, angled
loads and support/spring axes stay global; they are not rotated with geometry.
Local loads follow the transformed member axes. For 3D rigid transforms, local
y follows the transformation and local z is reconstructed by the right-hand
rule, including reflections. Self-weight remains global gravity on all included
members. Groups, named levels, surface recipes and surface pressures are not
copied. Moving existing frame joints in projects with surface recipes is blocked
because that needs a coordinated coupling edit; copying frame geometry is allowed.

Coincident-node reuse is **explicit and off by default**. Enabling it creates
shared joints within the canonical 1e-8 inch connection tolerance. Existing
supports remain when support copying is off; copying incompatible supports is
blocked. Copied nodal loads remain separate and add at reused joints. Duplicate
members, new overlaps, implicit crossings and new unsplit interior joints are
blocked; adjust the placement or split/connect geometry explicitly. Independent
copies may remain disconnected and require connection/supports before analysis.

**Beam and frame generators**

The generator creates ordinary editable **planar XY** nodes and frame members.
Enter comma-separated span/bay widths and storey heights (up to 40 each), an XY
insertion point, one material and separate beam/column sections. Continuous beams
have a pin at the first joint and vertical rollers at the other joints, with
unreleased connected spans. Frames have columns at each bay boundary, beams at
every elevated storey and explicitly chosen Free, Pin or Fixed base supports.
The preview reports counts, dimensions, properties and assumptions. Coincident
joint reuse requires matching supports. Operations are limited to 2,000 candidate
nodes plus members. No manual loads, diaphragms, automatic sizing or code design
are generated; enabled self-weight includes added members. A generator describes
a connected structural layout, whereas Repeat copies a selection at offsets.

![Frame generator preview on the existing canvas](docs/assets/screenshots/frame-generator.png)

**Reviewable node merging**

Choose a retained node, a removed node and a maximum merge distance. The retained
node keeps its coordinates. Preview redirects all removed-node member endpoints,
nodal load targets and saved group references; it never deletes members or loads.
Conflicting supports/springs require a choice to keep either node's support.
When both nodes have manual loads, explicitly allow keeping both additive load
sets. Zero-length/duplicate members, new crossings, overlaps and implicit joints
are rejected. Merging with surface recipes is blocked pending coordinated coupling
support. **Model Findings > Review node merge** opens this same tool for findings
that reference at least two nodes; otherwise select nodes and use the Edit menu.
This is a controlled two-node repair, not a tolerance-based automatic cleanup.

## Construction Connections

**Edit > Perpendicular Connection** requires exactly one selected node and one
member. It projects the node onto the member's actual XY or XYZ line and adds a
frame to that foot. The foot must lie within the member span; an endpoint foot
reuses that endpoint, while an interior foot splits the target into explicit
segments. This uses full spatial geometry rather than the current 3D work plane.

**Edit > Connect Member Midpoints** requires exactly two selected members.
It splits both at their midpoints and adds a frame between the shared joints.
Coincident endpoints, duplicate or overlapping connectors, and additional
crossings/interior nodes requiring other shared joints are rejected. These
helpers only split the selected members; unrelated geometry needs explicit
split/connect operations.

Both commands open a native preview with solid existing geometry, a dashed
connector, endpoint IDs/coordinates in project units, length, node/split counts
and the new member's material/section. Spatial previews offer isometric, XY,
XZ and YZ projections. **Apply** makes one undoable engineering edit; **Cancel**
keeps the model and results. A changed model invalidates an open preview.

Original segments retain assignments, rolled axes, outer-end releases and saved
group memberships (both split segments remain in any group that contained the
original member).
Existing coincident joints keep their supports, springs and nodal loads.
Manual load cases, physical stations and partial distributed intensity profiles
follow the existing split rules, including rolled local spatial loads at cuts.
The new connector is a frame using project defaults, without releases or manual
loads and with zero spatial roll. Enabled self-weight includes its added length.
Adding the connection changes stiffness and invalidates results; analyze again.

Programmatic Python snippet for planning and validating a perpendicular or midpoint connection:

```python
from pynitegui.qt.construction import plan_connection
from pynitegui.qt.model import Project

project = Project()
project.add_member((0.0, 0.0), (120.0, 0.0))  # M1
project.node_at(60.0, 60.0)                   # N3
project.groups["Girder"] = {"nodes": [], "members": ["M1"]}

plan = plan_connection(project, "perpendicular", [("nodes", "N3"), ("members", "M1")])
print("Connector:", plan.connector, "| Split segments:", plan.splits["M1"])
print("Updated group members:", plan.definition.groups["Girder"]["members"])
```

## Linked Results

The native Results dock contains **Nodes**, **Displacements**, **Reactions** and
**Member forces** tabs. Nodes retains the combined overview. Header clicks sort
numbers by their full values; six-significant-digit display does not determine
the order. Undefined released-joint rotations remain `n/a`.
Selecting rows highlights the corresponding geometry and structure-tree items;
Ctrl/Command/Shift selection supports multiple entities. Selecting geometry
reveals and scrolls to its result rows, switching between node and member tabs
when needed. These selection changes do not edit the model or invalidate results.

The member tab loads end values and independent minimum/maximum values on demand.
The extrema in a row can occur at different stations; they are not one combined
force state. Double-click a member row to open **Member Detail** for that member
and snapshot. Unit and combination changes refresh the tables while preserving
entity selection. Engineering edits clear all active result tables until another
analysis; retained diagram windows continue to identify their own snapshots.

The **Equilibrium** tab compares global applied loads and support reactions for
the selected combination, including generated self-weight and partial distributed
loads. Planar models show FX, FY and MZ; spatial models show all six components.
Moments are taken about the first project node, whose coordinates are displayed.
Residuals and tolerances use the selected units. Each tolerance is `1e-7` times
the sum of absolute component contributions, plus an absolute floor of `1e-8`
kip for forces or `1e-6` kip-in for moments. Balance alone does not verify
structural design or modelling assumptions.

The dock labels analysis as analyzing, cancelling, cancelled, failed, current or
outdated. If a previous snapshot is retained during a new attempt, its identity
and combination remain explicit. Engineering edits clear its tables. A failed
attempt leaves the previous valid snapshot available, with failure details in
the status tooltip.

## Units

Use **Edit > Units** to choose length (mm, cm, m, in, ft) and force
(N, kN, lbf, kip) independently. All 20 combinations also appear in the
bottom-right selector; the four original preset names remain unchanged.
The dialog previews derived units before applying a change. Apply is undoable;
Cancel leaves the project unchanged. These choices persist in 2D/3D projects,
recovery snapshots and 3D copies without changing canonical engineering values
or invalidating valid results.

For custom choices with mm/cm/m geometry, material stress uses MPa and section
properties use mm2/mm4. With in/ft geometry, sections use in2/in4; stress uses
kip/in2 for kip forces and psi for other force choices. Moments, distributed
loads, weight density and support stiffness use the chosen length/force units.
The dialog shows these conventions even for mixed metric/Imperial choices.
Files retain their current schema versions and store a deterministic unit key;
older application builds that lack the custom choices reject those unit keys.

| Quantity | Imperial (in, kip) | SI (m, kN) | SI (mm, N) | Imperial (ft, kip) |
| --- | --- | --- | --- | --- |
| Coordinates, lengths, grid, displacements | in | m | mm | ft |
| Forces | kip | kN | N | kip |
| Moments | kip-in | kN-m | N-mm | kip-ft |
| Distributed intensity | kip/in | kN/m | N/mm | kip/ft |
| E and G | kip/in2 | MPa | MPa | kip/in2 |
| Weight density | kip/in3 | kN/m3 | N/mm3 | kip/ft3 |
| Section area | in2 | mm2 | mm2 | in2 |
| Iy, Iz, J | in4 | mm4 | mm4 | in4 |
| Rotation | rad | rad | rad | rad |

Density is weight per volume, not mass density in kg/m3. Load fractions,
Poisson ratio, combination factors, and deformation amplification are
dimensionless and do not change with units. Switching preserves grid spacing;
enter a new value in Edit > Grid when a round metric spacing is wanted.
Section and material names are identifiers and are not renamed by conversion.

The model, saved engineering numbers, and solver use canonical inch-kip units.
Only input/output boundaries convert. This avoids repeated conversion drift and
keeps old projects physically unchanged. Unedited property fields retain their
full internal precision even when displayed with fewer decimals. Open diagram
windows retain their analyzed geometry and loading, but follow the active unit
selection. Unit changes alone do not require another analysis.
Conversions use exact inch and pound-force definitions from
[NIST SP 811](https://pml.nist.gov/cuu/pdf/sp811.pdf), with other factors derived
by their physical dimensions.

## Engineering Scope

Dimensional inputs and results use the selected system listed above.
The editor models frames in the global XY plane. Out-of-plane translation and
rotations are restrained at every node. A pin restrains X/Y translation, a
roller restrains Y translation, and a fixed support also restrains Z rotation.
Custom supports independently restrain global DX, DY, and RZ. Bilateral elastic
springs may resist any otherwise free global DX/DY/RZ direction. Spring reactions
are the opposing stiffness times displacement/rotation and are included in all
reaction tables, envelopes, and exports. Inclined rollers are additionally available
for planar and spatial models within the method limits described under Supports and Springs. One-sided springs
are available in Iterative elastic. Separate axial links between existing joints
are described under Joint Springs; semi-rigid member-end springs are not implemented. Point loads support global FX, FY,
MZ, and signed angled forces. Member point/distributed forces additionally
support local x/y and member-relative angles. Nodal forces use global axes only;
distributed moments are not implemented.
Loads belong to named cases. User-defined combinations apply finite case factors.
Iterative elastic solves every complete combination independently with its own active contacts.
Linear elastic load increments use superposition about the prescribed support-motion state; P-Delta elastic solves each complete
combination independently with its own axial-load-dependent geometric stiffness. The initial project has
Case 1 and a Service combination at factor 1. No design-code factors or
envelopes are generated automatically.
### Automatic Self-Weight

Edit > Self-Weight opts into automatic gravity loading in a chosen load case,
with a positive multiplier and total unfactored weight in the current force
units. Frame members receive global downward FY uniform loads using their
own weight density times section area. Truss weight is lumped equally to the
two end nodes; it never creates transverse member bending. Zero-density members contribute no
weight. The case must appear in a combination to affect that combination;
combination factors apply normally. Existing manual loads are additional, so
do not also enter the same member self-weight manually. Generated loads appear
as read-only entries in the structure tree and respect case visibility filters.
They are recalculated after material/section changes and member splitting,
not duplicated as editable project loads. Disabling or changing self-weight is
undoable and invalidates results; case renaming follows the reference, and a
referenced case cannot be deleted. Density is weight per volume, not kg/m3;
do not multiply it by gravity again.
Member load positions are fractions measured from the start node.

### Release Formulation

Member moment releases act about local Z, normal to the XY frame. End releases
are independent: one member may hinge at a shared node while other members
retain a rigid connection. Releasing both ends supports pin-jointed frames with
nodal loads, but the member remains a beam and can still bend under transverse
member loads; it is not a separate axial-only truss element. Axial DX and shear DY
releases disconnect their corresponding member-end translations without changing
joint supports or other members at that node. Released member ends can therefore
move relative to the joint: node tables show joint displacement while member
deflections show the member side of the release. Spatial frames also expose
local DX/DY/DZ, RX/RY/RZ releases for linear frame-only analysis. Partial-stiffness connection
releases are not implemented.

PyNite 3.0.0 condenses translational releases correctly for forces but its member
deflection reconstruction otherwise uses joint translations at released ends.
The linear-analysis adapter recovers the eliminated end displacements from
PyNite's uncondensed stiffness and fixed-end vectors with zero released-end force,
then uses PyNite's own deflection/extrema routines. It does not alter the global
solve or nodal reactions. Analytical axial-release and fixed-guided bending
benchmarks cover this behavior, including split members and result transport.

**Spatial rotational releases (development after RC4).** Each frame end has
local RX/RY/RZ flags. RZ retains the existing `release_start`/`release_end` names;
RX/RY use `release_start_rx`, `release_start_ry`, `release_end_rx` and
`release_end_ry`. Both RX ends cannot be released. Linear elastic analysis without
surface geometry is required; unsupported configurations fail before solving.
Supports and springs remain global and are not changed by member releases.

The adapter builds an orthonormal global basis G for joint rotations unused by
all incident frame ends, rotational supports and springs. This handles oblique
and rolled members without accidentally fixing a physical global component.
It verifies K G = 0 and Gᵀ(P − FER) = 0 for each factored combination, then solves
with the numerical coordinate gauge K + G S Gᵀ, equivalent to eliminating these
unused coordinates. S is a positive numerical scale; it is not a physical spring
and produces no physical reaction for compatible loads. Nearly dependent axes,
unresisted moments and connected hinge mechanisms are rejected. Translations
and connected rotational mechanisms never enter G.

Before accepting results, every free physical joint equation is checked against
the unaugmented engine stiffness, and all six whole-model force/moment balances
must pass for every combination. Member-side eliminated rotations are recovered
from PyNite's uncondensed stiffness and fixed-end vector, including member loads.
The gauge is only a coordinate reference for nonunique joint motion. Node data
uses `None` internally and **n/a** in numerical tables/CSV/MCP for any component
participating in an unused direction. MCP node results also expose paginated
`inactive_rotation_directions` as global unit vectors, with a `rotation_note`.
Recovered local member-end RY/RZ slopes are separate from those joint angles;
a free uniform RX twist must not be interpreted as a unique angle.

Independent benchmarks cover biaxial simply supported beams (closed-form moments,
deflections and slopes), internal hinges, released free-tip bending, point torque,
reversed/vertical/oblique axes, roll, signed/zero combinations, mixed connections,
rotational springs and genuine mechanisms. Converted planar Gerber/arch examples
retain their in-plane response. Released P-Delta, slab coupling and nonlinear
connections remain unsupported.

**Spatial translational releases (development after RC4).** End DX/DY/DZ use
`release_start_x/y/z` and `release_end_x/y/z`. They share the same condensed
linear stiffness/load vectors and the recovered member-side displacement path.
Each axial/torsional channel requires at least one connected end. In each bending
plane, at most two of its four end translation/rotation components can be released,
and both transverse translations cannot be released. These conditions keep the
eliminated local stiffness block invertible; global stability is checked separately.
Every recovered released component must also satisfy its zero-force/moment equation.

Independent axial-field and Euler–Bernoulli flexibility benchmarks cover either
end, both bending planes, uniform/partial/varying/point loads, signed/zero factors,
reversal, vertical/oblique members, roll, springs/other incident members and splitting.
Only unused rotations enter the coordinate gauge above. Disconnected or otherwise
unstable joint translations remain rejected. Node results retain the joint motion;
Properties and member reports give **member-end translations in rolled local axes**.
MCP `read_results(kind='members')` adds a unit-labelled `released_end_translations`
table for the members present on that page, separate from global node results.
Changing display units preserves the snapshot and converts the reported lengths.
Released frames with P-Delta or surfaces remain unsupported.

The sliding-beam example uses a 204 in inclined member, roll 31 degrees and uniform
local qx = +0.002, qy = -0.001, qz = -0.0006 kip/in. Both joints are fixed; end-j
DX/DY/DZ are released while rotations remain connected. Its member-side end motion
is dx = qx L²/(2EA), dy = qy L⁴/(24EIz), dz = qz L⁴/(24EIy), even though joint
translations remain zero. Service gives dx = +0.000139324 in, dy = -0.00487912 in
and dz = -0.0975823 in with the example's section/material. End-j axial/shear forces are zero; support moments
remain. Reversed and Zero combinations show signed/zero superposition. This is
an idealized connection, not a unilateral contact or partial-stiffness model.

### Axial-Only Trusses

Choose Type = truss in the member inspector, bulk inspector, or Model Tables
for an explicitly axial-only member. Truss ends are implicitly pinned; saved
frame hinge settings are retained but ignored until switched back to frame.
Dashed member lines and end circles distinguish trusses on the editing canvas.
Materials and section area determine EA stiffness; Iy/Iz/J remain stored for
switching back to a frame but do not affect the planar truss response.
The adapter uses [PyNite rotational end releases](https://pynite.readthedocs.io/en/latest/member.html)
with strict joint-only loading to enforce this behavior in the XY model.
Member point/distributed forces and moments are rejected on trusses, including
when changing a loaded frame to truss. Move loads to nodes explicitly; there is
no silent conversion. Splitting a straight truss bar creates a new joint that
must be properly restrained or braced: an unbraced intermediate joint generally
introduces a transverse mechanism. Mixed frame/truss structures are supported;
a rigid frame connection at a shared joint retains its rotational DOF.

When every connected member end at a node without an RZ restraint or spring is hinged, the shared
rotation has no stiffness. Analysis removes that unused rotation from the
unknowns without restraining translations or transferring connection moments.
Results show RZ as n/a for those joints, not a physical zero rotation. Individual
member end rotations and deformations remain governed by the released beam.
A net nodal MZ on such a joint is rejected for each analyzed combination unless
a moment-resisting connection, rotational support restraint, or RZ spring is provided. Real translational
mechanisms are not hidden by adding translational restraints.

### Stability Diagnostics

Analysis checks whether the actual supports prevent planar rigid-body motion
and lists affected global DX/DY/RZ directions when they do not. Solver
instability errors are translated into joint-level messages where possible.
A diagonally scaled stiffness check rejects singular/numerically ill-conditioned
results even when the solver returns finite values. Up to 600 free planar degrees
of freedom it uses a dense spectral check. Larger models retain sparse matrices
and inspect up to six near-zero modes with a shifted sparse eigensolver. This
targets mechanisms in the positive-semidefinite elastic stiffness, not buckling
modes. Zero-stiffness directions are detected directly, including in large
models. Diagnostics show up to 24 affected node/direction labels; these are hints,
not a unique identification of every defective member. Very large stiffness
contrasts can cause poor conditioning without a physical mechanism. An incomplete
sparse check does not certify the model: a found mechanism is reported, otherwise
results are rejected with a convergence message. Nonfinite-result checks remain
active. P-Delta additionally checks the actual effective stiffness used for each
combination before the second-order solve. For larger systems it targets the
smallest algebraic eigenvalue, since an indefinite stiffness can have modes far
from zero. Nonpositive effective stiffness rejects the result; this is not a
buckling load-factor calculation or a material-plastic stability assessment.
Sparse factorization can still consume substantial memory for large models.

### Material Library Reference

Each member references a reusable material definition. Editing that definition
updates every member assigned to it and invalidates results. Split member
segments inherit the original material. The default definition is Steel_A992;
E/G and weight density use the selected units. Materials remain linear elastic;
yield strength and nonlinear constitutive models are not represented. By default,
G is derived from E and nu for isotropic elasticity. The optional independent
`shear_modulus` supplies the frame/truss adapter's G directly, notably for GJ
in spatial torsion, while retaining E and nu. Axial-only trusses use EA, so
changing G does not alter their axial stiffness. This does not define general
anisotropic elasticity. Numerical edits, including independent G, clear library
provenance; a preset cannot claim unchanged library properties with an override.
MCP materials use canonical ksi: `shear_modulus: null` derives G, and a positive
finite number supplies it. This field is included in model/snapshot identity.
Plate and surface-recipe materials require derived G because the locked shell
formulations recompute it from E and nu; explicit overrides are rejected before
preview/analysis. Their existing recipe formats remain unchanged.

![Optional independent shear modulus in the native material editor](docs/assets/screenshots/independent-g.png)

Material-library presets are reference starting points, not certified grades.
US steel uses the [PyNite Quickstart](https://pynite.readthedocs.io/en/latest/quickstart.html)
elastic constants and weight density. EU steel and C30/37 concrete use
[JRC Handbook 3](https://eurocodes.jrc.ec.europa.eu/sites/default/files/2021-12/handbook3.pdf)
(steel Annex Table 2; concrete Chapter VI and Annex Table 9). Aluminum uses
the [MIT material database](https://www.mit.edu/~6.777/matprops/aluminum.htm).
Mass densities for EU steel/aluminum are converted with standard gravity
9.80665 m/s2; the UI and PyNite receive weight density, not mass density.
Concrete presets assume uncracked, short-term stiffness. The RC-weight variant
changes density only, not reinforcement stiffness. No preset adds cracking,
creep, plasticity, yield strength, buckling, or a design-code check. Verify
properties for the actual grade, alloy, aggregate, and conditions of use.

### Section Library Reference

Each member also references a reusable section definition. Area uses in2 or mm2;
Iy, Iz, and J use in4 or mm4 in the member local axes. Iz governs in-plane bending
for the current XY frame model. Custom properties are entered directly;
definition names alone do not perform a section-catalog lookup. The initial
default uses W18x35 properties but is classified as custom, like older saved
definitions. Split segments inherit their original section.

The offline library contains 15 doubly symmetric wide-flange, square,
rectangular, and round HSS sections, not a complete catalog. Its numerical
properties come from the August 2023 [AISC Shapes Database v16.0](https://www.aisc.org/aisc/publications/steel-construction-manual/aisc-shapes-database-v160/),
consistent with the 16th Edition Manual, first printing. The source workbook was
retrieved from this [public mirror](https://github.com/OpenCivil-Project/Open-Structures/blob/f32abe5b162cb66aa590e3c2b107b7a726124713/app/resources/aisc-shapes-database-v16.0.xlsx)
because the official download returned HTTP 403. Its SHA-256 is
`82d0ceb96a0d938ae1a6bd9637cb10a1e269225b5d668dce5b0bdc8d86013496`.
Only designation, A/Iy/Ix/J and the 15 shapes' dimensional numerical facts are
bundled, not the workbook. The dimension excerpt and worksheet row references
are preserved in `tests/fixtures/aisc_v16_dimensions.json`. The mirror revision
used for these checks is `f32abe5b162cb66aa590e3c2b107b7a726124713`; its workbook
hash matches the original library source above.
Values use U.S. customary columns C, F, AQ, AM, AX; metric previews convert
these values rather than using the workbook's separately rounded metric columns.
Strong-axis bending maps catalog Ix to PyNite Iz and catalog Iy to PyNite Iy.
Weak-axis bending swaps those inertias; A and torsional J stay unchanged.
HSS design properties are taken directly from the database, not recalculated
from nominal wall thickness. Imported catalog properties and orientation are
validated on reopen; modified values must be classified as custom. Materials
remain a separate assignment, and imports do not change them. This is a stiffness
library, not a strength, buckling, or code-compliance check. Verify suitability
and section properties independently for engineering use.

The chooser includes a resizable **dimensioned section sketch** alongside the
numerical property table. Wide flanges show d (depth), bf (flange width), tw (web
thickness) and tf (flange thickness). Box HSS shows Ht/B; round HSS shows OD.
Both HSS families show nominal and design wall thickness separately, and draw
the design wall. Source US columns are G/L/Q/T for wide flanges, I/N/W/X for box
HSS, and K/W/X for round HSS. Dimensions convert to the current project's length
units. They use the published actual dimensions, not values inferred from the
section name: W18X35 depth is 17.7 in, while HSS6.625X0.280 has published OD
6.63 in. Select Weak axis to rotate the sketch 90 degrees within the fixed local
y/z axes, matching the table's Iy/Iz swap. Empty searches clear both previews.

The outline is idealized: fillets and HSS corner radii are omitted. It does not
recalculate A/I/J, supply stress recovery or perform code design. Browsing and
rotating do not edit the project; Add to Project uses the existing validated
catalog-property import and provenance workflow.

[![Native section chooser with dimensions, numerical properties and axis orientation](docs/assets/screenshots/section-dimensions.png)](docs/assets/screenshots/section-dimensions.png)

### Project File Formats

Version 1 files migrate their shared material to a named Project material.
Version 1 and 2 files migrate their shared section to a named Project section.
Versions 1 through 4 migrate existing loads into Case 1 with the original
Service combination. Version 3 point loads and version 4 distributed loads
remain supported. Versions 1 through 5 migrate to rigid member ends.
Versions 1 through 6 open in Imperial, preserving their original inch-kip values.
New 2D saves use version 35 and retain material/section definitions, member
assignments, load cases, combination factors, the default load case, and each
member end moment release, plus the selected unit system, point-load angle,
and custom support restraints. Version 10 adds local force directions and
angled distributed loading; version 9 and older files retain their saved global
force directions and physical magnitudes.
Version 11 adds the optional self-weight case and factor. Versions 1 through 10
open with automatic self-weight off so existing reactions do not change.
Version 12 adds section catalog provenance and strong/weak-axis orientation.
Older files retain their exact numerical properties as custom definitions.
Version 13 adds material-library provenance; older materials remain custom.
Version 14 adds the frame/truss member type. Earlier files keep frame behavior,
including any existing end moment releases, without changing their response.
Version 15 adds global support-spring stiffnesses and member-local axial/shear
releases. Older files default to zero springs and connected translations.
Older project loads retain their original directions and magnitudes. The JSON units field
remains in-kip to identify the canonical storage units; unit_system controls
presentation and input conversion.
Malformed files are rejected before replacing the active project. Missing fields,
incorrect collection/entity shapes, unknown entity fields, invalid references,
boolean/string/nonfinite numerical values, and duplicate JSON keys produce
readable errors. JSON syntax errors include their line and column. Supported
planar versions 1 through 15, 21, 23, 25, 27, 29, 31, 33 and 35 are supported; legacy files are migrated without modifying the input; spatial
versions 16/17/18/19/20/22/24/26/28/30/32/34/36/38/40/42 require an explicit `dimension: "3D"` marker and are validated separately.
Spatial version 17 adds global angular forces with azimuth (`angle`) and
`elevation`; version 16 axis-based loads migrate without changing their physics.
Unsupported future versions and angular fields in version 16 are rejected.
Spatial version 18 adds axial-only truss members; versions 16/17 remain frame-only
inputs and migrate without changing their geometry, supports or loads.
Spatial version 19 adds a required `surfaces` recipe map; versions 16/17/18
migrate to an empty map and cannot contain a surface field. Surface recipes keep
their own strict format/version metadata and are validated/generated before a
project replaces the active model.
Spatial version 20 adds required `surface_analysis_enabled` (boolean) and
`surface_pressures` (surface identifier to case-to-pressure map, canonical kip/in2).
Older spatial files migrate with coupled analysis disabled and empty pressures.
Surface rename/delete and load-case rename/delete preserve or guard these references.
Planar version 21 and spatial version 22 add required `analysis_method`
(`linear` or `p_delta`). Earlier files default to linear elastic and cannot silently
contain a second-order setting.
Planar version 23 and spatial version 24 add required editing-only `groups`
(name to `nodes`/`members` ID lists), `levels` (name to canonical inch global-Y
elevation) and `snap_levels` (boolean). Older files open with empty maps and
snapping off. Nonempty metadata in older formats is rejected rather than dropped.
Planar version 25 and spatial version 26 add optional material `shear_modulus`
(null for derived G, positive finite canonical ksi for an independent value).
Older files migrate with derived G and cannot contain an independent override.
At that stage saves use 25/26; older applications reject these versions rather than lose
the input. Standalone plate/mesh recipe formats remain unchanged and derived-G only.
Spatial version 28 adds required `surface_supports`: surface identifier to outer
edge (`left`/`right`/`bottom`/`top`) to a nonempty list of unique global rigid DOFs.
Omit free edges. Legacy spatial versions migrate to an empty map; nonempty edge
assignments in older versions and a missing field in version 28 are rejected.
Assignments require rectangular Quad geometry and follow its current mesh.
Spatial version 30 adds required frame-end RX/RY/RZ booleans, retaining the legacy
RZ field names and adding the four RX/RY fields listed under Release Formulation.
Older spatial files migrate with all new flags false. Nonempty rotational release
flags in older formats and missing release fields in v30 are rejected, rather than
silently changing connections.
Spatial version 32 adds required DX/DY/DZ booleans at each frame end. It reuses
the four previously false-only x/y fields and adds `release_start_z`/`release_end_z`.
Older spatial formats migrate with all translational flags false; nonfalse flags
in older versions, nonboolean flags and missing fields in v32 are rejected.
Planar version 27 adds required node `support_angle` in degrees and the `inclined`
roller preset. Older versions migrate to angle 0 without changing supports;
nonzero angles/inclined presets in older schemas, missing v27 angles and malformed
values are rejected. Spatial projects retain their existing support schema;
nonzero support angles are rejected and no planar angle field is serialized.
Spatial version 34 adds required node `support_angle` (normal azimuth) and
`support_elevation` fields, the `inclined` preset and additional global restraints
for that preset. Earlier spatial versions migrate zero orientation with their
original supports; inclined/nonzero orientations in older schemas are rejected.
Planar v27 keeps its original tangent convention. Missing current fields, malformed
angles and angles attached to other presets are rejected.
Planar version 29 and spatial version 36 add required node `settlement_*` fields:
DX/DY/RZ and inclined-normal translation in 2D; all six global DOFs plus normal
translation in 3D. Values are canonical inches/radians, default zero. Older schemas
migrate zero movement without altering support conditions; nonzero movement in
older versions, missing current fields, nonfinite/non-numeric values, movement on
free/spring-only directions and inconsistent normal/global prescriptions are rejected.
Planar **v31** and spatial **v38** add required member `behavior`, per-spring
`spring_*_mode` and project iteration/load-step/tolerance settings. Legacy files
migrate to bilateral behaviour and default controls. Nondefault new fields in
old versions, missing current fields, invalid direction/type combinations and
nonpositive one-way spring stiffnesses are rejected.
Planar **v33** and spatial **v40** add required material `fy` and section
`Zy`/`Zz`/`steel_material` fields. Nullable defaults keep legacy definitions elastic.
Nondefault plastic properties in older versions, missing current fields and
inconsistent profile/material bindings are rejected.
Planar **v35** and spatial **v42** add a required root `joint_springs` object with
explicit name/start/end/stiffness/behavior values. Legacy files migrate to an
empty collection; a nonempty collection in an older version is rejected.
Standalone `.pyniteplate` **v5** adds Winkler soil subgrade springs
(`subgrade_modulus`, `subgrade_mode`) and concentrated transverse `point_loads`;
**v6** adds in-plane shear-wall fields (`analysis_mode`, `wall_supports`,
`wall_stories`, `wall_loads`), migrating v1–v5 files cleanly without breaking
existing v5 mat-foundation files. Standalone `.pyniteshell` **v1**
(`format: "pynitegui-curved-shell"`, `version: 1`, `units: "in-kip"`) stores
canonical inch-kip curved-shell definitions (`shape`, `parameters`, `mesh_size`,
`thickness`, elastic `material` with strict keys `{name, E, nu, rho, preset}`,
`kx_mod`, `ky_mod`, `origin`, `axis`, `mesh_name`, `unit_system`, ring
`supports`, `load_case`, `load_factor`, `pressure_cases`, `combinations`,
`self_weight_case`, `self_weight_factor`), rejecting duplicate keys, extra
fields, independent `shear_modulus`, steel `fy`, and unsupported versions. New
saves use planar v35, spatial v42, plate v6, mesh v1 and shell v1; standalone
plate/mesh/shell definitions omit steel plastic properties and independent `G`.

Spatial files retain XYZ, all six restraints/springs, and roll. Unknown/future
versions are rejected rather than guessed. Node and member identifiers must be
distinct so load targets are unambiguous.
Editing a definition updates all members assigned to it and
invalidates analysis results.
No self-weight is applied automatically. Drawing an intersection alone does not
connect it: use Edit > Connect Intersections to create explicit shared endpoints.
Analysis requires one connected structure and rejects overlapping members or
nodes inside unsplit members, avoiding implicit solver connections. Geometry
connections use an absolute tolerance of 1e-8 inches. Distributed intensity is
force per unit member length, not projected length. Member splitting, subdivision
and intersection connection commands work in both 2D and 3D.

Results are invalidated after engineering edits and belong to the analyzed project revision.
Unit selection changes presentation only and retains valid analysis results.
Result diagrams already open remain snapshots of that analysis.

### Diagram Sign Conventions

Whole-structure diagrams use a consistent cut orientation from the endpoint with
the smaller (X, Y) coordinate to the larger endpoint. Positive shear and moment
offsets lie on the left normal of that direction. This makes diagram geometry
independent of member drawing order; negative sagging moments appear below a
horizontal beam. Axial force N uses the PyNite convention: positive compression
and negative tension. Axial force is independent of member drawing direction;
compression offsets lie on the same canonical left normal, and tension offsets
lie on the opposite side. Each whole-structure quantity has a common amplitude
scale across all members. Member Detail retains PyNite local Fy/Mz signs. Point forces
and concentrated moments include both sides of each discontinuity.

## Architecture

- `src/pynitegui/qt/model.py`: validated, serializable project data.
- `src/pynitegui/qt/units.py`: canonical-to-display conversion factors and presets.
- `src/pynitegui/qt/annotations.py`: shared support/release symbols and factored load context.
- `src/pynitegui/qt/view_focus.py`: canonical geometry bounds for selection/finding camera navigation.
- `src/pynitegui/qt/recent_projects.py`: bounded recent-history display and preferences-only cleanup.
- `src/pynitegui/qt/help_menu.py`: native documentation links, searchable shortcuts, About and copyable version details.
- `src/pynitegui/qt/analysis_method.py`: saved elastic analysis choices, supported scope and native settings.
- `src/pynitegui/qt/released_member.py`: linear released-translation recovery using PyNite matrices.
- `src/pynitegui/qt/spatial_releases.py`: spatial unused-rotation bases, verified coordinate gauges and released-end recovery.
- `src/pynitegui/qt/analysis.py`: project-to-PyNite adapter and analysis results.
- `src/pynitegui/qt/spatial_model.py`: separate six-DOF spatial definitions and format.
- `src/pynitegui/qt/spatial_surfaces.py`: project mesh ownership, immutable geometry
  cache, explicit analysis opt-in and mesh result payloads.
- `src/pynitegui/qt/surface_solver.py`: conforming rectangular Quad assembly,
  pressure/self-weight loading and shared solver-node ownership.
- `src/pynitegui/qt/spatial_analysis.py`: linear/P-Delta spatial solver and mechanism checks.
- `src/pynitegui/qt/spatial_view.py` and `viewport3d/`: native controls/bridge and Three.js.
- `src/pynitegui/qt/spatial_results.py`, `spatial_diagrams.py`: spatial sampling/exports/plots.
- `src/pynitegui/qt/analysis_jobs.py`: isolated solver processes, phase messages,
  thread-safe cancellation, and cleanup before publishing results.
- `src/pynitegui/qt/live_analysis.py`: optional debounce, cancellation and
  latest-revision scheduling around the existing background analysis lifecycle.
- `src/pynitegui/qt/toolbar_icons.py`: native vector tool icons following the theme.
- `src/pynitegui/qt/results_panel.py`: native sortable result tabs, entity links,
  lazy member tables, equilibrium display and analysis/snapshot status.
- `src/pynitegui/qt/equilibrium.py`: independent global load resultants and
  reaction balance with explicit force/moment tolerances.
- `src/pynitegui/qt/model_findings.py`: model/analysis finding review and
  conservative navigation for recognized geometry references.
- `src/pynitegui/qt/geometry_tools.py` and `geometry_panel.py`: atomic transform,
  generator and merge candidates with the shared native preview dock.
- `src/pynitegui/qt/station_queries.py` and `station_query_panel.py`: verified
  continuous-segment governing locations inside retained envelopes.
- `src/pynitegui/qt/construction.py`: validated connection candidates and native
  perpendicular/midpoint previews with explicit load-preserving member splits.
- `src/pynitegui/qt/app.py`: Qt graphics editor, inspector, undo commands,
  background analysis, and a consistent light application theme.
- `src/pynitegui/qt/diagrams.py`: whole-frame axial/SFD/BMD views, member detail plots,
  and sampling on both sides of force and moment discontinuities.
- `src/pynitegui/qt/envelopes.py`: combination bounds, governing combinations,
  envelope tables/curves, exact station inspection, and atomic CSV export.
- `src/pynitegui/qt/diagram_labels.py`: renderer-aware diagram label placement
  for interactive views and printed images.
- `src/pynitegui/qt/materials.py`: material definition manager and property editor.
- `src/pynitegui/qt/sections.py`: section definition manager and property editor.
- `src/pynitegui/qt/section_library.py`: offline catalog facts and axis mapping.
- `src/pynitegui/qt/material_library.py`: reference elastic and weight-density presets.
- `src/pynitegui/qt/load_cases.py`: load-case manager and combination factor editor.
- `src/pynitegui/qt/recovery.py`: per-window atomic recovery snapshots and validation.
- `src/pynitegui/qt/reports.py`: unit-aware CSV exports and native printable reports.
- `src/pynitegui/qt/examples.py`: fresh, canonical-unit example beam/frame models.
- `src/pynitegui/qt/theme.py`: shared light/dark widget, canvas, and plot styling.
- `src/pynitegui/qt/self_weight.py`: opt-in case/factor editor and weight preview.
- `src/pynitegui/qt/model_tables.py`: atomic numerical geometry/load editing.
- `src/pynitegui/qt/spatial_conversion.py`: explicit, independently validated
  2D-to-3D definitions and support/force convention mapping.
- `src/pynitegui/qt/spatial_reports.py`: snapshot-based, WebGL-independent spatial
  diagram projections, rolled-axis ribbons and print-friendly report images.
- `src/pynitegui/qt/bulk_edit.py`: explicit multi-entity property assignments.
- `tests/`: project, solver, diagram, and Qt interaction regression tests.

## Development

Use the focused runner during development. With no group it runs three smoke
checks; it does not default to the full suite:

```sh
uv run --locked python -B scripts/test.py
uv run --locked python -B scripts/test.py smoke ui
uv run --locked python -B scripts/test.py --list
uv run --locked python -B scripts/test.py ui --dry-run
```

| Change | Focused checks |
| --- | --- |
| Label, spacing, palette or generic native widget interaction | `smoke ui`, plus the affected feature class/module |
| Geometry, assignments, material/section editors, persistence or unit editors | `model`, plus `engineering` when definitions, conversions or solver input change |
| Structural calculations, stability, loads, supports or shared solver logic | `engineering` and affected `model`/`surfaces` checks; full suite for shared contracts |
| Mesh recipes, slab/plate workspaces, coupling or surface topology | `surfaces`; add `mcp` for remote editing and `viewport-surfaces` for rendering/selection changes |
| MCP schemas, permissions, edits or control mode | `mcp` with `--extra mcp`; add affected model/surface/engineering groups |
| Analysis workers, live recalculation, recovery or shutdown | `integration` and affected feature groups |
| 3D frame drawing, picking, orbit or rendering | `viewport-frame`; both viewer suites with `viewport` when shared renderer code changes |
| Documentation | `docs tooling`, followed by the strict docs build/link check below |
| Packaging/version metadata | `release`; complete the release validation checklist for distributions |
| Test runner/group definitions | `tooling` and `--check`; verify full selection and the full suite when changing shared test infrastructure |

Groups select existing modules or complete test classes; files with mixed
responsibilities can be split between groups without moving code or breaking
fixture imports. Some UI/model integration tests perform small example solves to
check displayed results or editing behaviour. The dedicated engineering and
surface benchmark suites are excluded from `ui`.

Combine groups or target one module, class or method; overlapping selections run
each test once:

```sh
uv run --locked --extra mcp python -B scripts/test.py mcp surfaces
uv run --locked python -B scripts/test.py test_qt_materials.MaterialEditorTests
uv run --locked python -B scripts/test.py test_qt_theme.ThemeTests.test_multiple_editors_sync_theme_actions
uv run --locked python -B scripts/test.py --check
```

`tests/groups.toml` assigns every test class to exactly one primary group. New
classes or modules without ownership, unknown selectors and duplicate primary
ownership fail validation. The smoke profile selects a few methods across groups.
Listing, dry runs and coverage checks use only Python's standard library and do
not import unrelated tests, Qt, PyNite or optional SDKs. `--collect-only` imports
only the selected Python tests and lists their IDs without executing them.
`-v` prints individual results; `--failfast` stops after a failure. Failures and
missing viewport tools return a nonzero status. This runner installs nothing.

The viewport groups invoke the existing offline scripts, using the separately
installed Node/Playwright/Chromium tools described below and the same
`PLAYWRIGHT_MODULE` / `PLAYWRIGHT_BROWSERS_PATH` environment settings. The `docs`
group runs documentation unit checks; the strict site build remains a separate
command so normal tests do not require Zensical. `mcp` needs the optional extra to
include wire tests; otherwise those tests retain their existing skip behaviour.

Run the complete Python suite for changes to shared infrastructure/model/solver
contracts and before releases. A passing focused group is not permission to
ignore a known failure elsewhere. `all` includes every Python group, including
smoke cases through their primary classes, but does not start browser checks,
performance benchmarks or a documentation build automatically. An explicit `all`
run compares actual test IDs with ordinary unittest discovery before execution,
including inherited or dynamically supplied cases:

```sh
uv run --locked --extra mcp python -B scripts/test.py all
# Original unittest discovery remains supported:
uv run --locked --extra mcp python -B -m unittest discover -s tests
```

The Qt interaction tests run offscreen. The suite covers project persistence,
undo/redo, result invalidation, analytical beam checks, portal-frame diagrams,
inclined/reversed members, point-force/moment jumps, explicit member connections,
load preservation during splitting, rejection of invalid model topology,
mixed-material/section stiffness, legacy-file migration, and material/section
assignment with undo.

Spatial regressions cover all six cantilever DOFs, biaxial tip moments, torsion,
roll/inertia changes, oblique local/global transformations, uniform/varying loads,
springs, missing out-of-plane restraints, self-weight, spatial combinations,
version dispatch, units, editing history, snapshots and reports. Widget tests use
`PYNITEGUI_NO_WEBENGINE=1` to avoid initializing Chromium; this is a test-only switch.
Visible installed-wheel checks are separate. Install the MCP wheel into a fresh
environment outside the checkout, use its Python in an active desktop session,
and leave `QT_QPA_PLATFORM` and `PYNITEGUI_NO_WEBENGINE` unset:

```sh
cd /tmp
/tmp/pynitegui-rc-mcp/bin/python /absolute/path/to/PyniteGUI/scripts/smoke_desktop.py --output /tmp/pynitegui-desktop-qa --hold
```

The script rejects editable imports and offscreen mode. It uses disposable
settings/projects, QtTest clicks and application commands for generators,
arrays, undo/redo, save/reopen, background analysis, governing stations, CSV/PDF,
both official space frames, actual WebEngine rendering and MCP lock/unlock on
an ephemeral local port. It records screenshots, dependency/renderer diagnostics
and a check list in the output directory; a timeout trace helps diagnose stalls.
The `--hold` option leaves the verified window open for human checks. File paths
are supplied programmatically, so real OS file pickers, keyboard shortcuts and
the interactive print dialog still require human verification. It does not
certify physical printing or any platform on which it was not run. See
[RELEASE.md](RELEASE.md) for exact observed versions and outstanding gates.

For real viewport checks, install Playwright in a separate developer environment
with its Chromium browser, then run `node tests/viewport3d.spec.cjs` with Playwright
available to Node (or set `PLAYWRIGHT_MODULE` to its installed package directory).
The script serves local assets temporarily and closes both browser/server after
testing desktop canvas pixels, framing, six signed gizmo views, keyboard reset,
zoom/selection preservation, orbit, node picking, all three work-plane drawing
modes, six force/moment overlays with rolled members, PNG capture and dark
appearance. Screenshots go to `/tmp/pynite-3d-qa`
by default, configurable with `VIEWPORT_QA_OUTPUT`. It does not launch the user's GUI.
`PLAYWRIGHT_EXECUTABLE_PATH` optionally selects an installed Chromium-compatible
test browser; otherwise Playwright uses its downloaded Chromium.

### Documentation Site

Zensical is an optional **docs dependency group**, not an application dependency
or an MCP extra. From the repository root:

```sh
uv run --locked --group docs python scripts/docs.py build
uv run --locked --group docs python scripts/docs.py serve --port 8000
```

The preview binds to `127.0.0.1` only. Choose another port if 8000 is occupied.
Preparation runs once at startup; restart the preview after editing the GUIDE,
project records or authored `docs/` sources to regenerate the topic pages.
The build performs a clean strict Zensical build, then checks local HTML links,
anchors, images and assets. `python scripts/docs.py check` repeats that check
without rebuilding. `prepare` only regenerates the documentation input tree.
No Qt, PyNite, server or application module is imported by the docs tooling.
CI uses `--only-group docs` so it need not install the desktop/scientific stack.

The GUIDE remains the maintained detailed reference. `scripts/docs.py` maps every
GUIDE heading into a topic page and copies the roadmaps, changelog and release
record, rewriting repository-document links. Unmapped or duplicate headings and
navigation omissions fail preparation. `docs/` contains authored entry pages,
the first-model tutorial, ten step-by-step workflow and MCP cookbook tutorials
under `docs/tutorials/`, the feature index, custom styles and screenshot assets. Add or update detailed
workflows here in GUIDE.md, not in generated topic files. Update the topic map and
`zensical.toml` navigation if you add a heading. Keep the feature index and tutorials
accurate when workflows change. This avoids two competing copies of the manual.

Generated Markdown/assets live under `.docs-build/docs`; built HTML lives under
`site`. Both are ignored. The existing logo and screenshots are copied from
`assets/`; current workflow screenshots live in `docs/assets/screenshots/` and
are copied with the authored pages. GUIDE image links use `docs/assets/...` so
they resolve in the repository; generation rebases them for each site topic.
Search and light/dark appearance
are provided by Zensical; system fonts avoid runtime Google Fonts requests.
The documentation describes the current checkout and explicitly distinguishes
experimental surface geometry/coupled slabs from established frame and separate
plate-only workflows.

Refresh the native screenshots from the desktop development environment with
`python -B scripts/capture_docs.py` (or use `--output` for a review directory).
The script captures real widgets with temporary example files and settings,
including a genuine topology finding and solved P-Delta result. It does not
open web links or use personal project history. It defaults to Qt's offscreen
platform; platform fonts can change the resulting pixels. Inspect every image
before committing it. The three-storey image comes from the real offline 3D
viewport check: run `node tests/mesh_viewport.spec.cjs` with Playwright configured,
then copy `/tmp/pynite-mesh-qa/multistorey.png` to
`docs/assets/screenshots/three-storey-slabs.png`. See the mesh viewport QA setup
above. Capturing images requires the desktop/viewport dependencies; building
the manual still requires only the docs dependency group.
The 3D readability screenshot comes from `node tests/viewport3d.spec.cjs`:
copy `/tmp/pynite-3d-qa/desktop-diagram-readability.png` to
`docs/assets/screenshots/spatial-diagram-readability.png` after inspecting it.

`.github/workflows/docs.yml` builds/checks pull requests, uploads the generated
site and deploys only trusted pushes to `master` or manual runs on that branch.
It does not publish Python packages or alter release tags. To enable the planned
site at `https://praksharma.github.io/PyniteGUI/`, the repository owner must select
**Settings > Pages > Build and deployment > Source: GitHub Actions**, then push
the documentation commit or run the Documentation workflow on master. The website
URL is a deployment target, not a claim that the site is already live.

For standalone documentation tests:

```sh
uv run --locked --group docs python -B -m unittest discover -s tests -p 'test_docs.py'
```

Optional desktop browser QA: after building, run `node tests/docs_site.spec.cjs`
with Playwright/Chromium installed separately (or set `PLAYWRIGHT_MODULE` as in
the viewport checks). It serves `site/` under the existing GitHub Pages `/PyniteGUI/` prefix
and checks images, search navigation, dark mode, key topics and desktop overflow.
It closes its temporary server/browser and writes screenshots to
`/tmp/pynite-docs-qa` (override with `DOCS_QA_OUTPUT`).

### Spatial Performance Checks

Spatial member sampling is cached in canonical model units, shared by the
viewport, Member Detail, envelopes and report diagrams. Each solver snapshot
owns a least-recently-used cache with a 32 MiB sample-array budget. Keys separate
snapshots, combinations, members, geometry/roll/type and load-boundary stations;
unit, selection and display-only changes reuse read-only arrays. Fresh analyses
use fresh caches, and solver serialization drops cached arrays. There is no
change to numerical sampling density, one-sided load jumps or solver signs.

Run the optional analytical benchmark from the repository root:

```sh
uv run --locked python -B tests/benchmark_spatial.py
```

It solves 10-, 50- and 100-segment spatial cantilevers and emits JSON with solve,
cold sampling, five warm reads, station counts and cache bytes. On this Linux
Python 3.12.15 run (2026-10-09), the 100-member cold read took 0.85 seconds and
warm reads took 0.15-0.21 milliseconds, retaining 585,600 sample-array bytes.
These are sampling-only measurements, not complete UI redraw or solver speedups.

For optional large-model desktop rendering checks, use the same separate
Playwright installation as above:

```sh
VIEWPORT_BENCHMARK=1 node tests/viewport3d.spec.cjs
```

The ordinary interaction suite still runs. The benchmark additionally draws
144-, 616- and 1,580-member lattices at 1280x720 with labels on/off, checks canvas
pixels, framing, orbit interaction and graphics-resource counts after model
replacement, and records scene rebuild and frame timings. Screenshots and
`desktop-benchmark.json` use the same output directory. Synthetic lattice data
benchmarks rendering only, not structural analysis. The harness uses Chromium's
SwiftShader software renderer; record the reported driver when comparing runs.
Timings are observations, not hardware-independent pass/fail thresholds.
The pre-batching baseline rebuilt the 1,580-member geometry in about 152 ms,
or 520 ms with labels enabled, with roughly 2,600 draw calls. Base frame rendering
now uses two instanced meshes (one unit cylinder shape for members and one unit
sphere shape for nodes) with per-instance transforms/colours/IDs, and the grid
uses one line-segment batch. Picking, node-dragging and drawing snaps resolve
instance IDs back to model IDs. Disposal releases instance buffers and deduplicates
geometry/material/texture disposal. Supports, labels, loads and analytical
overlays remain independent objects; their rebuilding and JSON/payload costs
are not removed by geometry batching or the analytical cache. The benchmark
enforces fewer than 30 unlabelled draw calls and 20 geometries for the lattices,
in addition to visible model pixels and resource-replacement checks.
The post-batching run recorded 18 unlabelled draw calls and seven geometries at
all three sizes. The 1,580-member unlabelled rebuild took about 14 ms (12 ms on
replacement), while labels still brought rebuilds into the hundreds of
milliseconds. SwiftShader frame timings remained variable; these measurements
demonstrate lower allocation/submission costs, not a guaranteed frame-rate gain.

Selection and tool-mode changes now recolour the two base instance buffers and
update interaction settings without rebuilding supports, loads, deformation or
force overlays. The complete remaining payload is compared, so geometry,
work-plane, units, theme, visibility and result changes still rebuild. When local
axes are shown, selection also rebuilds because it changes the displayed axes.
JSON serialization and native payload construction still scale with model size.

Label textures are shared by exact text/colour through a least-recently-used
cache capped at 512 entries and an 8 MiB estimated RGBA texture budget (including
a mipmap allowance). Active sprites pin their entries. Labels beyond the budget
use transient textures that are disposed with their sprites. Hiding ordinary
labels clears unused entries; required diagram values remain independent.
Context loss and page teardown clear retained entries and dispose scene objects;
browser history suspension retains its scene for restoration. The cache bounds
retained resources, not the memory required by all live labels in a large scene.

The interaction harness includes real-canvas cache lifetime/eviction checks,
selection colours, all six force-overlay refreshes, support-anchor preservation,
geometry/theme/visibility/local-axis rebuilds, and context-loss cleanup.
Large-model benchmarks also record selection/tool refresh times and enforce no
scene rebuilds, additional graphics resources or cache-budget overruns for those
display-only updates.

A hardware comparison on 2026-10-09 used the Codex in-app Chromium browser,
WebGL 2 / ANGLE Metal on Apple M4 Max, a 552x853 viewport, the same 144/616/1,580
member lattices and five selection/tool updates per case. Median labelled
selection refreshes changed from 5.8/22.3/76.9 ms to 0.6/0.9/1.3 ms; tool changes
changed from 5.7/24.6/71.7 ms to 0.5/0.8/1.0 ms. Unlabelled refresh times stayed
around 0.4-1.5 ms. Resource counts stayed constant across the new refreshes;
the largest scenes retained 512 label entries with an estimated 6,856,128 bytes.
These are payload-to-scene update observations, not complete native GUI latency,
solver timings, full-rebuild speedups or guaranteed frame rates. The targeted
browser contracts and context-loss check passed on this hardware. The standalone
Playwright interaction suite could not launch here because the macOS sandbox
denied Chromium's Mach bootstrap registration; the recorded hardware comparison
does not substitute for that suite's gesture coverage.

### Additional Regression Coverage

Distributed-load checks cover analytical uniform/triangular beam responses,
partial-span resultants, inclined global loading, orientation-independent
diagrams, interpolated split loads, persistence, and editor creation/undo.
Load-case checks cover independent results, linear superposition, negative/zero
factors, reference-safe renaming/deletion, persistence/migration, default case
assignment, result/diagram switching, deformation, and analyzed snapshots.
Hinge checks cover analytical released beams, pin-jointed frames, mixed rigid
and hinged connections, real mechanisms, unsupported nodal moments, inactive
rotation reporting, split/intersection preservation, persistence, and undo.
Axial-force checks cover tension/compression signs, inclined and reversed members,
point-force jumps, distributed axial loading, pin-jointed frames, common scaling,
combination switching, snapshot preservation, and compact plot-label layout.
Unit checks cover known conversion factors, SI analytical beam responses,
precision-preserving input, grid snapping, all dimensional editors/result columns,
live diagram switching, persistence/migration, undo, and repeated unit changes.
Additional-preset checks cover known mm/N and ft/kip conversion factors and
preservation of model data, analysis identity, result exports, and persistence.
Editing checks cover drag preview/commit/cancel, snapping, collision rejection,
and non-destructive load visibility. Custom support checks cover preset
equivalence, independent restraints, hinged joints, persistence, and undo.
Member-result checks cover extrema, exact-distance queries, one-sided jumps,
click inspection, combination switching, and SI conversion. Recovery checks
cover atomic write failures, untouched project files, multiple windows,
malformed snapshots, recovery dirtiness, cancelled closing, and recent projects.
Local-loading checks cover inclined/vertical/reversed axes, angled triangular
resultants, manual component equivalence, sign-changing ramps, split/node
conversion, SI input, persistence, and unedited angle/intensity precision.
Export checks cover SI/imperial values, combination identity, undefined rotations,
CSV quoting/formula safety, atomic failures, cancellation, stale-model rejection,
retained snapshot exports, report escaping, and native PDF rendering.
File-validation checks cover malformed shapes and values, duplicate keys,
versions 1 through 15, future-version rejection, non-mutating migrations, and
preservation of the active project and source file after a failed open.
Stability checks cover inadequate pins/rollers, custom restraints, translated
coordinates, zero-stiffness and internal sway mechanisms, valid released beams,
uniformly soft materials, nonfinite results in any combination, unrelated solver
errors, and the dense-localization size limit.
Larger-model benchmarks compare a twenty-segment mixed-material/section column
against independently integrated bending/axial formulas. Four-storey, two-bay
frames check global force/moment equilibrium, combination superposition,
triangular beam loads, lateral floor loads and nodal moments, fixed/pinned/mixed
supports, partial end releases, and endpoint reversal. These are numerical
regression benchmarks, not wall-clock performance targets or design certification.
Example checks solve every supplied model/combination, verify a cantilever's
analytical reactions, and cover fresh copies, SI equivalence, menu loading,
unsaved-state handling, and cancellation. Theme checks cover preference restore,
live recoloring, multi-window synchronization, contrast, toolbar icons, compact
inspector scrolling, pending input, and preservation of results/plot inspection.
Self-weight checks cover analytical beam deflection/reactions, per-member
materials/sections, inclined/reversed axes, case omission/factors/renaming,
zero density, splitting, old-file migration, validation, preview precision,
manual-load superposition, repeated analysis without duplication, undo/filtering,
snapshot invalidation, and export metadata.
Model-table checks cover all unit presets, unchanged-value precision, force/moment/
intensity interpretation, custom restraints, assignments/releases, new references,
dependent deletion, invalid drafts, the active numeric editor, cancellation,
self-weight separation, and one-step undo/redo.
Bulk-edit checks cover tree/canvas modifier selection, rectangle intersections,
cancellation, selection synchronization, mixed entity types, preserved properties,
all load quantities, atomic failure, cascading deletion, filtering, history,
selected-load highlighting, and result preservation/invalidation.
Section-library checks cover all entries, strong/weak-axis stiffness, all unit
presets, source metadata validation, legacy custom definitions, save/reopen,
search/family filters, duplicate-name protection, cancellation, one-step import
undo/redo, rename provenance, and custom classification after property edits.
Material-library checks cover reference conversions, mass/weight distinction,
all unit presets, source validation, old-file preservation, safe imports,
search, cancellation, conflicts, undo/redo, and property-edit classification.
Truss checks cover triangle joint equilibrium and virtual-work displacement,
zero shear/moment, inertia independence, reversed endpoints, mixed joints,
joint moments, lumped/mixed self-weight and combinations, split mechanisms,
migration, type validation, inspector/bulk/table edits, generated force units,
load rejection, and undo.
Presentation/report checks cover placement and sign independence, unchanged
solver probes, unit/combination updates, model definition conversions and HTML
escaping, selected sections, embedded light-palette images, inherited diagram
settings, invalid/empty choices, snapshot validation, and cancellation.
Elastic-support/release checks cover parallel axial stiffness, a spring-only
cantilever base, hinged-joint rotational springs, opposing reactions, weak-support
rejection, all 64 planar release patterns, released axial/bending deflection,
split/combination equivalence, isolated-result transport, all unit presets,
legacy migration, atomic editor failures, glyphs, reports, and undo/redo.
Annotation checks cover distinct support/spring geometry, signed moment arrows,
factored loads/self-weight, partial spans, unchanged force diagrams under
visibility changes, collision-free text/symbols, member context, and report choices.

Keep workflow and engineering-scope changes documented here. Track remaining
features and known limitations in [TODO.md](TODO.md), updating it as work lands.
Commit completed, verified changes in coherent groups; keep implementation and
its regression tests together.
