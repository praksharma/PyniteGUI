# Changelog

## Unreleased

- Add **Curved Shell Analysis (Experimental)** workspace (`shell_model.py`,
  `shell_inspection.py`, `official_shell.py`, `shell_workspace.py`,
  `shell_inspection_dialog.py`) and adapt the eighteenth official PyNite
  example (`Examples/Circular Bin with Conical Hopper.py` as
  `official_circular_bin`, 2,610 Quads / 2,646 merged nodes / 54 pinned
  springline supports / `1.4F` hydrostatic load):
  - Supports all six curved PyNite mesh generators (`cylinder`,
    `cylinder_ring`, `frustum`, `annulus`, `annulus_ring`,
    `annulus_transition`) plus composite `bin_hopper`, `MAX_SHELL_ELEMENTS = 6,000`,
    `O(N)` spatial-bucket duplicate-node merging, cached `ke/T/Ke` + `splu`
    factorization, geometry-owned ring supports (`Free`, `Pinned`, `Clamped`,
    `Radial roller`, `Axial roller`), axisymmetric `uniform` / `hydrostatic` /
    `linear_axial` pressure cases, vertical-only (`axis == "Y"`) self-weight,
    signed/zero combinations, strict unrelaxed six-component global equilibrium
    (rejecting asymmetric weak-drilling imbalance), withheld raw `Quad3D`
    transverse shear (`QUAD_SHEAR_LIMITATION`), `.pyniteshell` v1 persistence,
    3D contour + 2D meridional profile plots, modeless `(xi, eta)` natural-coordinate
    probes, formula-safe CSV exports, **Tools > Curved Shell Analysis (Experimental)…**,
    **MeshWorkspace > Analyze curved shell**, **File > Examples > Curved Shells
    (Experimental)** / `ExampleBrowser` integration (`official_circular_bin`,
    `shell_barlow_cylinder`, `shell_annular_plate`), analytical Barlow / Roark /
    frustum benchmarks, and `docs/tutorials/curved-shells-and-circular-bin.md`.

- Fix fine-mesh settlement-only zero-factor combination global equilibrium
  failures (`inclined_supports.py`): compute frame sub-member internal forces
  from deformational local motion (`ElementForces`, eliminating rigid-body
  cancellation noise in global `K @ D`) paired with two-step iterative
  displacement refinement (`refine_displacement`) and tightened per-element
  free-equilibrium / P-Delta convergence bounds without relaxing `equilibrium.py`
  tolerances.

- Fix 51 verified defects across solvers, plates/shear walls, Qt UI/3D viewport,
  MCP automation, and documentation:
  - **Solvers:** signed yield-surface gradient `SignedSteelSection.G` in steel
    pushover (fixing negative-moment failure and unphysical negative axial plastic
    work), float64 axis casting in `iterative_solver`, shift-invert sparse
    stability checks and 2-step inverse-subspace eigen-refinement on `> 600`-DOF
    slender models (`inclined_supports`, `pushover`, `modal`), preserved 2D
    iterative-elastic instability diagnostics, `ComparisonWidget` max-length
    clamping, opposite-sign absolute tie determinism in `station_queries`, and
    sub-tolerance 2D member rejection in `Project.validate()`.
  - **Plates, Mats & Shear Walls:** bump `.pyniteplate` to version 6 while
    restoring strict PR #4 version 5 migration compatibility, align subgrade
    `compression_only` direction and bearing-pressure sign with `+normal` across
    `XY`/`XZ`/`YZ`, reject unmeshed point loads on edge-touching openings and
    opening-enclosed wall stories at validation time, add force-scaled shear-span
    noise floors and attached-edge integration for left-edge coupling beams, clear
    transverse pressures/edge supports and fix lateral labels/CSV columns in
    `shear_wall` mode, add atomic rollback in `PlateLoadsDialog`, allow
    auto-merged load/story controls above 32, support pending plane/mode switches
    with existing point loads, deduplicate `surface_placement` control lines, and
    align `MeshWorkspace` circumferential spinbox max with `1600`.
  - **UI, Results & 3D Viewport:** align all 20 3D Members table headers, fix
    `YZ` rectangular surface positive pressure label (`-X`), fix 2D joint-spring
    geometry preview and live/deformed/peak support for joint-spring-only models,
    protect GNOME Wayland client window controls from `menuBar()` detachment, add
    `WA_DeleteOnClose` on `SpatialDiagramDialog`, restore `camera.up` cleanly
    after Top/Bottom XZ orientation in `viewer.js`/`gizmo.js`, refresh 3D
    inspector surface/released-member results and `GeometryPanel` dropdowns,
    preserve 6-decimal distributed load positions and canonical level elevations,
    prune saved groups on table deletion, clear stale unilateral result tabs, add
    near-zero diagram/colour-map noise floors, prevent float64 ULP probe collapse
    on near-coincident load breaks, draw 3D modal twist ticks on the deformed
    centerline, escape CSV formula prefixes in Modal/Pushover/Slab exports, and
    fix report markers/headers and `reserve_annotation()` initialization.
  - **MCP & Docs:** lock/unlock `ModalWindow` and `PushoverWindow` in MCP mode,
    preserve `iteration_summary`/`active_state_note` alongside inclined supports,
    isolate `analysis_status`/`cancel_analysis` across `load_project()` sessions,
    restore live `analysis_cancel_button` state on MCP exit, update MCP server
    instructions, and fix stale scripts, recipes, snippets, and menu paths across
    `GUIDE.md`, `TODO.md`, `scripts/docs.py`, and authored tutorials.

- Add in-plane shear wall membrane & pier/coupling-beam analysis to the separate
  plate workspace (`analysis_mode="shear_wall"` on `Quad` elements, `.pyniteplate`
  v6): geometry-owned
  wall support segments (`wall_supports`), story diaphragm lines (`wall_stories`),
  distributed story shear and axial loads (`wall_loads`), membrane stress contours
  (`Sx`, `Sy`, `Txy`), in-plane lateral (`u`) and vertical (`v`) displacements,
  natural-coordinate $(\xi, \eta)$ membrane stress probes, story lateral stiffness,
  wall rigidity, automatic pier and coupling-beam identification and force
  summation (`P`, `V`, `M`, `M/(VL)`, `M/(VH)`) in `PlateInspector` with CSV
  export, independent six-component global equilibrium verification, and both
  official PyNite shear wall adaptations (`official_shear_wall_basic` from
  `Examples/Shear Wall - Basic.py` and `official_shear_wall_advanced` from
  `Examples/Shear Wall - Advanced.py`; seventeen of twenty official examples
  adapted).

- Add mat foundation Winkler soil subgrade springs (`subgrade_modulus` $k_s$ in
  force/length³, `compression_only` and `bilateral` modes), concentrated
  transverse point loads and out-of-plane bending moments (`point_loads` with
  automatic interior control-line nodal placement), nodal tributary areas,
  element-average **Soil bearing pressure** contours, bilinear natural-coordinate
  $(\xi, \eta)$ bearing-pressure probes and CSV exports, active/uplift spring
  status, `.pyniteplate` v5 migration, and the official PyNite
  `Mat Foundation.py` adaptation (`official_mat_foundation`, 1,200 Quads,
  1,290 nodes).

- Add ten step-by-step authored tutorials under `docs/tutorials/` (`portal-frame.md`,
  `continuous-beams-and-releases.md`, `supports-settlements-and-springs.md`,
  `trusses-and-mixed-structures.md`, `geometry-transforms-and-connections.md`,
  `spatial-slab-frame.md`, `nonlinear-and-modal.md`,
  `rectangular-plates-and-shear.md`, `surface-meshing-catalog.md`,
  `mcp-recipes.md`) and practical Python/MCP code snippets across `GUIDE.md`,
  `docs/index.md`, `docs/features.md` and `docs/start/first-model.md`.

- Fix nine verified bugs across construction connections (preserving split-member
  group membership), memberless joint-spring post-processing and deformation
  animation, live display-unit synchronization and teardown safety in the
  Vibration Modes and Steel Pushover workspaces, surface/joint-spring identifier
  reservation, transactional 2D member splitting and intersection connection,
  control-line aspect-ratio validation in rectangular plates, disabling plate
  self-weight after plane changes, and bulk custom/inclined restraint editing.

- Assess an actual pinned OpenSees RC backend in isolated native macOS arm64
  processes. Record independent reinforcing-steel cycle checks, concrete
  envelope/history characterization and eight section/nonlinear constant-couple
  member comparisons, including every integration point. Add reproducible
  evidence and failure/timeout tests; retain licensing/platform gates. No engine
  dependency, bundle or application feature is added.

- Start the major RC formulation work with a separate test-only monotonic
  fibre-section envelope and fixed-N moment–curvature solver. Check hand and
  continuous section references, tangents, yielding, refinement, units and bounds.
  Add a dedicated RC research guide and backend-evaluation gates. No cyclic
  concrete, crushing, slab/frame solver, OpenSees dependency or GUI feature.

- Add research-only fixed translational load-pattern continuation with
  work-conjugate displacement q=pᵀu. Reuse the frozen scalar-hinge energy through
  an orthogonal coordinate transformation; return physical loads and histories.
  Verify distributed roof softening, mixed directions, force/energy/tangent
  checks, pattern scaling/sign, units and rejection. No GUI/MCP exposure.

- Independently check the bounded nonlinear portal using direct member-end forces
  and joint balance with a separate numerical root/Jacobian. Publish 23 yielding,
  softening, reversal and increment comparisons with gates/source hashes. Fix
  large-step initial geometry using an elastic predictor without changing trial
  limits or plastic history. General-frame/interaction qualification remains open.

- Add a research-only single-actuator displacement driver for corotational scalar
  hinges. Verify the compressed-cantilever load peak and negative post-yield slope
  against independent imposed-drift statics; distinguish constrained from
  load-control tangent checks. Cover cycles, work, units, rejected histories and
  a numerically continued four-hinge portal. No GUI/general continuation claim.

- Validate the bounded corotational hinge member against independent scalar
  current-chord statics and analytic compliance. Publish 48 yield/unload/reverse,
  tension-change and increment comparisons with explicit gates/source hashes.
  Fix cold combined-load geometry initialization and tighten force convergence
  without relaxing moment gates. Research-only; no general interaction/frame or
  PyNite combined-source qualification.

- Add a separate test-only bounded corotational scalar-hinge frame formulation.
  Derive forces and material/geometric tangent from objective member energy;
  verify independent column convergence/axial force, gravity-loaded portal yield,
  cycles, work, derivatives and invariance. Preserve the coarse-column 4% miss.
  This is distinct from PyNite's interaction law and remains research-only.

- Add a test-only connected planar configured-hinge frame assembly. Validate a
  portal against independent slope-deflection, simultaneous base yielding and
  four-hinge collapse, plus subdivision, cycles, equilibrium, tangent, energy,
  unequal capacities and coordinate/unit invariance. This is first-order scalar
  research; interaction, P-Delta and application integration remain pending.

- Extend the test-only point-hinge propped beam to configurable scalar interfaces
  and nodal forces/couples. Check signed active-set equilibrium, stability,
  transactional history, tangent, energy and unit scaling; detect the two-hinge
  mechanism without a benchmark-specific load bound. Elastic spans, small
  deflections and research-only status remain explicit.

- Add a separate test-only explicit point-hinge propped-beam formulation. Enforce
  signed plastic rotation, equilibrium and moment admissibility with an active-set
  solve; verify reactions, mesh/step independence, unloading/reversal, tangent and
  energy. Pass both ideal-hinge 1% gates while preserving the earlier distributed-
  curvature failures. General frame, interaction and P-Delta qualification remain open.

- Add test-only global propped-beam equilibrium with frozen trial histories,
  Newton/line search, unloading and an independent mechanism-work overload guard.
  Preserve failed 1% mesh-accuracy gates despite closed nodal equilibrium:
  32-segment displacement/support-moment errors remain 4.23/3.79%. Record the
  localization/admissibility gap before member/frame or P-Delta integration.

- Add a test-only planar pure-bending material element with generated plastic
  curvature, moving yield fronts, immutable history and consistent nodal force/
  tangent integration. Verify clipped-moment references, cyclic and nonuniform
  histories, energy balance, section-return parity, derivatives and scaling.
  Global nonlinear member/frame equilibrium and P-Delta remain pending.

- Add a research-only bending-gradient compatibility kernel with located
  prescribed-curvature zones, exact elastic beam stiffness and virtual-work checks.
  Verify zone-location effects on tip translation/rotation, signed/split zones,
  unit scaling and invalid geometry. General nonlinear member/frame integration
  remains pending.

- Add a test-only constant-resultant segment adapter with explicit plastic-zone
  length, section-to-extension/rotation compatibility and correct series elastic
  flexibility. Verify scalar axial/pure-couple cycles, plastic work, energy
  partition, mixed tangent and unchanged history after rejection. General member
  and combined P-Delta/plastic integration remain pending.

- Add a test-only local steel-section return map with signed yield derivatives,
  backward-Euler flow/consistency, algorithmic material tangent and immutable
  committed plastic history. Verify yielding, elastic unloading, reverse yield,
  dissipation/energy, mixed-force optimization, unit scaling and failure handling.
  Publish 33 records and a figure. Preserve and explicitly reject an unresolved
  nonconvex region of the stated interaction law; global material/frame/P-Delta
  qualification and application integration remain pending.

- Correct the bounded elastic P-Delta/pushover prerequisites in a separate
  total-state research solver: physical mean axial action and complete nodal/
  axial equilibrium at every load target, with full block derivatives and line
  search. Restore independent-reference convergence and increment-independent
  endpoints for both preload and axial/lateral ramp. Add derivative, sign/plane,
  units, reversal, stability and rejection checks plus 36 illustrated records.
  Preserve the original negative study. Plastic yielding remains rejected and
  application solver behavior is unchanged.

- Add a reproducible combined P-Delta/plastic prerequisite study, independent
  elastic cantilever fields/energy, mesh/step/sign/plane/origin controls and
  deformed moment checks. Isolate doubled axial geometric force and an incomplete
  changing-axial-load compliance path in PyNite 3.2.1. Publish 62 records and a
  comparison figure; preserve production rejection and the first-order workflow.
  The diagnostic correction is test-only, not a new solver or official adaptation.

- Integrate bounded recovered Qx/Qy in the separate thin-Quad plate workspace:
  explicit eligibility, masked centre contours, centre-only probes, status/fit
  metadata and unit/snapshot-labelled CSV. Add thin-rectangle and free-opening
  examples with reverse/zero combinations and native screenshots. Independently
  verify Navier, actual triangular loads, opening rims and nu=0 cantilevers.
  Preserve raw-shear rejection. Finite edge-beam checks reject coupled recovery;
  main-model UI/CSV/MCP now explains missing shear with explicit null/status
  metadata. General interfaces, corner peaks and arbitrary plates remain open.

- Fix the bounded free-rim shear-recovery gap in a research-only compatible
  moment-potential method. Match cell means, enforce actual affine-pressure
  equilibrium and verified straight-free-edge conditions, and preserve exact
  polynomial derivatives. Refined rim errors decrease to about 3.35/3.14%, meeting
  the unchanged 5% gate. Add manufactured/axis/sign/zero/geometry and full bounded
  benchmark checks plus an illustrated 63-record report. Production integration,
  corner peaks and general interface/source guards remain pending; application
  Quad-shear output is unchanged.

- Add an independent boundary-fitted Kirchhoff energy reference for the plate
  opening: bicubic C1/biquintic C2 Hermite spaces, exact quadrature, natural free
  hole and simply supported outer traces. Verify polynomial/energy identities,
  intact Navier fields, unit scaling, conditioning, balance and two-family mesh
  convergence. Resolve selected opening-shear reference observables without
  relaxing the original condition limit. Publish the reproducible report and
  figure; retain production rejection after measuring about 12% free-rim
  recovery error against the converged reference. Corner peaks remain unverified.

- Extend test-only Quad-shear recovery research to one-sided boundary patches,
  conforming graded grids, openings and material/thickness interfaces. Reject
  mixed/incomplete/ill-conditioned stencils with explicit missing values; retain
  all-combination equilibrium checks. Add independent area-mean shear references,
  signed/axis/refinement regressions, 63 numerical records and an illustrated
  report. Record unresolved opening-reference convergence with unchanged condition
  limits. Production Quad shear remains disabled pending those validation gates.

- Add explicit massless axial springs between existing joints in 2D/3D, with
  entered stiffness and bilateral/tension-only/compression-only action. Support
  spring-only networks and mixed linear/iterative frame/truss models. Add staged
  Tools editing, endpoint ownership, copy/merge/undo, canvas/example zigzags,
  unit-aware extension/force/activity results, CSV/print and typed MCP batches.
  Save planar v35/spatial v42 with empty legacy defaults. Add three hand-check
  examples and illustrated guidance; verify independent networks, oblique 3D
  stiffness, one-way reactivation, neutral mechanisms and lifecycle contracts.
  P-Delta, modal/plastic, surface and spatial frame-release coupling stay gated.

- Add geometry-owned linear pressure profiles to the separate plate workspace:
  staged origin/end controls, remesh/opening/placement ownership, signed combined
  cell-pressure previews, actual/target pressure probes and snapshot-aware CSV.
  Save strict plate v4 files with uniform migration from v1–v3. Independently
  integrate discrete force/moment resultants and verify triangular-load Navier
  convergence in Rect/Quad. Add the official hydrostatic tank wall with pinned
  source nodal/reaction/moment parity, native entry and illustrated guidance.
  Keep Quad shear disabled and retain the transverse-only engineering scope.


- Add a separate native/MCP first-order Steel Pushover workflow with explicit
  material fy and section Zy/Zz/material binding, elastic preload and nodal push,
  bounded step/retry/control limits, physically checked accepted histories,
  signed capacity and end-yield plots, tables and CSV/PNG/SVG/JSON exports.
  Keep partial prefixes explicit and reject stale/cancelled results. Verify
  plastic redistribution, mechanism limits, yield overshoot, interior interaction,
  weak-axis bending, pattern factors and refinement against independent mechanics.
  Add three editable hand-check examples. Save planar v33/spatial v40, with
  legacy elastic defaults. Combined P-Delta/plastic and RC/surface plasticity remain
  pending; the two official second-order pushover examples are not claimed.


- Add a separate native/MCP Vibration Modes workflow for unreleased bilateral
  elastic frames. Use explicit weight combinations/directions/gravity, verified
  consistent mass and finite eigenmodes without artificial inertia. Add frequency,
  period, mode-shape and mass-source tables/plots, snapshot-aware CSV/PNG/SVG/JSON,
  isolated jobs/cancellation, stale-result rejection and the official modal column.
  Verify independent continuum, tip, torsion, orientation and sparse-chain references
  plus pinned upstream frequency/shape parity. Static results remain separate.

- Add Iterative elastic with tension/compression-only axial trusses and one-way
  global support springs, activation/reactivation, independent combinations,
  prescribed motions and configurable load steps/tolerances. Reject convergence,
  stability and equilibrium failures. Add staged editing, snapshot activity and
  iteration histories, unit-aware CSV/print/MCP, inactive-bar rendering and three
  official examples with pinned upstream parity and independent mechanics checks.
  Save planar v31/spatial v38; migrate legacy definitions to bilateral defaults.
  The user lifted the new-solver hold on 2026-10-31; steel pushover was subsequently added as a separate bounded workflow.

- Enable imposed rigid-support movements within existing 2D/3D frame-only P-Delta
  analysis after independent continuum/energy checks. Preserve the same motion
  in every combination, including zero loads and shortening-induced preload;
  retain full geometric updates, free-equation/stability rejection and existing
  entity restrictions. Add a base-motion column example, native worker/undo/unit
  and MCP wire coverage. File formats and the solver-method hold are unchanged.

- Add a test-only Quad transverse-shear feasibility study with independent Navier
  and two-direction cantilever references, separate/coupled solves, refinement,
  all planes and signed/zero combinations. Compare raw shear, own-element moment
  derivatives and a complete neighbouring-centre moment fit; document convergent
  interior recovery and remaining boundary/interface gaps. Quad shear remains
  disabled in application results, exports and MCP; production code is unchanged.

- Add model-level support settlements/rotations and inclined-normal movements to
  existing linear workflows. Keep prescriptions unchanged across every combination,
  including zero loads; preserve zero spring rest positions and reject incompatible
  constraints. Add staged native/table/bulk editing, support copying/conversion,
  reports, explicit-unit MCP metadata, a beam example and independent mechanics/
  worker/wire checks. Save planar v29/spatial v36 with zero-motion legacy migration.
  Nonzero imposed movements remain excluded from P-Delta pending validation.

- Add inclined rollers across 2D/3D linear frames, trusses and supported releases,
  with global tangent angles in 2D and normal azimuth/elevation plus optional
  global restraints in 3D. Use sparse exact constraints, physical member recovery,
  separate rigid/spring reactions and stability/equilibrium rejection. Extend
  staged native editing, oriented symbols/reports, MCP six-DOF reactions, support
  copying and 2D-to-3D conversion. Add planar and spatial examples; save planar
  v27/spatial v34 with strict legacy migration. Existing frame P-Delta supports
  inclined constraints with geometric-stiffness convergence; its global truss,
  surface and release restrictions remain. Settlements, unilateral behaviour
  and plastic connections remain separate tasks. Retain independent beam,
  compliance, release/truss, shared-shell and second-order reference checks;
  the earlier test-only feasibility report remains reproducible separately.
- Add independent nonuniform flat-membrane traction benchmarks for pure in-plane
  bending and mixed normal/shear stress. Verify displacement/stress convergence,
  strain energy, exact load resultants and signed/zero combinations in every
  plane, with a reproducible numerical report and convergence figure. Separate
  continuum spin from nodal drilling; general wall/diaphragm and rotational
  frame–shell interfaces remain unvalidated. No production solver or UI changes.
- Add local DX/DY/DZ spatial frame end releases with recovered member-side motion,
  separate joint results, unstable-release/mechanism rejection and local/whole-model
  equilibrium checks. Add staged inspector/table/bulk/MCP editing, member reports,
  paginated MCP motion metadata and a fixed-guided sliding-beam example. Spatial
  files advance to v32; older files keep connected translations. Extend 2D-to-3D
  conversion to planar axial/shear releases. Linear frame-only; released P-Delta,
  frame/surface coupling and nonlinear connections remain unavailable.
- Extend standalone development packaging to native Windows portable ZIP and
  Linux tar.gz builds, retaining macOS app bundles. Check archive hashes before
  relocated frozen execution, record host/architecture and Linux libc, retain
  corresponding source/notices, and build on all three native Actions runners.
  Public installers, signing and broader platform coverage remain separate gates.
- Add a macOS development app-bundle recipe with locked runtime verification,
  pinned separate build tools, corresponding-source/notices, dependency identity,
  a native icon and symlink-preserving ZIP/checksums. Verify a relocated frozen
  executable through examples, spawned frame/plate workers, offline WebEngine,
  PNG/PDF and authenticated MCP. Add a manual artifact-only Actions workflow;
  signing/notarization remain separate pending gates.
- Fix a reproducible native macOS WebEngine/MCP handover crash in both Qt 6.11
  and 6.12: replace application-wide Python input filtering with filters on the
  editor's known widgets/actions, retaining manual-control and shortcut locks.
  Refresh the bounded set after model edits and remove it on unlock.

- Add local RX/RY/RZ end releases to linear, frame-only spatial analysis, with
  staged inspector/table/bulk/MCP editing, viewport labels and recovered member-
  end bending rotations. Handle oblique unused joint rotations through verified
  coordinate gauges; reject unresisted moments and real connection mechanisms.
  Check every free physical equation and whole-model equilibrium before accepting
  results. Undefined nodal rotation components remain n/a; MCP explains their
  global directional basis. Spatial files advance to v30 with strict migration.
- Add an oblique, rolled, biaxially loaded released-beam example. Permit explicit
  2D-to-3D conversion of rotationally released frames, including Gerber and arch
  examples. Spatial translations, releases at both torsion ends, released P-Delta
  frames and released frame/surface coupling remain rejected.

- Add local bending inspection to the separate plate workspace: click a material
  element or open Inspect Results, choose xi/eta, read signed moments (plus
  corrected Rect shear), inspect the element-centre table and export centre or
  probe CSV with units/axes/combination/snapshot provenance. Link an outline and
  probe marker to the plot; ignore opening holes and pan/zoom gestures. Units
  and combination changes retain selection; engineering edits clear stale data.
- Retain compact per-combination recovery data in the isolated plate worker's
  accepted snapshot, enabling off-centre probes without retaining a solver or
  running analysis again. Quad moments preserve the engine's within-element
  bilinear recovery; Quad shear, general membrane and combined face stresses
  remain unavailable. Plate files and engineering input schemas are unchanged.

- Independently validate solved uniform-traction membrane fields in all planes,
  including signed/zero combinations and refinement. Add coincident beam/slab
  strip pressure/member-load transfer benchmarks against a narrow-strip EI-sum
  reference for three stiffness ratios. Report weak drilling moment residuals
  under refinement while retaining all existing production rejection limits.
- Correct coupled YZ width/height axes for outer-edge supports and local result
  plots/probes: recipe width follows global Z and height follows global Y.
  Share the mapping with frame placement and add non-square/notch regressions.
  File schemas are unchanged; general wall/diaphragm behaviour and Quad shear
  remain unvalidated and no new solver is enabled.

- Extend the separate plate workspace with additional uniform pressure cases,
  named combinations and global -Y self-weight for horizontal XZ plates. Add a
  staged loading editor, solved-combination selector and snapshot-labelled CSV.
  Retain the primary-case Plate baseline and migrate old plate files to v3
  without adding loads. Display-unit edits/undo keep the current result snapshot.
- Check finite plate results and all six global force/moment balances for every
  combination before accepting any snapshot. Keep Quad shear unavailable and
  reject unsupported vertical membrane gravity; no general shell solver is added.

- Preserve Results dock visibility after solving in All tools/Model; hidden
  results stay hidden and open results update in place. The Results workspace
  continues to show them on completion, and View > Results remains available.

- Add a Slabs tab to the main Results dock: local Quad moment/membrane-stress
  centre contours, natural-coordinate probes, axes, unit/combination/snapshot
  identity, CSV and paginated MCP surface-element results. Keep the current
  experimental rectangular coupling and all-combination equilibrium gate.
- Add geometry-owned outer-edge global rigid supports with staged preview,
  presets/custom DOFs, remesh/rename/delete lifecycle, undo, spring-conflict
  rejection, viewport/report display and atomic MCP editing. Spatial files
  advance to version 28; older spatial files migrate with no edge assignments.
- Withhold Quad transverse shear after an independent Navier refinement check
  found PyNite 3.0/3.2 recovery inaccurate. Disable plate-pilot Quad Qx/Qy plots
  and return `shears=None` for that formulation; corrected Rect shear remains.

- Independently benchmark thin plates with a free centred opening using a
  converged Rayleigh–Ritz energy reference, deflection probes, material-patch
  moments and mesh refinement. Add Navier signed moment/shear, manufactured
  polynomial and two-direction strip checks for Rect recovery.
- Correct Rect postprocessing: derive moments/shears from its solved local
  displacement polynomial with isotropic plate constitutive coefficients.
  PyNite 3.0/3.2 raw Rect bending signs and twisting recovery are inconsistent
  with the independently verified convention. Reject non-unit Rect bending
  modifiers because the supported engine ignores them in bending stiffness.
  Geometry previews/recipes remain available; frame and Quad recovery are unchanged.
  This correction is after the immutable RC4 release; development is 1.0.0rc5.dev0.

## 1.0.0rc4 — 2026-10-28

- Restrict PyPI publishing to Brecon release metadata; reject old PyniteGUI tags
  and mismatched versions before downloading assets. Preserve old releases and
  add executable workflow-gate regressions.

- Rename PyniteGUI to **Brecon**, named after a place visited by the author.
  Distribution/command: `brecon`; app, Help/About, reports, MCP, citation and
  documentation use Brecon. Keep `pynitegui` command/imports, existing file formats,
  settings/recovery storage and MCP reference URI compatible. Add a Brecon
  reference URI and vector mountain/frame wordmark. Development version advances
  to 1.0.0rc4; existing releases, tags and repository URLs stay unchanged.

## 1.0.0rc3 — 2026-10-28 (PyniteGUI)

- Avoid a native desktop freeze when analysis finishes before deferred worker
  cleanup has joined. Keep frame/plate controls busy until thread teardown
  completes, without blocking the GUI; cover delayed cleanup in both workspaces.
- Add a repeatable visible installed-wheel desktop smoke script, recording
  native renderer diagnostics, screenshots and workflow checks separately from
  human file-picker, keyboard and printing verification.
- Deploy the generated documentation through GitHub Actions and verify live
  modelling, examples and project-format pages.

- Add optional independent frame/truss shear modulus with derived-G defaults,
  unit-aware native editing, provenance/validation, reports and MCP schema support.
  New project formats 25/26 preserve it; plate/surface recipes remain derived-G only.
- Add both official Space Frame - Nodal Loads examples with their original E/G/nu,
  geometry, IDs and loads. Verify pinned-source parity and an independent stiffness
  assembly; nine of twenty official examples are now available.

- Add a shared native Modelling Tools dock for previewed move/repeat/rotate/mirror,
  planar continuous-beam and multi-bay/storey frame generation, and controlled
  two-node merging. Canvas ghosts, explicit collision/support/load choices,
  atomic undo, stale-preview guards and preserved assignments keep edits reviewable.
- Add governing-station queries in retained envelopes using verified continuous
  solver-segment derivative roots and both jump sides, with snapshot-labelled CSV
  and curve navigation. Document numerical tolerances and unsupported-contract failures.

- Add scope/component/value filters to existing envelope summaries with physical
  thresholds retained across units, snapshot/filter-labelled CSV, cached extrema
  and row-to-member-curve navigation. Reconcile RC2 publication and live/legacy
  Pages deployment records.

- Add editing-only named groups and global-Y levels with native select/isolate,
  optional drawing/node-drag snapping and 3D level work-plane placement. Preserve
  analysis snapshots and keep split/deleted references valid. New saves use
  planar 23/spatial 24 with legacy migration; older applications reject them.

- Fix README image and repository-document URLs for PyPI's standalone description
  rendering; document the now-available PyPI installs with uv and pip.

- Add Prakhar Sharma's name and ORCID to citation metadata, with a separate
  acknowledgement of substantial OpenAI Codex assistance in development.

- Add a manual PyPI Trusted Publishing workflow and owner setup instructions.
  Verify the published GitHub release's exact wheel/source assets and checksums
  against its tag; publish from a separate OIDC/environment job without rebuilding.

## 1.0.0rc2 — 2026-10-27

Published on GitHub and PyPI; incorporates the changes below since rc1.
Stable 1.0 targets the documented elastic frame/truss and restricted frame-only
P-Delta workflows. Surface/plate tools remain experimental; nonlinear/plastic,
modal and reinforced-concrete workflows remain deferred.

- Refresh the README with current result workflows, RC2 installation guidance,
  documentation links, scope limits and current native/3D screenshots.

- Add project-level citation guidance and GitHub citation metadata, with exact
  release/commit guidance, separate PyNite attribution and deferred DOI archiving.

- Main-canvas 2D/3D result controls and exact member station/side inspection in
  the Results dock, synchronized with existing spatial controls and preserving
  draft Properties and retained result windows. Add signed member colour maps
  with shared combination scales, numerical legends, non-colour sign patterns,
  guarded click probes and bounded instanced 3D strokes. Surface stress contours
  and printable map reports remain outside this member-display change.

- Prune the roadmap to seven focused UI/modelling tasks. Remove unrequested
  what-if/spreadsheet/template/tapered/matrix-inspector extras, vague catalog/CAD
  expansion and optional MCP screenshots. Consolidate solver/support and platform
  validation tracking; retain nonlinear goals, official-example blockers and all
  engineering/release gates. Keep completed implementation history in TODO.md.

- Optional All tools/Model/Results command workspaces with focused dock visibility
  and a recoverable collapsed command strip. Preserve draft widgets, selection,
  results and zoom, retain planar view centre on resize, and avoid spatial camera
  requests. Respect MCP locking and reset controls with Restore Default Layout.

- Native static deformation playback for retained 2D/3D member curves and solved
  surface wireframes. Cache paths per combination, update existing artists,
  preserve a dashed reference and fixed limits, and provide pause/reset/fraction,
  display-only timing and amplification controls. Stop hidden/MCP-mode playback
  and export still frames with snapshot/fraction/amplification metadata.

- Dimensioned section chooser sketches for all 15 offline AISC shapes, with
  strong/weak-axis orientation, actual published depth/width/thickness, separate
  HSS nominal/design walls, unit conversion and theme-aware empty states. Keep
  numerical imports unchanged and preserve a source-workbook excerpt for checks.

- Plain static storey drift in retained planar/spatial result windows: explicit
  lower/upper node pairs, global Y heights, X/Z translation differences, signed
  ratios and per-pair governing combinations. Preserve pairs across display-unit
  changes and export atomic snapshot CSV, without rigid-floor or code assumptions.

- Add the official clamped rectangular Quad plate in the existing separate plate
  workspace, with menu/browser discovery, current-unit inputs and preserved frame
  drafts. Verify transverse upstream parity, equilibrium, classical reference and
  persistence. Audit all 20 upstream scripts: seven adapted; thirteen remain
  explicitly blocked by material, unilateral, shell, modal or plastic workflows.

- Optional approximate straight deformation preview for planar/spatial members,
  joining displaced end nodes and skipping span sampling when force diagrams are
  off. Label nodal-only peak/Auto scaling, retain full force-diagram samples and
  preserve numerical results, probes and reports. Keep sampled curves as default.

- Retained 2D/3D combination comparison: solid/dashed member curves on shared
  axes, exact left/right probes, signed governing value by absolute magnitude,
  deterministic ties and snapshot-aware PNG/SVG export. Preserve selections and
  physical probe distance across units/themes without editing or re-solving.

- Matching 3D overlay readability controls for node/member IDs, end values and
  sampled extrema, preserving local rolled axes, ribbons, sampled legends and
  camera/selection behaviour. Add independent boolean-validated 2D/3D print
  label choices initialized from the view and recorded per page. Preserve legacy
  viewport value payloads; add native, projection and real-renderer regressions.

- Independent 2D whole-structure node/member-ID, end-value and sampled-extrema
  visibility, retaining existing load/support controls and numerical results.
  Native plot toolbar PNG/SVG saving adds a visible analysis stamp and embedded
  snapshot/method/combination/units/context, including envelope selections and
  spatial member plots. Preserve live zoom/probes/layout, record only source
  basenames, and write atomically without damaging prior exports.

- Native searchable example browser with category filters, theme-aware geometry
  previews, current-unit loading summaries and explicit-unit reference checks.
  Preview without solving or changing the active model/drafts; open through the
  existing unsaved-work prompt. Add Gerber and three-hinged polygonal-arch models
  with hand-equilibrium/zero-hinge-moment checks, persistence and native menu
  coverage. Preserve the restriction on converting released frames to 3D.

- Official moment-frame, P-Delta column and space-truss examples with original
  IDs/load assumptions, canonical unit conversion and explicit adaptation notes.
  Retain second-order method selection and strict recovery checks; compare the
  frame to a pinned upstream result, refine the column against the tangent
  solution and verify truss forces by independent joint equilibrium. Add unit,
  save/reopen and menu coverage. Record independent-G material input as the
  dependency for the two remaining official space-frame examples.

- Three official PyNite beam adaptations in File > Examples > 2D Frames:
  point loads, uniform load and factored envelope, with pinned upstream source,
  retained MIT notice, documented planar/material differences and a worked
  tutorial. Preserve executable load signs and original section/case/factor
  data; add closed-form response, envelope provenance, save/reopen/unit and
  native menu checks. No new solver method is introduced.

- Illustrated Help, shortcuts, model findings, recent history and slab/P-Delta
  walkthroughs with real desktop/viewport screenshots. Adds a disposable-example
  native capture script and repository-to-site image-link rebasing with docs checks.

- Finding-focused zoom and View > Fit Selection (Shift+F) frame nodes, members,
  load points/spans and whole surfaces in 2D/3D. Preserve model/results and spatial
  viewing direction, reveal referenced load/surface graphics and retain full-model
  Fit. Pending viewport focus is discarded after model/session changes. Adds
  native and real-viewport framing, orientation and resource regressions.
- Recent history refreshes on File-menu opening, marks unavailable files and
  offers explicit remove-unavailable/clear-history actions without deleting files
  or touching unsaved work/recovery. Ignores malformed/duplicate preferences and
  disposes old menu actions during refresh. Corrects stale secondary-roadmap ticks
  for existing numerical tables/bulk assignments and combination envelopes.

- Native Help menu with documentation/F1 and Getting Started links, a searchable
  reference generated from current keyboard shortcuts, About/version/license
  information, source/issue links and copyable support version details. Dialogs
  are reusable and work in both themes. Restores conventional File/Edit/View/
  Tools/Help menu order and adds View > Restore Default Layout for misplaced
  panels/toolbars while preserving engineering work and unapplied Properties
  inputs. Solver expansion is on hold while usability/quality work takes priority.

- Categorized Examples submenus for 2D Frames, 3D Frames, Trusses, Slabs and
  P-Delta, retaining stable example identifiers. Adds a three-storey steel frame
  with three coupled elastic concrete slabs, Dead/Live pressures and independent
  load-path/reaction checks, plus a segmented P-Delta column demonstrating
  gravity-induced lateral amplification. Both open ready to analyze, preserve
  display units, save normally and prompt before replacing unsaved work.

- Saved, undoable Linear elastic/P-Delta elastic selection for 2D/3D frame-only
  analysis, shared by native/manual/live/MCP workflows. Solves combinations
  independently, checks actual effective stiffness against instability and labels
  snapshots, diagrams, CSV and printable results with the solved method. Planar
  format 21/spatial 22 retain the choice; older files remain linear. Adds analytical
  compression/tension, mesh refinement, biaxial bending, support-spring, release,
  buckling-rejection and worker/MCP regressions. P-Delta omits the inapplicable
  undeformed moment-balance check while retaining strict force residuals. This
  keeps materials elastic; steel pushover and reinforced-concrete plasticity
  remain explicitly separate pending work.

- Focused test groups and a standard-library runner: smoke/UI/model/engineering/
  surface/MCP/lifecycle/docs/release/tooling selection, dotted test selectors,
  deduplication and strict class ownership. Full Python, viewport and strict docs
  checks remain explicit; ordinary UI changes can use focused verification.

- Surface-aware MCP batches edit all recipe generators, pressure maps and the
  coupled-analysis opt-in with deferred assignment validation, production
  interface/conformity checks and one-step undo. Invalid candidates retain results
  and model history. Adds two-storey/two-slab load-path, combination, refinement,
  self-weight and official-client regressions.
- Main 3D box selection includes whole surface recipes: enclosed/crossing faces,
  empty openings, additive selection and cancellation, synchronized with the tree.

- Opt-in experimental rectangular Quad slab/frame analysis: coincident six-DOF
  solver nodes, physical-member subdivision, explicit conformity/overlap and
  connectivity checks, pressure cases/combinations, slab self-weight and global
  equilibrium. Rejects results if any combination fails independent balance,
  including lateral moment imbalance from the engine's drilling approximation.
  Adds pressure controls, deformed meshes, generated-node results,
  report context and a coupled example. Spatial format 20 migrates older files
  with coupling disabled. Curved/Rect main-model analysis, stress contours and
  surface edge-support editors remain pending.
- Terminal Ctrl+C now requests normal Qt shutdown instead of repeatedly raising
  KeyboardInterrupt inside timer callbacks. Preserves save/cancel prompts,
  open modal editors and existing analysis/server cleanup.
- Searchable Zensical documentation site with the project logo/screenshots,
  light/dark appearance, first-model tutorial and complete feature index. Builds
  topic pages from the maintained GUIDE and project records; includes strict
  link/anchor checks, an optional docs-only dependency group and GitHub Pages CI.
- Easier slab placement: fit rectangles to selected frame corners/perimeters or
  detected complete horizontal levels, with frame-context preview and fitting
  undo. New rectangles default to a valid selection or the highest level;
  existing surfaces move only on explicit fit. This is geometric alignment,
  not shared-node connectivity or coupled analysis.
- Spatial project version 19 owns surface-mesh recipes alongside frames. Adds
  native insertion/editing, main Three.js rendering/face picking, visibility,
  fitting, tree/inspector selection and deletion with undo, persistence and
  autosave/recovery. Surface nodes remain independent from frame joints.
  Manual/live/MCP/direct analysis is guarded against silently ignoring surfaces;
  MCP reads retain recipes; explicit opt-in gates experimental coupled analysis.
- Main toolbar groups use icons with tooltips and vertical separators, without
  repeated File/View/Edit/Loads/Analysis/Results labels; the menu bar is unchanged.
- PyNite surface-mesh catalog: Rectangle, Annulus, Annular Ring, Annular Transition
  Ring, Cylinder, Cylinder Ring and Conical Frustum. Exposes applicable families,
  controls/openings, placement, counts, material/modifiers and numbering; provides
  bounded validation, offline Three.js preview, recipe persistence/undo and neutral
  connectivity export. Curved/annular analysis is not yet enabled.
- Rectangular plate analysis now accepts Quad/Rect families, openings, control
  lines and origin/options from the mesh catalog; old plate files migrate to the
  new schema. Retains pressure/support ownership and net-area equilibrium checks.
- Experimental separate rectangular DKMQ transverse-plate workspace under Tools:
  PyNite mesh preview, geometry-owned pressure/edge supports, unit-aware input,
  separate plate files, undo/redo and cancellable analysis. Includes displacement
  and centre moment/shear contours, nodal CSV and Navier refinement regressions.
  This is not general membrane/shell or mixed frame/surface modelling; see GUIDE.md.

## 1.0.0rc1 - Release Candidate

First release candidate for the frame-focused desktop application, published as
a GitHub prerelease. Promote to 1.0.0 only after the release checklist is completed.

- Qt desktop editing for 2D/3D elastic frames and bilateral axial-only trusses.
- Materials/sections and starter libraries, support restraints/springs, 2D end
  releases, angled/point/distributed loads, self-weight, cases and combinations.
- Undo/redo, model tables, split/connect workflows, autosave/recovery and examples.
- Four unit presets, light/dark themes, cancellable analysis and snapshot-aware results.
- Member and whole-frame diagrams, envelopes, inspection, CSV and printable reports.
- Offline Three.js 3D viewport, orientation gizmo, explicit work-plane drawing
  and node dragging, batched base geometry and bounded analytical sampling.
- Optional localhost MCP server: schema discovery, permission-controlled atomic
  edits, session/revision guards, analysis status/cancellation and exclusive MCP mode.
- Release metadata, version reporting, distribution checks and installed-package smoke tests.
- MCP input filtering is installed only during exclusive control mode, avoiding
  inactive per-window global event-filter overhead during normal editing/testing.

### Scope and Limitations

Linear elastic frame/truss statics only. General 3D frame end releases, inclined
supports, unilateral elements/springs, P-Delta, modal/pushover analysis and plate,
mesh, wall/foundation workflows are not exposed. MCP viewport capture is pending.
Libraries are starter/reference data, not comprehensive design-code catalogs.
No structural design-code checks or certification are implied; independently
verify models, units, stability and engineering results before relying on them.

Python 3.12+ and compatible Qt/scientific dependencies are required. Wheels are
Python packages, not standalone installers. NVIDIA/Wayland graphics may require
the documented hardware profile or software rendering. The current release
validation record and platform gaps are maintained in RELEASE.md.
