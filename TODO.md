# Brecon Roadmap

- [x] Rename the app/distribution/command to Brecon, with a place-inspired
  wordmark, current docs/citation/MCP identity, legacy command/import compatibility
  and unchanged project, preferences and recovery identifiers. Preserve existing
  release tags/assets and repository URLs. Brecon publishing needs its own PyPI
  project/publisher setup; the previous-name distribution is not renamed in place.
- [x] Owner: configure Brecon's pending PyPI publisher before its first release
  (`brecon`, `praksharma/PyniteGUI`, `publish.yml`, environment `pypi`). Preserve
  the existing PyniteGUI publisher; owner confirmed setup on 2026-10-28. This
  does not publish a renamed package.
- [x] Restrict the publishing workflow to Brecon metadata and reject pre-rename
  RC2/RC3 tags before downloading/uploading distributions. Exercise the real
  metadata gate against accepted Brecon and rejected old/mismatched tags.
- [x] Prepare the first Brecon release, 1.0.0rc4: full locked/installed suites,
  final base/MCP and uv-tool installs, viewport/docs checks, audited artifacts
  and release notes. Retain old PyniteGUI releases and the stable-platform gates.
- [x] Publish Brecon 1.0.0rc4 on GitHub and PyPI through Trusted Publishing after
  the owner's environment approval. Verify registry artifact hashes and a fresh
  public-PyPI installation; preserve existing PyniteGUI releases (2026-10-28).

Current scope: a 2D/3D frame, axial-only truss and joint-spring editor with SI/imperial input and display, per-member materials and
sections, custom global support restraints, global/member-local angled forces, distributed loads,
and named load cases/combinations. This list tracks remaining work;
items are not promises of a particular release date.

See the [focused UI/modelling backlog](TODO_SECONDARY.md) for eight completed
canvas, organization, result-query and previewed modelling improvements. This file owns engineering work, completed records and
release gates. Scope was pruned 2026-10-27: duplicate umbrella/release/solver ticks
and unrequested speculative extras were removed, without dropping validation
requirements or the official-example dependency audit.

## PyNite Capability Coverage

Audited 2026-10-16 against our application adapters, schemas and documented
workflows, plus the locked **PyniteFEA 3.0.0** source. The
[upstream capability list](https://github.com/JWock82/Pynite#current-capabilities)
describes the engine, not features automatically available in this GUI.
**Done** means usable in the stated application workflow; **Partial** identifies
the exact missing part. Summary: **15 done, 3 partial, 0 pending**. P-Delta coverage rechecked 2026-10-26;
spatial translational/rotational-release scope rechecked 2026-10-29; unilateral scope rechecked 2026-10-31; joint springs checked 2026-11-01.

| Engine capability | GUI status | Coverage or remaining task |
| --- | --- | --- |
| Elastic 3D statics | Done | Linear spatial-frame and axial-only truss analysis, six DOFs, rolled frame members, materials/sections and validated results. Local translational/rotational frame end releases and member-side motion are validated for linear frame-only models. |
| Frame P-Delta | Done | Saved linear/P-Delta choice for 2D/3D frame-only models; independent combination solves, actual phase feedback, effective-stiffness rejection, method-labelled snapshots/reports/MCP and analytical compression/tension/refinement benchmarks. No coupled slabs, trusses, released translations or spatial rotational releases. |
| Frame modal analysis | Done | Separate native/MCP modal workspace; explicit combination/direction/gravity, physical consistent mass, frequencies/periods, normalized 2D/3D mode plots/tables, mass sources and stamped CSV/PNG/SVG/JSON. Unreleased bilateral frames only; no surfaces/trusses/imposed motions or geometric preload. Independent sparse/dense mechanics and pinned official checks. |
| Steel-frame pushover | Done | Separate native/MCP first-order steel I-section workflow: explicit fy/Zy/Zz/material binding, elastic preload and nodal push, control stop, checked accepted-step histories, capacity/end-yield plots, exports and independent redistribution/mechanism/refinement benchmarks. Partial histories explicit; no P-Delta/plastic, RC or nonlinear shells. |
| Member point/distributed and nodal loading | Done | Nodal/member forces and moments, uniform/linear-varying distributed forces and partial spans in 2D/3D. Distributed member moments are excluded. |
| Cases and factored combinations | Done | Named cases, combination editing, selected-combination results and visible factored loads in 2D/3D. |
| Member shear, moment and deflection output | Done | Member detail curves in 2D/3D; spatial biaxial shear/bending, torsion and deformation; whole-frame force/moment overlays. |
| Physical-member internal joints | Partial | Explicit split/connect workflows in 2D/3D; experimental coupled slabs add solver-only subdivision at conforming shell nodes. General implicit user-frame intersections remain excluded. |
| Unilateral member behaviour | Done | Iterative elastic tension/compression-only axial trusses in 2D/3D, activation/reactivation, independent combinations/load steps, neutral-contact stability and active-state/iteration results. Frame members remain bilateral; surfaces and spatial frame releases are excluded. |
| Node-to-node spring elements | Done | Explicit massless axial links between existing joints in 2D/3D, entered force/length stiffness and bilateral/tension-only/compression-only action. Native staged editing, ownership/copy/undo, spring-only networks, results/CSV/reports/MCP and independent mechanics. Linear/iterative only; no modal/plastic/P-Delta/surface or spatial frame-release coupling. |
| Bilateral/unilateral support springs | Done | Bilateral global springs plus positive/negative-displacement-only action with Iterative elastic, per-combination activation and physical reaction recovery. Ground support laws remain distinct from joint-to-joint axial links. |
| DKMQ quadrilaterals | Partial | Plate-only bending, mat foundation and in-plane shear-wall tool, standalone axisymmetric curved-shell workspace (`cylinder`, `cylinder_ring`, `frustum`, `annulus`, `annulus_ring`, `annulus_transition`, composite `bin_hopper`, hydrostatic/linear-axial pressures, vertical self-weight, ring supports, 3D/meridional plots, probes, strict 6-component equilibrium and Circular Bin/Barlow/Roark/frustum benchmarks), plus opt-in rectangular Quad/frame coupling with pressure cases, self-weight, shared joints, conformity checks, nodal results/deformation and equilibrium. Local moment/membrane-stress contours, probes and edge supports are implemented. Guarded standalone recovered centre shear is implemented; coupled transverse shear, asymmetric curved-shell drilling, combined shell face stresses and general frame–shell interfaces remain pending. |
| Polynomial rectangles | Partial | Quad/Rect choice for rectangular plate bending (including openings) with centre-coordinate recovery, deflection comparison and equilibrium regressions. General membrane/shell workflows and additional formulation-specific benchmarks remain pending. |
| Shape/opening meshing | Done | All seven concrete PyNite generators with shape-specific/common options, bounded checks, control lines/openings, offline 3D geometry preview, recipes/undo and connectivity export. Non-rectangular Quad meshes transfer directly into the standalone axisymmetric curved-shell workspace; main-model curved-shell coupling and asymmetric curved-shell drilling remain pending. |
| Support reactions | Done | Unit-aware reactions, exports and six spatial components, including bilateral springs and model-level imposed support motions in linear analysis and supported frame-only P-Delta. |
| Geometry/load/deformation rendering | Done | Frame/truss loads, supports and deformed shapes; plate-only contours, seven mesh previews, plus experimental coupled rectangular slab pressures and deformed meshes. |
| Shear walls and mats | Done | Mat foundations on compression-only/bilateral Winkler soil springs with openings, concentrated point forces/moments, bearing-pressure contours/probes/CSV and the official Mat Foundation example, plus in-plane shear wall analysis mode (`Quad` membrane elements), wall supports, story diaphragms, shear/axial story loads, membrane stress contours/probes (`Sx/Sy/Txy`), story lateral stiffness, wall rigidity, automatic pier & coupling-beam force summation (`P, V, M, M/(VL), M/(VH)`) + CSV export and both official Shear Wall examples (`Basic` and `Advanced`). |
| Model/result PDF output | Done | Native printable model definitions/results with save-to-PDF; 2D diagrams and numerical envelopes; 3D six-component diagrams with selectable orthographic views and numerical envelopes. |

### Analysis Method Checklist

Implementation status checked 2026-10-31. Tick a method only when its stated GUI
workflow has validated inputs, usable results and regression coverage; an API
existing in PyNite alone does not count. Keep this checklist and the capability
table above in sync as methods are implemented.

**Current priority:** the user lifted the new-solver hold on 2026-10-31. Unilateral, modal, first-order steel pushover and joint-spring workflows are implemented within their recorded limits. Continue the remaining surface and combined P-Delta/plastic milestones with their explicit engineering gates.

- [x] **Linear elastic** (`analyze_linear`): 2D/3D frames, bilateral axial-only
  trusses and opt-in rectangular Quad slab/frame coupling; reactions,
  displacements, member results, combinations and exports.
- [x] **P-Delta elastic** (`analyze_PDelta`): saved, undoable method selection
  across manual/live/MCP frame analysis; independent combination solves, actual
  progress phases, effective-stiffness checks and method-labelled snapshots/
  exports. Analytical compression/tension, refinement and instability regressions
  plus a public example. Frame-only; no slabs, trusses or released translations.
- [x] **Iterative elastic (unilateral):** persisted tension/compression-only axial
  bars and one-way global ground springs; staged native/table/bulk controls,
  iteration/load-step/tolerance settings, independent combination solves with
  activation and reactivation, snapshot activity/history, CSV and paginated MCP.
  Independent exhaustive active-set, spring sign, load reversal, prescribed-motion,
  neutral-mechanism and pinned official-example checks. Frame-only, no surfaces or
  spatial frame releases. Materials remain elastic. Unresolved neutral mechanisms
  above 600 free coordinates are rejected, never assumed stable.
- [x] **Steel plastic pushover** (`analyze_pushover`): first-order steel I-section
  profiles, elastic preload, full signed nodal push patterns, bounded increments/
  retries and displacement stop. Separate native/MCP jobs, checked accepted
  histories, capacity/end-yield plots, table/image/archive exports and explicit
  partial termination. Independent redistribution, mechanism, interior interaction,
  weak-axis and increment-refinement checks. No RC, surfaces or end releases.
- [x] Audit the combined P-Delta/plastic elastic prerequisite on the locked 3.0
  API and newer 3.2.1 API. Add independent closed-form/state-transfer and Hermite
  energy checks, mesh/step/sign/plane/origin controls, deformed moment balance and
  a reproducible 62-record report/figure. Isolate doubled axial geometric force
  and the changing-axial-load compliance path defect. Preserve explicit first-order
  production calls; the diagnostic correction is never used by the application.
- [x] Correct the bounded elastic prerequisites in a separate total-state prototype:
  physical mean axial force, full nodal/axial residuals, consistent block Jacobian,
  scaled solves and line search. Both preload and ramp converge to independent
  continuum/Hermite references; 1/20/100/400 increments give the same endpoint.
  Verify derivatives, rotations, tensile/compressive/zero loads, planes/origins,
  units, elastic reversal, stability and fail-closed yield/nonconvergence. Preserve
  the frozen negative report and publish 36 corrected records with explicit
  elastic-only readiness. No production or installed-engine code is changed.
- [x] Implement a bounded local section return-map prototype for the stated steel
  polynomial: signed derivatives, backward-Euler flow/consistency, exact algorithmic
  tangent, immutable committed plastic strain and nonnegative dissipation. Verify
  scalar yield/unload/reverse cycles, energy balance, 24 mixed sign branches,
  independent multistart optimization, derivative/unit checks and rejected states.
  Publish 33 records and an explicit nonconvex-domain counterexample. Reject
  unresolved/nonpositive surface curvature; local checks are not global or frame
  qualification and do not change the application or frozen prior evidence.
- [x] Validate bounded constant-resultant segment compatibility with an explicit
  plastic-zone length: C/L elastic flexibility, zone/remainder deformation and
  energy partition, extension/rotation plastic history and work-conjugate length
  scaling. Check axial and pure-couple yield/unload/reverse references for four
  zone lengths, mixed material tangent and uncommitted rejection. Research-only;
  no general member, bending-gradient, hinge-location or frame qualification.
- [x] Validate bounded planar bending-gradient compatibility: linear internal
  moment basis, chord-relative basic rotations, elastic flexibility/nodal stiffness,
  located piecewise-constant prescribed plastic curvature, independent cantilever
  translation/rotation and virtual work. Check signed/multiple zones, splitting,
  units and invalid geometry. This is kinematic verification, not generated
  plastic flow, a nonlinear member or combined frame qualification.
- [x] Implement a bounded planar pure-bending material element for imposed nodal
  motion: generated plastic-curvature history, exact trial-yield-front splitting,
  consistent internal nodal forces/tangent, stored energy and dissipation. Verify
  independent clipped integration, uniform cycles, pointwise section-return parity,
  nonuniform energy balance, derivatives, rigid modes and scaling. No global/member
  boundary-value solve, axial/biaxial interaction or P-Delta/frame qualification.
- [x] Add bounded global propped-beam equilibrium assembly with frozen trial
  histories, Newton/line search, supported-tangent checks, reactions, unloading
  and independent mechanism-work overload rejection. Verify elastic references,
  global balance, load increments and transactional history. Record failed 1%
  mesh gates: at 32 segments displacement/moment errors remain 4.23/3.79%.
  Numerical convergence is not member qualification; production_ready stays false.
- [x] Validate a separate explicit base point-hinge formulation against the ideal
  propped-beam reference: signed active-set plastic rotation, equilibrium, moment
  admissibility, supported tangent, unloading/reversal, energy and mechanism
  rejection. Both 1% gates pass across 2–32 segments and 1/20 load increments.
  Preserve the distributed-curvature misses as a different localization model.
  Research-only central-load scalar bending; no axial/biaxial or P-Delta exposure.
- [x] Extend the research propped beam to one–four configured scalar hinge
  interfaces and arbitrary nodal transverse forces/couples. Enumerate signed
  active sets, preserve frozen history, and detect the base/midspan mechanism
  through supported equilibrium/stability without a benchmark load bound.
  Verify side conventions, unit scaling, tangent, energy and mesh/step references.
  Elastic spans have no implicit capacity; general frames/P-Delta remain pending.
- [x] Assemble a separate first-order planar configured-hinge frame prototype:
  transformed axial/flexural stiffness, joint equilibrium and simultaneous signed
  hinge flow. Validate a connected portal against independent slope-deflection,
  two stable active base hinges and four-hinge collapse; check subdivision,
  unload/reverse cycles, energy, tangent, unequal capacities and coordinate/units
  invariance. Explicit interfaces only; no interaction/P-Delta/GUI integration.
- [x] Add a separate bounded corotational scalar-hinge frame study: objective
  axial/chord-relative bending energy, analytic material/geometric derivatives,
  dead-load Newton/active-set equilibrium and immutable history. Verify continuum
  column mesh convergence and physical axial force, gravity-loaded portal yield,
  unload/reverse work, condensed tangent, refinement, units and coordinate changes.
  Preserve coarse-column misses and distinguish this law from PyNite source parity.
  No interaction, general stability/limit-point or production qualification.
- [x] Independently validate the bounded corotational scalar-hinge member using
  current-chord force/moment balance and closed-form compliance after eliminating
  the free-end moment. Publish 48 tension-stabilized cantilever comparisons for
  yield, unload/reverse, axial-load changes and load increments with source hashes.
  Fix cold combined-load initialization using geometry-only elastic trial seeding;
  tighten equilibrium to retain the original moment comparison gate. No general
  nonlinear portal, continuum plastic-beam, interaction or source-parity claim.
- [x] Add bounded single-actuator displacement continuation to the corotational
  scalar-hinge study. Recover actuator force and condensed slope, distinguish
  constrained stability from load-control tangent positivity, and verify a
  compressed cantilever's peak/softening against independent imposed-drift statics.
  Check cycles, energy, frozen-history derivatives, units, rejected histories and
  a four-hinge portal's numerical balance. No general arc-length/snap-back,
  general nonlinear-frame oracle, interaction or application qualification.
- [x] Independently check the bounded nonlinear three-member portal using direct
  current-chord member-end forces, roof joint balance and a finite-difference root
  solver, without importing the energy/frame implementation. Publish 23 comparisons
  for yielding, softening, reverse cycles, increments and cold/staged large steps.
  Add an elastic geometry-only predictor for imposed steps whose initial beam
  stretch violates trial bounds. Preserve limits/history and prior frozen reports.
  This validates one scalar-hinge portal law, not general interaction/source parity.
- [x] Extend the research displacement driver to fixed work-conjugate translational
  load patterns: loads=preload+factor*p, q=pᵀu. Use an orthogonal coordinate change
  without changing the frozen energy law; return physical loads/motion/history.
  Check single-actuator parity, distributed roof softening, mixed directions,
  force-control parity, virtual work, cycles, tangent, scaling/sign, units and
  history rejection. No independent control-DOF/load-pattern pair or GUI exposure.
- [ ] Extend and independently validate combined P-Delta/plastic response before
  adapting the two official pushover scripts (`P_Delta=True` in the pinned source).
  The elastic correction and local section map remain separate research stages.
  Qualify distributed-curvature localization separately from the passing bounded
  point-hinge reference, and resolve global constitutive/branch selection for the
  nonconvex interaction law;
  do not silently convexify it and claim unchanged source parity. Validate member/
  general hinge/member compatibility, broader geometric/material frame qualification and loading paths,
  axial/biaxial interaction, interior yielding, stability/limit points, accepted
  histories and general-frame/source parity. Do not apply the elastic correction
  to yielded members or count either official combined example as implemented.
- [x] **Modal analysis:** explicit mass-source combination, global load-to-mass
  direction and gravity; separate native mode workspace, frequencies/periods,
  normalized shapes and mass-source tables, image/table/archive exports and
  revision-aware MCP jobs/cancellation/pagination. Verified physical mass without
  artificial inertia, sparse/dense eigen-equations and orthogonality, analytical
  tip/continuum/torsion/spring-chain checks and the official modal column.
  Unreleased bilateral frames only. This is not earthquake-response analysis.


Separate solver/formulation work:

- [ ] **Reinforced-concrete nonlinear frames/slabs:** evaluate a separate validated
  formulation/solver for cracking, reinforcement and plasticity. The locked
  PyNite steel pushover and elastic concrete presets do not supply RC plasticity.

### Reinforced-Concrete Milestones

- [x] Establish a test-only monotonic RC fibre-section envelope: ascending
  compression parabola, zero concrete tension, bilinear reinforcement envelope,
  strain compatibility, N/M resultants/tangent and fixed-N moment–curvature solve.
  Verify hand and independently integrated references, derivatives, signs,
  refinement, units/origin and fail-closed strain/axial-load bounds. Document
  OpenSees as a candidate, not an installed/validated backend. No cyclic law,
  crushing, crack evolution, member/frame/slab or production qualification.
- [x] Assess pinned OpenSeesPy/openseespymac 3.8.0.0 on native macOS arm64 in
  isolated processes. Verify independent steel cycles, concrete envelope/history
  characterization and eight N=0 section/constant-couple member cases with actual
  FE models and all integration-point forces. Publish source-hashed evidence and
  package licence-notice hashes. No full concrete cyclic oracle, general RC frame,
  other-platform, distribution approval or application dependency is claimed.
- [ ] Evaluate a pinned external RC backend on supported platforms: packaging,
  distribution/licensing, isolated solver sessions and material-cycle parity.
- [ ] Define physical reinforcement/confinement geometry and validate cyclic
  sections and nonlinear members/frames before UI/MCP/persistence integration.
- [ ] Independently qualify RC slab membrane/bending, cracking and reinforcement
  layers; do not infer slab behaviour from a beam fibre section.

### Joint-Spring Milestone

- [x] Add explicit planar/spatial joint-to-joint axial spring entities, entered
  stiffness and bilateral/tension-only/compression-only modes. Support massless
  spring-only networks and mixed frame/truss links; guard other solver scopes.
- [x] Add staged Tools > Joint Springs editing, one-step undo, independent units,
  endpoint ownership/deletion/conversion, repeat/transform/merge validation and
  geometry previews. Parallel links are explicit and additive; crossings do not
  connect. Add decorative native/browser zigzags and inactive state styling.
- [x] Add signed extension/force/activity results, CSV/print/MCP, strict planar
  v35/spatial v42 persistence with empty legacy defaults, and three hand-check
  examples. Validate series/parallel laws, full oblique 3D congruence, imposed
  motion, opposite one-way action, reactivation against independent exhaustive
  contact sets, mechanisms, result units and native/wire lifecycle.

### Implementation Gates

- Keep the existing linear-static workflow intact. P-Delta, unilateral and
  pushover results need their own analysis identity and per-combination solves;
  do not use linear superposition for nonlinear results.
- Modal mass must be defined explicitly, not inferred by treating weight density
  as mass density. Do not imply dynamic time-history or response-spectrum support.
- Physical-member handling must preserve user member IDs, load stations,
  assignments and releases while exposing actual solver segmentation. A crossing
  must not silently become a joint; coordinate with the split/connect tasks below.
- Plates, meshes, shear walls and mats are separate validated milestones, not
  extensions of the line-member renderer alone. Nonlinear steel modelling needs
  verified material/section assumptions, not a generic plastic-design claim.

This section owns engine-capability coverage. Existing 3D editing/report tasks
below and the secondary interface wishlist retain their more specific scope.

## Official PyNite Example Adaptations

Requested 2026-10-26. Track the 20 scripts currently listed in the
[official PyNite Examples directory](https://github.com/JWock82/Pynite/tree/main/Examples).
Unchecked items are pending adaptations, including cases where a similar GUI example
already exists. Audit each script against the locked engine and current GUI
before implementation; an upstream example does not establish GUI support.

For each completed adaptation: provide an editable **File > Examples** entry in
the appropriate category, record the upstream source commit/link and applicable
license notices, preserve units/loading/analysis assumptions, document expected
results, and add focused numerical and save/reopen checks. Reuse or update an
existing matching example rather than adding duplicates. Record any deliberate
differences from upstream. New solver work is authorized; apply the analysis-method gates above.

**Frames and existing analysis methods — first adaptation candidates:**

- [x] [Simple Beam - Point Load.py](https://github.com/JWock82/Pynite/blob/main/Examples/Simple%20Beam%20-%20Point%20Load.py)
- [x] [Simple Beam - Uniform Load.py](https://github.com/JWock82/Pynite/blob/main/Examples/Simple%20Beam%20-%20Uniform%20Load.py)
- [x] [Simple Beam - Factored Envelope.py](https://github.com/JWock82/Pynite/blob/main/Examples/Simple%20Beam%20-%20Factored%20Envelope.py)

  First batch completed 2026-10-27 from upstream revision
  `e3a0bbd912b6cf13140f01ca0ed3a2ee55069f45`: three editable 2D Frames menu
  entries, original span/properties/cases/factors/load signs, planar adaptation
  notes and MIT notice. Closed-form beam responses, governing envelopes, fresh
  instances, all-unit persistence and native menu loading are covered. See
  [Examples and Appearance](GUIDE.md#examples-and-appearance) for expected values.

- [x] [Moment Frame - Lateral Load.py](https://github.com/JWock82/Pynite/blob/main/Examples/Moment%20Frame%20-%20Lateral%20Load.py)
- [x] [Space Frame - Nodal Loads 1.py](https://github.com/JWock82/Pynite/blob/main/Examples/Space%20Frame%20-%20Nodal%20Loads%201.py)
- [x] [Space Frame - Nodal Loads 2.py](https://github.com/JWock82/Pynite/blob/main/Examples/Space%20Frame%20-%20Nodal%20Loads%202.py)
- [x] [Space Truss - Nodal Load.py](https://github.com/JWock82/Pynite/blob/main/Examples/Space%20Truss%20-%20Nodal%20Load.py)
- [x] [P-Delta Analysis.py](https://github.com/JWock82/Pynite/blob/main/Examples/P-Delta%20Analysis.py)

  Second batch completed 2026-10-27 at the same pinned revision: preserve the
  moment frame's P-Delta method, original IDs/cases/local weights and uplift;
  convert the official column from ft/kip with five explicit segments; convert
  the space truss from m/kN to bilateral axial bars with original EA and IDs.
  Document planar/G, physical-member and released-frame differences. Verify
  pinned upstream frame parity/load resultants, analytical column response and
  refinement, independent truss joint equilibrium, persistence and menu loading.

- [x] Add optional independent shear-modulus material input and the two official
  Space Frame examples. Preserve E = 30000 ksi, G = 10000 ksi and nu = 0.3,
  original IDs/geometry/sections/supports/loads and Combo 1. Default materials
  still derive G; explicit positive finite values are custom frame/truss inputs.
  Include native editing, units/reports/MCP, legacy migration, formats 25/26,
  pinned-source result fixtures, independent 3D stiffness benchmarks, torsion
  sensitivity, save/reopen and categorized native opening. Surface/plate recipe
  materials reject independent G because their formulations derive it internally.

**Springs and unilateral members — completed 2026-10-31:**

- [x] [Beam on Elastic Foundation.py](https://github.com/JWock82/Pynite/blob/main/Examples/Beam%20on%20Elastic%20Foundation.py)
- [x] [Braced Frame - Spring Supported.py](https://github.com/JWock82/Pynite/blob/main/Examples/Braced%20Frame%20-%20Spring%20Supported.py)
- [x] [Braced Frame - Tension Only.py](https://github.com/JWock82/Pynite/blob/main/Examples/Braced%20Frame%20-%20Tension%20Only.py)

**Plates, shells, walls and foundations — gate on validated surface workflows:**

- [x] [Rectangular Plate Bending - Qauds.py](https://github.com/JWock82/Pynite/blob/main/Examples/Rectangular%20Plate%20Bending%20-%20Qauds.py) (upstream filename spelling)
- [x] [Rectangular Wall - Linear Varying Load.py](https://github.com/JWock82/Pynite/blob/main/Examples/Rectangular%20Wall%20-%20Linear%20Varying%20Load.py)
- [x] [Shear Wall - Basic.py](https://github.com/JWock82/Pynite/blob/main/Examples/Shear%20Wall%20-%20Basic.py)
- [x] [Shear Wall - Advanced.py](https://github.com/JWock82/Pynite/blob/main/Examples/Shear%20Wall%20-%20Advanced.py)
- [x] [Mat Foundation.py](https://github.com/JWock82/Pynite/blob/main/Examples/Mat%20Foundation.py)
- [x] [Circular Bin with Conical Hopper.py](https://github.com/JWock82/Pynite/blob/main/Examples/Circular%20Bin%20with%20Conical%20Hopper.py)

**Current-capability audit (2026-10-27, all 20 pinned scripts reviewed):**

Eighteen official adaptations are now available. `Examples/Circular Bin with Conical Hopper.py` is adapted as `official_circular_bin` in the separate curved-shell workspace (`Tools > Curved Shell Analysis (Experimental)…` and `File > Examples > Curved Shells (Experimental)`): 15 ft diameter steel bin (20 ft cylindrical shell + 10 ft conical hopper to 3 ft outlet, `t = 0.25 in`, `E = 29,000 ksi`, `nu = 0.3`, `6 in` Quad mesh -> `2,610` Quads = `450` Frustum + `2,160` Cylinder, `2,646` merged nodes, `54` pinned springline supports at `Y = 0`) under `1.4F` hydrostatic water pressure (`62.4 pcf × (20 - Y)`), with pinned upstream nodal displacement (`|u|max = 0.0160382 in`, outward `u_r max = 0.0137117 in`), vertical reaction (`Sum RxnFY = +353.398 kip` vs continuous open-bottom fluid resultant `+354.040 kip`, `-0.181%` chord discretization), outward springline radial reaction (`+157.414 kip`), element moment/membrane parity, and strict unrelaxed six-component global equilibrium. Both official shear wall scripts (`Examples/Shear Wall - Basic.py` as `official_shear_wall_basic` — 26 × 16 ft masonry wall, 8 in thick, 6 in Quad mesh, 1,152 Quads / 1,315 nodes, two doors and two windows, 100 kip top lateral shear, drift 0.0860604 in and rigidity 1,161.97 kip/in — and `Examples/Shear Wall - Advanced.py` as `official_shear_wall_advanced` — 50 × 25 ft cracked concrete coupled shear wall, 1 ft thick, `ky_mod = 0.35`, 450 Quads / 546 nodes, 40 × 20 ft opening, 150 kip roof shear under `1.2D+1.0E`, roof stiffness 291.171 kip/in, piers `P1/P2/P3` and coupling beam `B1`) are adapted in the separate plate workspace's in-plane shear wall mode with pinned upstream nodal displacement, reaction, membrane stress, story stiffness, pier/coupling-beam force parity and independent six-component equilibrium checks. The official mat foundation adapts `Examples/Mat Foundation.py` in the transverse plate workspace (50 × 25 ft concrete mat, 1 ft thick, 1,200 Quads and 1,290 nodes on compression-only Winkler soil springs with ks = 100 pci = 172.8 kcf, a 5 × 10 ft opening and concentrated column force/moment at (10, 10) ft), with pinned upstream nodal displacement, soil reaction, element centre moment and bilinear soil-pressure parity, independent uplift and six-component global equilibrium checks. The hydrostatic tank wall uses geometry-owned linear pressure in the transverse plate workspace, with all source nodal/moment parity, independent triangular-load continuum/refinement checks and explicit centroid-load first moments. Raw Quad shear remains disabled; the separate bounded thin-plate recovery is described below. The official modal column preserves the source inputs/gravity and opens the separate mode workspace, with pinned frequency/normalized-shape parity and independent dynamics checks. Three Iterative elastic examples preserve the pinned source inputs: compression-only foundation, tension-only braced frame, and fixed-anchor spring-supported frame. The last condenses its fixed vertical spring anchors exactly into one-way ground springs; general node-to-node spring entities are now a separate implemented workflow. Pinned upstream result parity, independent uplift mechanics, persistence and worker/MCP checks cover this scope.

The rectangular Quad plate opens
through **File > Examples > Plates (Experimental)** or Browse Examples in the
separate editable plate workspace: original 10 × 20 ft dimensions, 1 ft thickness,
1 ft Quad mesh, clamped edges, W pressure +250 psf and factor 1.0. Canonical unit
conversion, 200-element/231-node topology, upstream transverse nodal/reaction/
centre-moment parity, classical reference, persistence and native opening checks
are covered. Existing MIT notice and pinned source revision apply. No solver
features were added. See GUIDE for the plate-only constraint/combination-name
adaptation and the complete dependency table.

Remaining two scripts are unchecked:

- Moment Frame - Pushover / Pushover Analysis: plastic section definitions,
  combined P-Delta/plastic formulation and source-result parity; first-order
  controls/profiles/history now exist separately.

**Additional solver workflows — authorized, pending validation:**

- [x] [Modal Analysis.py](https://github.com/JWock82/Pynite/blob/main/Examples/Modal%20Analysis.py)
- [ ] [Moment Frame - Pushover.py](https://github.com/JWock82/Pynite/blob/main/Examples/Moment%20Frame%20-%20Pushover.py)
- [ ] [Pushover Analysis.py](https://github.com/JWock82/Pynite/blob/main/Examples/Pushover%20Analysis.py)

## Surface Geometry and Meshing

- [x] Experimental separate rectangular DKMQ plate workspace with geometry-owned
  pressure/boundary assignments, mesh preview/refinement, four unit presets,
  persistence/undo, isolated cancellable solve, contours and nodal CSV; validate
  against Navier deflection, equilibrium, support and plane/sign tests.
- [x] First integration stage: version 19 spatial projects own uncoupled surface
  recipes; all generators render beside frames with face picking, tree/inspector
  edit/delete, visibility, fitting, undo/redo and save/autosave/recovery. Preserve
  recipes through frame-table/MCP edits; expose read-only MCP discovery and block
  manual/live/MCP/direct analysis rather than silently ignoring surfaces.
- [x] Place rectangular surfaces from selected corner nodes/perimeter members or
  detected complete frame levels. Default new slabs to the selected boundary or
  highest valid level, preview with the reference frame, preserve recipe options
  and provide one-step fitting undo without implying structural node coupling.
- [x] Define rectangular Quad shared frame/surface solver-node ownership, merging tolerance,
  compatible member segmentation, adjacent-mesh conformity and remesh/delete
  behaviour; reject incompatible/overlapping interfaces rather than silently join.
- [x] Opt-in rectangular Quad/frame assembly with geometry-owned pressure cases,
  combinations, surface self-weight, existing shared-joint supports, unchanged
  upstream membrane/drilling formulation, nodal results, equilibrium and deformed
  meshes. Add classical plate and symmetric slab/column benchmarks; keep legacy
  geometry-only projects disabled on migration to version 20.
- [x] Refuse all coupled result publication if any combination fails independent
  global force/moment equilibrium; regression-test lateral moment imbalance from
  the locked engine's weak drilling approximation without relaxing tolerances.
- [x] Add coupled rectangular Quad local moment/membrane-stress inspection in the
  existing Results dock: element-centre contours, natural-coordinate probes,
  explicit axes, combination/unit/snapshot identity, CSV and paginated MCP reads.
  Verify constant-strain/curvature patches in all planes and thin-plate Navier
  moments/refinement. Membrane stress is tension-positive; no combined face stresses.
- [x] Add geometry-owned outer-edge rigid supports with global DOF presets/custom
  flags, staged preview, remesh/move/rename/delete persistence, shared-joint unions,
  spring-conflict rejection, undo, viewport/report display and atomic MCP edits.
  Retain rigid-body and independent all-combination equilibrium rejection.
- [ ] Independently validate coupled Quad transverse shear recovery before exposing
  it. Raw Qx/Qy fails thin-plate Navier refinement. A finite-torsion edge-beam
  Levy reference also rejects recovery with contact-cell masks: fine errors
  5.24/24.17/35.06% for GJ/(D*width)=0.1/1/10 worsen under refinement.
  Coupled recovered fields remain null with an explicit UI/CSV/MCP reason;
  standalone recovery below does not certify frame–shell interfaces.
- [x] Complete a test-only Quad shear recovery feasibility study: independently
  check Navier reference truncation, raw shear, own-element moment divergence and
  a complete 3 x 3 neighbouring-centre moment fit. Cover separate/coupled thin
  plates, two cantilever directions, XY/XZ/YZ, refinement and signed/zero cases.
  Publish the reproducible comparison figure/report. The interior fit converges;
  raw/own-element fields do not. This does not complete the exposure task above.
- [x] Extend the test-only Quad-shear study to complete one-sided patches,
  standalone/coupled outer boundaries, conforming graded meshes, openings and
  two-direction E/thickness interfaces. Check all-plane/signed/zero invariance,
  independent Navier/cut-force references, exact clipped-area means, conditioning,
  and explicit missing-stencil status without bridging holes or constitutive
  regions. Publish 63 numerical records and a comparison figure. Outer-boundary
  errors refine below 3%; narrow regions remain unavailable. Preserve the
  negative opening-reference evidence and the original conditioning limit.
- [x] Resolve bounded opening/rim reference observables using an independently
  assembled Kirchhoff energy method: conforming bicubic C1 and biquintic C2,
  exact quadrature, natural free hole, proper simply supported traces, unit
  scaling and residual/energy/global-balance checks. Compare 48/72/96 grids and
  polynomial families under the unchanged 1e8 condition guard. Selected area
  means and sampled fields away from reentrant corners pass 0.5% reference
  stability. Preserve the old sine-reference rejection and publish the new
  reproducible report/figure with explicit reference-versus-recovery status.
- [x] Fix the bounded free-rim recovery error using a compatible quintic moment
  potential, actual affine-pressure equilibrium and true straight-free-edge
  conditions. Match solved cell means by exact quadrature; preserve already
  exact polynomial derivatives. Verify manufactured fields, false-edge rejection,
  all-plane/signed/zero invariance, uniform/graded/coupled Navier refinement and
  unchanged exact interface cut forces. Rim errors fall from 12.27/11.57% to
  3.35/3.14% on the refined meshes, meeting the unchanged 5% gate without dropping
  available comparison cells. Publish the reproducible 63-record report/figure.
- [x] Integrate validated bounded recovery in the separate thin-plate workspace:
  explicit geometry/material/edge/loading/mesh eligibility, snapshot-bound masked
  centre Qx/Qy, centre-only probes, status/fit metadata and unit/provenance CSV.
  Add two custom examples and illustrated guidance. Verify independent Navier,
  triangular-pressure, free-opening and nu=0 cantilever references, true zero
  versus missing, reverse combinations, real workers and stale-result clearing.
  Keep raw Quad shear disabled and coupled fields unavailable after the finite
  edge-beam rejection. Pointwise corner peaks, arbitrary opening/skew/thick/curved
  meshes, concentrated/line/member transfer and general interfaces remain open.
- [x] Add solved traction-based affine membrane checks in every plane, signed/zero
  combinations and refinement; independently compare applied loads, displacement
  and stress without prescribing the solution. Add coincident nu=0 slender-strip
  beam/slab load-transfer checks for surface pressure and member line loading,
  three EI ratios and refinement. Quantify lateral drilling torque/residuals and
  retain production rejection at every refinement; do not infer general membrane
  or wall certification from these bounded tests. Fix non-square YZ edge/probe
  axes and add notch/support/plot regressions using the upstream width-Z/height-Y convention.
- [x] Independently validate two bounded nonuniform flat-membrane traction fields:
  pure in-plane bending and mixed normal/shear stress. Compare solved displacement,
  stress-tensor L2 norms and strain energy with compatible Airy references across
  four meshes, XY/XZ/YZ and signed/zero combinations. Check exact edge resultants,
  three rigid-mode restraints, translated origins, persistence and zero anchor load;
  distinguish continuum spin from the engine's independent nodal drilling DOF.
- [ ] Validate general diaphragm/wall action, frame–shell rotational interfaces
  and drilling treatment before broadening engineering claims. The current
  lateral drilling benchmark still fails equilibrium under refinement; passing
  bounded flat-membrane fields does not resolve that limitation.
- [ ] Add eccentric slab/beam offsets or explicit connectors with tested load
  transfer; current connections require coincident centreline/mid-surface nodes.
- [x] Add surface-aware MCP edit schemas and atomic topology/assignment validation;
  add surface box selection after the geometry ownership rules are established.
  Cover deferred recipe/pressure/case references, one-step undo, invalid-interface
  rollback and a real client building/analyzing two-storey slabs. Box selection
  includes enclosed/crossing faces, holes, additive selection and cancellation.
- [x] Add rectangular openings/control lines with geometry-owned assignments,
  Quad/Rect analysis, origin/options transfer, version 1 plate-file migration,
  basic mesh-quality checks and net-area pressure/reaction regressions.
- [x] Expose all seven concrete PyNite mesh generators and applicable parameters,
  including ring/transition helpers, families, origins, numbering and modifiers;
  add 3D geometry previews, recipes/undo/export and all-axis/option/browser tests.
- [x] Independently benchmark opening deflection/moment recovery and refinement:
  centred free square opening, thin simply supported outer plate, independent
  Ritz basis/energy convergence and signed material-patch means. Add Rect Navier
  moment/shear refinement, manufactured polynomial and two-direction strip
  benchmarks, plus all-plane/origin/load-factor invariance. Correct Rect recovery
  signs/twisting coefficients from the solved polynomial; reject unsupported Rect
  bending modifiers. Re-entrant corner peaks and general openings remain unverified.
- [x] Add multiple uniform pressure cases/named combinations and complete global
  -Y self-weight for horizontal XZ plates. Retain the primary-case Plate baseline,
  stage case/factor/weight edits, preserve references on rename, add cached result
  selection and provenance CSV. Check all combinations for finite values and
  independent global force/moment equilibrium; reject vertical membrane gravity.
  Plate v3 migrates v1/v2 without adding loads. Preserve results on display-unit
  changes; benchmark signed/zero superposition, Navier gravity and opening moments.
- [x] Add separate-plate local bending inspection: material-face picking, explicit
  element ownership, natural-coordinate probes, linked marker/outline, centre
  table, signed/zero combinations, units/axes/snapshot identity and centre/probe
  CSV. Retain corrected Rect polynomial moments/shear and Quad's unsmoothed
  within-element moment field; ship compact recovery data, never solve on a
  probe. Clear inspection/exports on engineering edits and retain unit-only snapshots.
- [x] Add geometry-owned uniform/linear x/y plate pressure profiles, staged endpoint
  controls, explicit centroid-pressure previews/probes/CSV, remesh/opening/placement
  ownership and strict plate v4 migration. Integrate actual discrete force/moment
  resultants independently and compare triangular-load Navier refinement. Adapt
  the official hydrostatic tank wall with pinned source displacements/reactions/
  centre moments. Preserve disabled Quad shear and transverse-only scope.
- [x] Add mat foundation Winkler soil subgrade springs (`subgrade_modulus`,
  `compression_only` and `bilateral`), concentrated transverse point loads and
  out-of-plane bending moments (`point_loads` with automatic control-line nodal
  placement), nodal tributary areas, element and bilinear natural-coordinate soil
  bearing-pressure contours/probes/CSV, active/uplift spring reporting, strict
  plate v5 schema migration and the official `Mat Foundation.py` adaptation
  (1,200 Quads, 1,290 nodes).
- [x] Add in-plane shear wall analysis mode (`analysis_mode="shear_wall"` on
  `Quad` elements) with geometry-owned support segments (`wall_supports`), story
  diaphragm lines (`wall_stories`), distributed story shear/axial loads
  (`wall_loads`), membrane stress contours/probes (`Sx/Sy/Txy`), in-plane lateral
  and vertical displacements, story lateral stiffness, wall rigidity, automatic
  pier & coupling-beam identification and internal force summation
  (`P, V, M, M/(VL), M/(VH)`) with table/CSV export, six-component global
  equilibrium checks, strict plate v6 schema migration (preserving v5
  mat-foundation compatibility), and both official PyNite shear wall adaptations
  (`Shear Wall - Basic.py` and `Shear Wall - Advanced.py`).
- [ ] Extend the plate/shell pilots to asymmetric curved-shell drilling and general
  membrane behaviour; validate new formulations before engineering claims.
  Combined shell face stresses remain deferred. Quad transverse shear recovery
  remains a separate open validation task above.
- [x] Add annular/curved-shell boundary/load definitions, membrane behaviour,
  normal-pressure orientation, reaction/result inspection and independent shell
  benchmarks before enabling analysis for nonrectangular catalog meshes.
  Implemented in the separate `Curved Shell Analysis (Experimental)` workspace
  (`shell_model.py`, `shell_inspection.py`, `official_shell.py`, `shell_workspace.py`,
  `shell_inspection_dialog.py`) for all six non-rectangular Quad generators plus
  composite `bin_hopper` (`MAX_SHELL_ELEMENTS = 6,000`, `O(N)` bucket node merge),
  geometry-owned ring supports (`Free`, `Pinned`, `Clamped`, `Radial roller`,
  `Axial roller`), axisymmetric `uniform`/`hydrostatic`/`linear_axial` pressures,
  vertical-only (`axis == 'Y'`) self-weight, signed/zero combinations, strict
  unrelaxed six-component equilibrium (regression-tested to reject asymmetric
  lateral wind and non-vertical gravity weak-drilling imbalance), snapshot-only
  `(xi, eta)` probes, 3D contour & 2D meridional elevation plots, provenance CSV,
  strict `.pyniteshell` v1 persistence, Barlow cylinder, Roark clamped annulus,
  conical frustum benchmarks and Official Circular Bin (`#18/20`); raw `Quad3D`
  transverse shear remains withheld (`QUAD_SHEAR_LIMITATION`).

## Modelling and Editing

- [x] Add named node/member groups and global-Y levels as editing metadata:
  native capture/rename/delete/select/isolate/show-all, optional level snapping,
  XZ-plane placement, canonical persistence (23/24), migration, split/delete
  reference maintenance, undo/redo and retained solver/result identity.

- [x] Add 2D node dragging with snapping and undo/redo.
- [x] Add tree/canvas multiple selection, geometry box selection, and atomic
  bulk support/member/load-property editing with one-step undo/redo.
- [x] Add editable node/member/load tables with unit-aware numerical entry,
  row addition/removal, atomic validation, and one-step undo/redo.
- [x] Add member splitting and an explicit connect-at-intersection operation.
- [x] Add atomic equal subdivision of selected 2D/3D frame members with
  assignment/release/load preservation, existing-node reuse and one-step undo.
  Reject axial-only trusses rather than introduce unbraced intermediate joints.
- [x] Add previewed perpendicular node-to-member and member-midpoint connections
  in 2D/3D: explicit shared joints, load-preserving splits, default frame
  properties, existing-node reuse, overlap/crossing checks and one-step undo.
- [x] Detect overlapping members, disconnected components, and unintended
  intermediate-node connections before analysis.
- [x] Add in-plane member end moment releases for hinges and pin-jointed frames.
- [x] Add explicit axial-only truss members, joint-load validation, lumped
  self-weight, mixed frame/truss analysis, and a joint-loaded example.
- [x] Add member-local axial DX and transverse DY end releases, validated release
  combinations, released-end deformation recovery, and editing/report support.
- [x] Add per-member materials with reusable definitions and legacy-file migration.
- [x] Add a unit-aware material library with reference elastic/weight-density
  presets, safe imports, provenance, and custom classification after edits.
- [x] Add per-member sections with reusable definitions and legacy-file migration.
- [x] Add a section library and distinguish custom properties from named sections.
  Searchable offline AISC starter subset, strong/weak-axis assignment, unit-aware
  previews, persisted provenance, and custom classification after property edits.
  Dimensioned native sketches now cover all 15 shapes using sourced actual
  dimensions, strong/weak-axis orientation and nominal/design HSS thicknesses;
  idealized outlines never recalculate solver properties.
- [x] Add configurable global DX, DY, and RZ support degrees of freedom.
- [x] Add global bilateral DX, DY, and RZ support springs with unit-aware
  stiffness entry, reaction/deformation benchmarks, and model persistence.
- [x] Add imposed global support settlements/rotations and inclined-normal motion
  for existing linear workflows. Stage unit-aware Properties/table/bulk edits,
  preserve model-level values unchanged across all combinations (including zero
  loads), recover rigid/global-spring reactions, and reject conflicting constraints.
  Include releases/trusses, prescribed shared frame/surface nodes, support copying,
  conversion, snapshot/worker/MCP metadata, reports and an editable beam example.
  Validate independent beam/compliance/rigid-body/spring/zero-load references and
  strict planar v29/spatial v36 migration. P-Delta imposed-motion validation is
  covered below; spring rest-position movement and case-specific prescriptions
  remain deferred.
- [x] Validate and enable imposed support motions in the existing 2D/3D frame
  P-Delta workflow. Include the full prescribed displacement in every geometric-
  stiffness update, independently solve each combination and preserve unfactored
  motions at zero loads. Check exact continuum compression/tension fields under
  base motion, axial-shortening preload, six-DOF energy/KKT normal constraints,
  global springs, planar moment releases, refinement, instability and failed
  iteration. Retain all existing truss/surface/spatial-release restrictions.
  Add a categorized base-motion example, native worker/undo/unit tests and real
  MCP edit/solve/result coverage; no new solver method or file format.
- [x] Complete test-only planar inclined-support constrained-coordinate feasibility:
  exact homogeneous constraint elimination, independent cantilever flexibility
  and pin/roller beam fields, actual engine stiffness/equivalent loads, global
  spring axes, signed/zero combinations, coordinate invariance, global-preset
  limits, free-equation reactions and mechanism/dependent-constraint rejection.
  Reproducible report: 153 bounded cases and six rejected configurations. This
  dense prototype does not enable inclined supports in the editor or solver adapter.
- [x] Implement inclined rollers for unreleased planar linear frames: sparse
  node-local free coordinates, constrained rigid-body/stiffness diagnostics,
  pre-cancellation roundoff bounds, physical global member recovery and separate
  rigid/spring reactions with all-combination equilibrium rejection. Add explicit
  tangent angles, planar v27 migration, staged inspector/table/bulk editing,
  rotated native/report symbols, MCP schema/paginated reaction metadata, example
  and real worker/snapshot checks. Copied support orientations remain global;
  the initial planar checkpoint excluded other support workflows. The next checked
  item records their extension. Imposed-motion P-Delta is recorded above;
  nonlinear connections remain separate.

- [x] Extend inclined rollers across supported workflows: 3D normal azimuth/elevation
  and optional global restraints (spatial v34), exact constraint unions, near-dependent
  rejection, trusses and linear end-release recovery without artificial support
  torques. Preserve normal directions on 2D-to-3D conversion and copied supports;
  update staged native Properties/tables/bulk controls, normal-facing viewport pads,
  hover/picking, orthographic reports and paginated six-DOF MCP reactions. Add an
  editable spatial example, independent 3D compliance/P-Delta references and actual
  worker/metadata checks. Existing frame P-Delta gains constrained geometric-stiffness
  convergence and instability rejection; its truss/surface/release restrictions
  remain. Imposed-motion P-Delta and Iterative elastic unilateral behaviour are
  recorded above; plastic connections remain separate.

## Loads and Analysis

- [x] Add angled nodal/member point forces with automatic FX/FY resolution,
  global angle input, component previews, and oriented arrows.
- [x] Extend angled force input to distributed member loads and add local-axis
  load directions with explicit angle/reference conventions.
- [x] Add uniform and varying distributed member loads, including partial spans
  and distribution-preserving member splitting.
- [x] Add load cases and combinations, including results and diagram selectors.
- [x] Add an editing load-case visibility filter and hide/show controls.
- [x] Add retained 2D/3D **Compare Combinations** member curves: solid/dashed
  overlays on shared axes, exact left/right station values and signed governing
  value by absolute magnitude (A wins ties). Both selections use one snapshot
  and method; units, themes and PNG/SVG provenance follow the retained window.
- [x] Add result envelopes across selected combinations: node bounds, exact
  solver member extrema, governing combinations, sampled member curves,
  one-sided station inspection, and snapshot-aware CSV export.
- [x] Include selected-combination envelopes in printable reports: node/member
  summaries, governing combinations, checked case factors, and snapshot identity.
- [x] Add optional self-weight with an explicit load case, per-member weight
  density/area, multiplier, generated load display, and safe legacy migration.
- [x] Add SI/imperial presets with validated dimensional input/output conversion,
  persistent selection, and physical-model preservation for existing projects.
- [x] Add mm/N and ft/kip unit presets alongside the original in/kip and m/kN.
- [x] Add independent mm/cm/m/in/ft and N/kN/lbf/kip choices, derived-unit
  previews, persistent 2D/3D unit keys, undo/redo and result preservation.
- [x] Improve instability messages with affected nodes and degrees of freedom.
- [x] Add scalable sparse mechanism checks/localization beyond 600 free planar
  degrees of freedom: scaled near-zero modes, direct zero-stiffness checks,
  affected joint directions, and no acceptance of incomplete diagnostics.
- [x] Add an analysis progress indicator and cancellation for large models.
  Isolated cancellable solver processes, real phase messages, previous-result
  preservation, stale-reply rejection, and safe close/unsaved-change handling.
- [x] Add opt-in live linear recalculation after completed edits: 750 ms debounce,
  cloned background solves, latest-revision scheduling, cancellation, visible
  pending/failed/current states and nonmodal automatic failure findings.
  Manual Analyze remains the default in each window.

## Results and Presentation

- [x] Group compact desktop toolbar controls for file/view/edit/load/analysis/
  results, with theme-aware icons, tooltips, vertical separators instead of group
  labels, active modes and solved-result gating.
- [x] Add optional All tools/Model/Results workspaces and command-toolbar
  collapse, with draft-preserving dock visibility, unchanged selections/results,
  stable planar view centre/zoom, no spatial camera requests, MCP guards and
  consistent default-layout recovery. Keep All tools as the initial layout.
- [x] Preserve Results dock visibility after solving in All tools/Model, so
  analysis does not cover the modelling canvas. Keep explicit View > Results
  access and automatic result display in the Results workspace; cover 2D/3D.
- [x] Add auto, true-scale, and custom deformed-shape amplification with actual
  maximum sampled displacement shown in the selected project units.
- [x] Add approximate straight deformation preview in 2D/3D: join displaced
  member ends without span sampling when force overlays are off, explicitly label
  nodal peak/Auto scaling, preserve sampled curves, numerical results and reports.
- [x] Add retained static deformation animation for 2D/3D member curves and
  solved surface wireframes: cached geometry, fixed undeformed reference,
  display-only loop timing, play/pause/reset/fraction controls, amplification,
  combination/unit/theme changes and provenance PNG/SVG frame export.
- [x] Add main-canvas 2D/3D model/deformation/member-force views in the resizable
  Results dock, with synchronized combination/scale controls, exact station/side
  probes, canvas click inspection and preserved retained Member Detail snapshots.
- [x] Add signed member colour maps with shared symmetric scales across solved
  combinations, numerical unit/sign legends, dashed negative/solid positive/
  dotted zero strokes, theme support and bounded 3D instanced rendering.
- [x] Add axial-force diagrams for the whole structure and Member Detail.
- [x] Add explicit node-pair storey drift in retained 2D/3D result windows:
  global Y heights, X/Z translation differences, signed ratios, governing
  combinations, independent combination selection and snapshot-aware atomic CSV.
  No rigid-floor assumption, seismic amplification or code pass/fail checks.
- [x] Add interactive value inspection at a chosen distance along a member.
- [x] Improve label placement for dense structures and overlapping diagrams.
  Renderer-aware, member-ID-first placement with leader lines; crowded labels
  are omitted and retried when zoomed/resized, including printed diagrams.
- [x] Add independent 2D Whole Structure controls for node/member IDs, end-value
  labels and sampled extrema alongside existing load/support visibility. Retain
  numerical data, labels at shared end/extreme locations, themes and unit changes.
- [x] Add matching 3D overlay and orthographic-report ID/end-value/sampled-extrema
  choices, retaining rolled local axes, unchanged ribbons/legend/camera and
  independent load/support visibility. Add boolean-validated print choices for
  2D/3D, initialize from the visible controls and record them per report page.
- [x] Add snapshot-aware PNG/SVG plot saving to native 2D whole/member, spatial
  member and envelope plot toolbars. Include visible analysis identity and embedded
  method/combination/units/context, use only the source basename, preserve live
  zoom/probes/layout and retain existing files on failed/cancelled writes.
- [x] Add diagram side/sign display preferences with clear conventions.
  Per-window whole-structure placement/sign controls; analytical tables and CSV
  retain solver signs, and report diagrams explicitly identify display conventions.
- [x] Show supports, springs, releases, and factored manual/self-weight loads
  across the editor, whole-structure results, and report diagrams; selected
  member context includes end supports/releases and combination loads.
  Result/report visibility controls never change analytical results. Envelopes
  retain combination provenance instead of depicting one misleading load state.
- [x] Add result tables for member end forces and extrema.
- [x] Add sortable linked node/displacement/reaction/member-force tables to the
  results dock: two-way geometry/tree selection, lazy member extrema, unit and
  combination refresh, multi-selection and Member Detail activation in 2D/3D.
- [x] Add explicit result snapshot identification in open diagram windows.
- [x] Show global equilibrium totals, residuals and tolerances for planar/spatial
  combinations, including manual and generated self-weight loads; label analysis
  lifecycle states and retained snapshots explicitly in the results dock.
- [x] Link recognized analysis failure and model-check diagnostics to affected
  geometry via a reviewable findings dock; clear findings after engineering edits.
- [x] Add finding-focused zoom and View > Fit Selection (Shift+F) in 2D/3D,
  including load stations/spans and whole surface recipes; preserve snapshot/
  model identity and the spatial viewing direction. Full-model Fit remains available.
- [x] Export reactions, forces, and displacements as CSV and a printable report.
- [x] Extend printable reports with model definitions and selected diagrams.
  Select definitions/result tables/axial/SFD/BMD diagrams; retain snapshot identity,
  unfactored load definitions, unit conversion, and a print-friendly palette.

## Project Quality

Current focus: usability, presentation and reliability alongside the authorized solver expansion. Keep the analysis checklist's completed methods and pending scope intact.

- [x] Add a native Help menu with website/F1, Getting Started, searchable current
  keyboard shortcuts, About/version/license information and user-initiated source/
  issue links. Copy version details for support without submitting a report.
- [x] Use File/Edit/View/Tools/Help menu order and add View > Restore Default
  Layout for hidden/floating/moved panels and toolbars. Preserve model/selection,
  result snapshots, undo history and unapplied inspector inputs; verify both themes.

- [x] Add focused smoke/UI/model/engineering/surface/MCP/lifecycle/docs/release
  test groups, individual selectors and an explicit full-suite runner. Enforce
  test-class ownership, deduplicate combined groups, retain unittest discovery
  and keep viewport/docs builds explicit. Record change-based selection policy.

- [x] Route terminal Ctrl+C through normal Qt shutdown, preserving save/cancel
  prompts and modal editors; cover deferred/repeated signals and real-process exit.
- [x] Build a searchable Zensical documentation website with topic navigation,
  first-model tutorial, feature index, logo/screenshots and light/dark appearance.
  Generate detailed pages from the GUIDE/project records to avoid drift; add
  strict build/link checks and PR/build/GitHub Pages deployment workflow.
- [x] Switch the live GitHub Pages site from legacy deployment to GitHub Actions
  and verify the generated manual. Run 40602180800 deployed commit 953dc9a;
  Pages reports workflow/built, and live modelling tools, examples and format-25
  documentation returned HTTP 200 with the expected content (2026-10-27).
- [x] Illustrate Help/About, shortcut search, finding-focused navigation, recent
  history cleanup and the three-storey slab/P-Delta walkthroughs with real app
  screenshots. Add repeatable native captures and check image links on the site.
- [x] Prepare 1.0.0rc1 metadata, consistent desktop/MCP version reporting,
  release notes/checklist, source/wheel audits and isolated installed-wheel smoke scripts.
- [x] Publish the GitHub 1.0.0rc1 prerelease (see README for the published release).
- [x] Add CITATION.md and GitHub-readable CITATION.cff with release/commit
  identification, PyNite solver attribution and DOI archiving deferred to stable 1.0.
  Add Prakhar Sharma's name/ORCID and disclose Codex assistance separately from
  bibliographic authorship.
- [x] Prepare 1.0.0rc2 with an elastic frame/truss and restricted P-Delta stable
  scope, experimental surface/plate labels, full locked/installed-wheel validation,
  base/MCP and uv-tool installation checks, installed-asset viewport QA, hashes
  and PyPI/uv publishing guidance. Refresh the README with current screenshots,
  installation and scope. Keep visible-platform gates below open.
- [x] Publish RC2 to GitHub and PyPI through the configured Trusted Publisher;
  confirmed both public release endpoints on 2026-10-27. Later development
  changes remain outside the immutable RC2 artifacts.
- [x] Prepare an unpublished RC3 consolidation checkpoint: fresh base/MCP and
  uv-tool installs, full locked/installed suites, installed viewport assets,
  reproducible visible macOS checks, source/wheel audits and a draft with hashes.
  Fix the analysis-thread cleanup freeze found during native validation. The owner
  confirmed real macOS file pickers, F5 and Print Results on 2026-10-28; other
  platform/feedback gates remain in RELEASE.md.
- [x] Fix README screenshots/logo and repository-document links for PyPI using
  absolute HTTPS URLs; add uv/pip registry installation commands and record the
  need to check built long-description metadata before future uploads.
- [x] Add a manual GitHub Actions PyPI Trusted Publishing workflow that verifies
  published release assets/hashes against the source tag, then uploads the same
  files through a separate pypi environment job. Owner setup and dispatch remain
  separate from implementation; this does not publish RC2 or certify stable 1.0.
- [ ] Complete platform/manual validation gates in RELEASE.md and collect
  prerelease feedback before promoting to stable 1.0.0. This single item owns
  reproducible macOS installation/rendering/save-open/analysis/export checks and
  Windows installation/visible-workflow validation; record versions and evidence.

- [x] Use uv-managed Python and locked project dependencies without relying on
  Conda or a system interpreter; document setup and normal uv launches.
- [x] Add a File > Examples catalog of editable, validated beam/frame models.
- [x] Group examples into 2D Frames, 3D Frames, Trusses, Slabs and P-Delta; add
  a ready-to-solve three-storey/three-slab gravity model and segmented P-Delta
  column with independent reaction, load-path and analytical displacement checks.
- [x] Add File > Browse Examples with category/text search, native undeformed
  geometry previews, unit-aware loading summaries and explicit-unit reference
  checks. Preview without editing/solving, preserve drafts and use the existing
  current-unit/unsaved-change path for opening; verify empty searches and themes.
- [x] Add Gerber/internal-hinge and three-hinged polygonal-arch examples with
  hand-equilibrium reactions, zero hinge moments, inactive-rotation handling,
  persistence and menu tests. Retain the explicit 2D-to-3D release limitation.
- [x] Add recent projects and per-window atomic autosave/recovery.
- [x] Harden recent history against malformed/duplicate preferences, unavailable
  paths and files disappearing after menu display. Add history-only cleanup,
  refresh on menu opening, clear path labels and bounded menu-action ownership;
  retain project files, recovery snapshots, unsaved work and undo history.
- [x] Expand validation for malformed project files and supported format migrations,
  including safe rejection of future versions.
- [x] Add benchmark tests for multi-storey frames and varied support/load setups.
- [x] Record a successful macOS user smoke test (2026-10-09), with supplied
  diagnostics showing Qt 6.11.2 / Cocoa and a ready WebGL 2.0 viewport using
  ANGLE Metal on Apple M4 Max with platform defaults. macOS version,
  installation steps and individual workflows remain unrecorded.
- [x] Add a macOS development app-bundle build from reviewed wheel/source and
  locked runtime, separate pinned build tools, existing-logo icon, bundled source/
  notices, architecture/version/provenance, symlink-preserving ZIP and checksums.
  Add relocated frozen-app analysis/viewport/plate/PDF/MCP checks and a manual
  Actions build that produces temporary artifacts without publishing a release.
- [ ] Complete Developer ID signing, notarization and Finder/quarantine checks
  before claiming a public macOS standalone release.
- [x] Package and natively validate Windows/Linux standalone development previews,
  alongside macOS, on target Actions runners. Check extracted archives without
  build Python paths, all examples, spawned frame/plate workers, offline graphics,
  PNG/PDF and authenticated MCP. Retain source/notices, provenance and hashes.
  Native run 40861868669 passes on all three hosts; signing/installers and human
  desktop/hardware coverage remain under the public-release/manual gates above.
- [x] Fix native Chromium/MCP handover crashes by scoping input filters to the
  editor's known widgets/actions, refreshing them after edits and removing them
  on unlock. Preserve shortcut/input blocking and both manual unlock controls.
- [x] Add a separate 3D spatial-frame project and offline Three.js viewport,
  keeping the established 2D editor and file format intact.

## Optional MCP Automation

- [x] Add an optional `pynitegui[mcp]` extra (`uv sync --extra mcp` in this repo)
  without adding server dependencies to normal desktop installations.
- [x] Add **Tools > Automation Server** with localhost port/endpoint, explicit
  Start/Stop, connection status, token/configuration copying, permission groups
  and individual tool switches, and a secret-free request/error log. Start off;
  explain missing optional dependencies without installing packages automatically.
- [x] Use the official MCP SDK with Streamable HTTP and a queued Qt command
  bridge to the open model. Require localhost binding, optional token authentication and
  Host/Origin validation. Validate permissions on every call, not only tool listing.
- [x] Expose model/units/results reads and validated, undoable batch edits of
  nodes, members, supports, materials, sections, loads, cases and combinations.
  Changes appear immediately in the open GUI. Identify project sessions and
  check expected revisions so requests cannot overwrite intervening user edits.
- [x] Expose the existing Run analysis workflow, job progress/cancellation and
  snapshot-labelled results. Return structured errors instead of modal dialogs.
- [x] Expose exact entity/support schemas and examples in model reads and a
  read-schema tool, plus an MCP reference resource, so empty models need no guesses.
- [x] Explain specific editor-busy blockers and exclude automation controls,
  read-only inputs and unrelated windows from the unfinished-input guard.
- [x] Add explicit MCP mode while the server runs: lock manual controls and
  shortcuts, permit MCP commands, and unlock on exit, server stop/failure or close.
- [x] Add a remembered Require token checkbox for URL-only localhost connections,
  with authentication changes restricted to stopped listeners and both modes tested.
- [x] Clarify polling/session contracts and result units; expose solved combination
  names in status, optional schema omission and zero-based operation-local errors.
- [x] Test missing-extra startup, lifecycle/port conflicts, permissions/auth,
  Qt-thread dispatch, atomic undo, stale revisions and analysis cancellation.

No arbitrary Python/shell execution or file-management tools; the user opens
and saves projects normally. A separate REST API is not part of the first scope.

## 3D Follow-Ups

- [x] XYZ geometry, work-plane drawing/snapping, coordinate-based node insertion,
  orbit/pan/zoom, orientation presets, selection, and local-axis display.
- [x] Six global rigid restraints and bilateral support springs; member roll,
  per-member material/section assignment, and atomic numerical model tables.
- [x] Global/member-local point forces and moments, partial uniform/varying
  distributed forces, self-weight, cases/combinations and cancellable analysis.
- [x] All six nodal displacements/reactions, biaxial bending, shear and torsion
  member diagrams, true/auto/custom spatial deformation, CSV and numerical reports.
- [x] Editable 3D cantilever and space-frame examples; analytical benchmarks,
  native light/dark rendering, and desktop browser interaction checks.
- [x] Add startup software rendering, a persisted renderer preference and an
  actionable native recovery panel for failed WebGL/graphics contexts.
- [x] Verify and document NVIDIA hardware rendering on Wayland with matched
  EGL/Vulkan drivers, visible geometry, and GPU compositing enabled.
- [x] Apply the verified NVIDIA profile automatically for one NVIDIA display-driving
  GPU on Wayland, preserving software mode, hybrid setups, and explicit overrides.
- [x] Add a clickable signed-axis orientation gizmo, isometric reset, animated
  view changes, keyboard access, and synchronized native orientation selection.
- [x] Restore window controls for GNOME Wayland Vulkan windows without Qt
  decorations, retaining menu access and unsaved-work confirmation.
- [x] Add graphics diagnostics with the observed WebGL renderer/vendor/version
  and Qt window surface, separately labelled startup/saved preferences and
  requested backend overrides; retain unavailable/masked/failure states.
- [x] Whole-structure 3D axial/shear/bending/torsion overlays with shared scaling,
  combination/unit-aware legends, sampled-value labels and PNG view export.
- [x] Whole-structure 3D diagram PDF reports: six local force/moment components,
  selectable isometric/front/top/right projections, shared ordinate scaling,
  rolled axes and one-sided jumps, side/sign and support/load visibility,
  snapshot/unit/combination identity, independent print-friendly rendering,
  native preview/PDF and pagination/image/analytical regressions.
- [x] Spatial combination envelopes and interactive one-sided station inspection:
  all six global node motions/reactions, eight local member components, exact
  solver extrema, governing combinations, sampled curves, snapshot-aware CSV
  and printable numerical envelope summaries.
- [x] 3D bilateral axial-only trusses, joint-load validation, lumped self-weight,
  inactive rotation reporting, mixed frame/truss joints, analytical/mechanism
  benchmarks, type editing, numerical exports and a spatial tripod example.
- [x] Local RX/RY/RZ 3D frame end releases for linear, frame-only analysis:
  oblique/rolled unused-rotation coordinates, physical-equation and equilibrium
  checks, recovered member-end bending slopes, independent beam/torsion/internal-
  hinge and mechanism benchmarks, staged/bulk/table/MCP editing and an example.
- [x] 3D local DX/DY/DZ member end releases, independent axial/beam-flexibility,
  signed/zero/partial/point-load, oblique/roll, separate joint/spring motion,
  mechanism and split benchmarks. Recover member-side motions, verify local/free-
  joint/global equilibrium, stage inspector/table/bulk/MCP edits and report local
  end translations. Add a sliding-beam example and strict spatial v32 migration.
  No translational gauges; released P-Delta and frame/surface coupling remain rejected.
- [x] 3D contained/crossing box selection, additive selection and cancellation;
  atomic bulk material/section/roll, six-DOF restraint/spring and load assignments.
- [x] 3D node dragging behind an explicit Select-mode tool: XY/XZ/YZ plane through
  the original node, frozen perpendicular coordinate, grid snapping, preview
  without stale analytical/load graphics, edge-on feedback, cancellation,
  revision/coordinate validation, collision rejection and single-command undo.
  Native edit/unit/result regressions and desktop gesture/graphics-loss checks.
- [x] Spatial member splitting and explicit XYZ crossing/T-junction/interior-node
  connections, preserving roll/assignments and point/distributed loads, with
  overlap rejection, atomic validation and one-step undo.
- [x] Explicit 2D-to-3D conversion for unreleased frames and axial-only trusses:
  independent unsaved window, optional Z offset, explicit planar/spatial support
  modes, preserved force components/cases/assignments, save/recovery isolation
  and in-plane response benchmarks. Unsupported releases are rejected, never stripped.
- [x] Extend 2D-to-3D conversion to rotationally released frames, preserving local
  RZ hinges and in-plane response, including the Gerber beam and three-hinged arch.
- [x] Extend 2D-to-3D conversion to DX/DY-released frames, preserving end motion,
  joint reactions, connection flags and source-window independence. Validate
  axial/shear/bending fields and the converted fixed-guided example.
- [x] Spatial point/distributed forces by magnitude, global azimuth/elevation,
  XYZ component previews, angled arrows, editable tables and versioned persistence.
- [x] Dedicated global 3D rigid/spring symbols for all six DOFs, unit-aware
  per-DOF hover inspection, node-linked picking and non-analytical visibility.
- [x] Large-model rendering benchmarks and cached analytical sampling: shared
  snapshot/combination-specific read-only samples with a 32 MiB array budget,
  LRU eviction and serialization reset; native redraw/isolation regressions;
  repeatable cold/warm analytical timings and 144/616/1,580-member desktop
  label/geometry, pixel, orbit and graphics-resource checks.
- [x] Batch base frame geometry: two instanced node/member meshes with shared
  shapes/materials and per-instance colours/IDs, plus one grid line batch.
  Retain picking, drawing snaps, dragging, selection, supports, overlays and
  explicit instance-buffer disposal; enforce allocation/draw-call budgets in
  the recorded desktop benchmarks.
- [x] Reduce large-scene label, support and result-overlay rebuild costs with
  bounded text/colour texture reuse and incremental selection/tool updates;
  preserve visibility/picking, local-axis rebuilds and context-loss disposal.
  Hardware refresh comparisons and cache/overlay/budget regressions are recorded
  in GUIDE.md; payload construction and full scene rebuilds remain separate costs.

## Completed Foundation

- [x] Remove the legacy solver, Tkinter UI, notebooks, and experimental tests.
- [x] Qt Widgets application and 2D graphics editor.
- [x] Separate serializable project model and PyNite analysis adapter.
- [x] Member drawing, snapping, selection, and property inspection.
- [x] Node supports, nodal loads, and member point forces/moments.
- [x] Undo/redo and versioned project save/open.
- [x] Background analysis and invalidation of outdated results.
- [x] Reaction/displacement tables and deformed-shape overlay.
- [x] Whole-structure SFD/BMD with member detail plots.
- [x] Correct discontinuity sampling and orientation-independent frame diagrams.
- [x] Persistent light/dark themes with readable widgets, engineering canvas,
  and live result diagrams.
- [x] Focused project, analytical solver, diagram, and Qt interaction tests.
