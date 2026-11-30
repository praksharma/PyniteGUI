"""Native property controls for spatial models."""
import math
from dataclasses import replace

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QPushButton

from .spatial_model import DOFS, FORCES, MEMBER_DIRECTIONS, RESTRAINT_FIELDS, SPRING_FIELDS, SpatialLoad


def choices(values, selected, name=None):
    widget = QComboBox()
    widget.addItems(list(values))
    widget.setCurrentText(selected)
    if name:
        widget.setObjectName(name)
    return widget


def load_fields(form, project, load):
    from .app import number, unit_number, unit_value
    fields = {}
    frame_members = [name for name, member in project.members.items() if member.kind == "frame"]
    fields["target"] = choices(frame_members if load.kind == "distributed" else [*project.nodes, *frame_members], load.target, "spatial_load_target")
    fields["case"] = choices(project.load_cases, load.case, "spatial_load_case")
    fields["direction"] = QComboBox()
    fields["direction"].setObjectName("spatial_load_direction")
    quantity = "intensity" if load.kind == "distributed" else "moment" if load.is_moment else "force"
    fields["magnitude"] = unit_number(load.magnitude, project.units, quantity)
    fields["magnitude"].setObjectName("spatial_load_magnitude")
    fields["position"] = number(load.position, 0, 1, 8)
    fields["end_magnitude"] = unit_number(load.end_magnitude, project.units, "intensity")
    fields["end_position"] = number(load.end_position, 0, 1, 8)
    azimuth, elevation = load.angle, load.elevation
    if load.direction != "Angle" and not load.is_moment:
        import numpy as np
        vector = np.eye(3)["XYZ".index(load.direction[-1].upper())]
        if not load.direction.isupper():
            from .spatial_results import member_axes
            vector = member_axes(project, load.target)["XYZ".index(load.direction[-1].upper())]
        azimuth = math.degrees(math.atan2(vector[2], vector[0]))
        elevation = math.degrees(math.asin(max(-1., min(1., vector[1]))))
    fields["angle"] = number(azimuth, -360, 360, 6)
    fields["elevation"] = number(elevation, -90, 90, 6)
    fields["angle"].setObjectName("spatial_load_azimuth")
    fields["elevation"].setObjectName("spatial_load_elevation")
    fields["angle"].setToolTip("Global XZ-plane angle: 0 = +X, 90 = +Z")
    fields["elevation"].setToolTip("Angle above the XZ plane: 90 = +Y, -90 = -Y")
    for key, label in (("target", "Target"), ("case", "Case"), ("direction", "Direction"), ("magnitude", getattr(project.units, quantity)),
                       ("position", "Start fraction"), ("end_magnitude", f"End ({project.units.intensity})"), ("end_position", "End fraction")):
        form.addRow(label, fields[key])
    form.addRow("Azimuth (deg)", fields["angle"])
    form.addRow("Elevation (deg)", fields["elevation"])
    preview = QLabel()
    preview.setObjectName("spatial_load_components")
    preview.setWordWrap(True)
    preview.setMinimumWidth(130)
    preview.setTextFormat(Qt.TextFormat.PlainText)
    form.addRow("Components", preview)
    def update_preview():
        angular = fields["direction"].currentData() == "Angle"
        for key in ("angle", "elevation"):
            form.setRowVisible(fields[key], angular)
        form.setRowVisible(preview, angular)
        if not angular:
            return
        draft = SpatialLoad("preview", fields["target"].currentText(), "Angle", fields["magnitude"].value(),
                            kind=load.kind, end_magnitude=fields["end_magnitude"].value(),
                            angle=fields["angle"].value(), elevation=fields["elevation"].value())
        start, end = dict(draft.components()), dict(draft.components(magnitude=draft.end_magnitude))
        unit = project.units.intensity if load.kind == "distributed" else project.units.force
        preview.setText("\n".join(f"{direction} {value:.5g}" + (f" to {end[direction]:.5g}" if load.kind == "distributed" else "") + f" {unit}"
                                  for direction, value in start.items()))
    def update_direction():
        quantity = "intensity" if load.kind == "distributed" else "moment" if fields["direction"].currentData().upper().startswith("M") else "force"
        form.labelForField(fields["magnitude"]).setText(getattr(project.units, quantity))
        form.setRowVisible(fields["position"], fields["target"].currentText() in project.members)
        update_preview()
    def update_target():
        selected = fields["direction"].currentData() or load.direction
        directions = MEMBER_DIRECTIONS if fields["target"].currentText() in project.members else FORCES
        if load.kind == "distributed":
            directions = tuple(d for d in directions if not d.upper().startswith("M"))
        fields["direction"].blockSignals(True)
        fields["direction"].clear()
        for direction in directions:
            fields["direction"].addItem(("Global " if direction.isupper() else "Local ") + direction, direction)
        fields["direction"].addItem("Global angle", "Angle")
        fields["direction"].setCurrentIndex(max(0, fields["direction"].findData(selected)))
        fields["direction"].blockSignals(False)
        update_direction()
    fields["target"].currentTextChanged.connect(update_target)
    fields["direction"].currentIndexChanged.connect(update_direction)
    for key in ("magnitude", "end_magnitude", "angle", "elevation"):
        fields[key].valueChanged.connect(update_preview)
    for key in ("end_magnitude", "end_position"):
        form.setRowVisible(fields[key], load.kind == "distributed")
    update_target()
    def values():
        direction = fields["direction"].currentData()
        quantity = "intensity" if load.kind == "distributed" else "moment" if direction.upper().startswith("M") else "force"
        return {"target": fields["target"].currentText(), "case": fields["case"].currentText(), "direction": direction,
                "magnitude": unit_value(fields["magnitude"], project.units, quantity), "position": fields["position"].value(),
                "end_magnitude": unit_value(fields["end_magnitude"], project.units), "end_position": fields["end_position"].value(),
                "angle": load.angle if direction != "Angle" or (load.direction == "Angle" and fields["angle"].value() == round(azimuth, 6)) else fields["angle"].value(),
                "elevation": load.elevation if direction != "Angle" or (load.direction == "Angle" and fields["elevation"].value() == round(elevation, 6)) else fields["elevation"].value()}
    return fields, values


def update_inspector_results(window):
    project, result, form = window.project, window.result, window.form
    if result is None or getattr(project, "dimension", "2D") != "3D":
        return
    if len(window.selections) == 1 and window.selected[0] == "surfaces":
        name = window.selected[1]
        mapping = getattr(result.solver, "_pynitegui_surfaces", {}).get(name)
        if mapping:
            peak = max(math.sqrt(sum(v*v for v in result.displacements[n][:3])) for n in mapping["nodes"])
            text = f"{project.units.to_display(peak, 'length'):.6g} {project.units.length}"
            label = window.inspector.findChild(QLabel, "surface_peak_displacement")
            if label is None:
                label = QLabel(text)
                label.setObjectName("surface_peak_displacement")
                inspect = QPushButton("Inspect Slab Results")
                inspect.setObjectName("surface_results_show")
                def show_results():
                    window.results_dock.show()
                    window.results_panel.tabs.setCurrentWidget(window.results_panel.surfaces)
                    window.results_panel.surfaces.ensure_loaded()
                inspect.clicked.connect(show_results)
                insert_at = max(0, form.rowCount() - 1)
                form.insertRow(insert_at, "Peak displacement", label)
                form.insertRow(insert_at + 1, inspect)
            else:
                label.setText(text)
    elif window.selected and window.selected[0] == "members":
        name = window.selected[1]
        entity = project.members.get(name)
        if entity is None or entity.kind != "frame":
            return
        if any(any(flags[:3]) for flags in entity.spatial_releases):
            from .spatial_results import member_end_translations
            parts = []
            for end, values in zip(("Start", "End"), member_end_translations(result, name)):
                parts.append(end+": "+", ".join(f"{axis} {project.units.to_display(float(value), 'length'):.6g}" for axis, value in zip(("DX", "DY", "DZ"), values)))
            text = "\n".join(parts)+f" {project.units.length}\nMember-side local motions; released values can differ from the joint."
            motion = window.inspector.findChild(QLabel, "spatial_member_end_translations")
            if motion is None:
                motion = QLabel(text)
                motion.setObjectName("spatial_member_end_translations")
                motion.setWordWrap(True)
                form.insertRow(max(0, form.rowCount() - 3), "Member-end translations (local)", motion)
            else:
                motion.setText(text)
        if any(any(flags) for flags in entity.rotation_releases):
            solver = result.solver.members[name]
            parts = list(solver.sub_members.values())
            rotations = (parts[0].d(result.combination)[3:6, 0], parts[-1].d(result.combination)[9:12, 0])
            # Bending slopes are uniquely recovered even if the shared nodal
            # rotation is undefined. Uniform twist can remain a free gauge.
            text = "\n".join(f"{end}: RY {r[1]:.6g}, RZ {r[2]:.6g} rad" for end, r in zip(("Start", "End"), rotations))
            motion = window.inspector.findChild(QLabel, "spatial_member_end_rotations")
            if motion is None:
                motion = QLabel(text)
                motion.setObjectName("spatial_member_end_rotations")
                motion.setWordWrap(True)
                form.insertRow(max(0, form.rowCount() - 3), "Member-end bending rotations", motion)
            else:
                motion.setText(text)


def populate_inspector(window):
    from .app import number, unit_number, unit_value
    project, form = window.project, window.form
    if any(kind == "surfaces" for kind, _ in window.selections):
        from .mesh_model import GENERATORS
        from .spatial_surfaces import surface_geometry
        if len(window.selections) == 1:
            name = window.selected[1]
            definition = project.surfaces[name]
            names, elements, _, _ = surface_geometry(definition)
            for label, value in (("ID", name), ("Geometry", GENERATORS[definition.generator][0]),
                                 ("Nodes", str(len(names))), ("Elements", f"{len(elements)} {definition.element_type}"),
                                 ("State", "Coupled (experimental)" if project.surface_analysis_enabled else "Uncoupled geometry")):
                form.addRow(label, QLabel(value))
            edit = QPushButton("Edit Surface...")
            edit.setObjectName("edit_surface")
            edit.clicked.connect(lambda: window.show_mesh_workspace(name))
            form.addRow(edit)
            enabled = QCheckBox("Coupled analysis (experimental)")
            enabled.setObjectName("surface_analysis_enabled")
            enabled.setChecked(project.surface_analysis_enabled)
            enabled.setToolTip("Include all rectangular Quad surfaces. Requires conforming mesh/frame nodes. Other families block analysis.")
            enabled.toggled.connect(lambda checked: window.edit("Set coupled surface analysis", lambda p: setattr(p, "surface_analysis_enabled", checked)))
            form.addRow(enabled)
            case = choices(project.load_cases, project.default_load_case, "surface_pressure_case")
            pressures = project.surface_pressures.get(name, {})
            pressure = unit_number(pressures.get(case.currentText(), 0.), project.units, "pressure", decimals=8)
            pressure.setObjectName("surface_pressure")
            # Recreate the input's canonical preservation properties when cases change.
            def load_case_value():
                value = pressures.get(case.currentText(), 0.)
                pressure.setValue(project.units.to_display(value, "pressure"))
                pressure.setProperty("original_value", value)
                pressure.setProperty("initial_value", pressure.value())
            case.currentTextChanged.connect(load_case_value)
            form.addRow("Pressure case", case)
            form.addRow(project.units.pressure, pressure)
            normal_label = {"XY": "+Z", "XZ": "-Y", "YZ": "-X"}[definition.plane] if definition.generator == "rectangle" else "Element-local (geometry only)"
            form.addRow("Positive pressure", QLabel(normal_label))
            apply = QPushButton("Apply Pressure")
            apply.setObjectName("surface_pressure_apply")
            def apply_pressure():
                value, selected_case = unit_value(pressure, project.units, "pressure"), case.currentText()
                def mutate(p):
                    values = p.surface_pressures.setdefault(name, {})
                    if value:
                        values[selected_case] = value
                    else:
                        values.pop(selected_case, None)
                window.edit("Set surface pressure", mutate)
            apply.clicked.connect(apply_pressure)
            supported = definition.generator == "rectangle" and definition.element_type == "Quad"
            for control in (case, pressure, apply):
                control.setEnabled(supported)
                control.setToolTip("Signed uniform local-normal pressure by load case; zero removes it." if supported else "Main-model analysis supports rectangular Quad meshes only.")
            form.addRow(apply)
            from .surface_support_dialog import edit_surface_supports
            supports = QPushButton("Edge Supports…")
            supports.setObjectName("surface_supports_edit")
            supports.setEnabled(supported)
            supports.clicked.connect(lambda: edit_surface_supports(window, name))
            form.addRow(supports)
            summary = "; ".join(f"{edge}: {', '.join(dofs)}" for edge, dofs in project.surface_supports.get(name, {}).items())
            if summary:
                label = QLabel(summary)
                label.setWordWrap(True)
                form.addRow("Edge restraints", label)
        else:
            form.addRow("Selected", QLabel(str(len(window.selections))))
        delete = QPushButton("Delete Selected")
        delete.clicked.connect(window.delete_selected)
        form.addRow(delete)
        update_inspector_results(window)
        return
    if len(window.selections) > 1:
        from .bulk_edit import populate_bulk_inspector
        populate_bulk_inspector(window)
        button = QPushButton("Model Tables...")
        button.clicked.connect(window.manage_model_tables)
        form.addRow(button)
        return
    if not window.selected:
        form.addRow("Model", QLabel("3D frame"))
        form.addRow("Units", QLabel(project.units.label))
        form.addRow("Default material", QLabel(project.default_material))
        form.addRow("Default section", QLabel(project.default_section))
        button = QPushButton("Add Node...")
        button.clicked.connect(window.add_spatial_node)
        form.addRow(button)
        surface = QPushButton("Add Surface...")
        surface.setObjectName("add_surface")
        surface.clicked.connect(lambda: window.show_mesh_workspace())
        form.addRow(surface)
        return
    kind, name = window.selected
    entity = getattr(project, kind)[name]
    form.addRow("ID", QLabel(name))
    fields = {}
    custom_values = None
    if kind == "nodes":
        for key in ("x", "y", "z"):
            fields[key] = unit_number(getattr(entity, key), project.units, "length")
            fields[key].setObjectName("spatial_" + key)
            form.addRow(f"{key.upper()} ({project.units.length})", fields[key])
        fields["support"] = choices(("free", "pin", "roller", "fixed", "custom", "inclined"), entity.support, "spatial_support")
        fields["support"].setToolTip("Pin restrains XYZ translations. Roller restrains global Y only. Inclined restrains its normal, with optional additional global restraints. Custom controls all six global DOFs.")
        form.addRow("Support", fields["support"])
        for key, label, limit in (("support_angle", "Normal azimuth (deg)", 180), ("support_elevation", "Normal elevation (deg)", 90)):
            widget = number(getattr(entity, key), -limit, limit, 8)
            widget.setObjectName(key)
            widget.setProperty("initial", widget.value())
            widget.setToolTip("Spatial normal: azimuth from global +X toward +Z; elevation toward +Y. Translation along this normal is fixed. Additional global restraints below are optional.")
            fields[key] = widget
            form.addRow(label, widget)
        previous_support = [entity.support]
        for key, dof, fixed in zip(RESTRAINT_FIELDS, DOFS, entity.restraints):
            fields[key] = QCheckBox("Restrained")
            fields[key].setChecked(fixed)
            fields[key].setObjectName(key)
            form.addRow(dof, fields[key])
        from .support_movements import add_movement_controls
        refresh_movements = add_movement_controls(form, fields, entity, project.units)
        def update_support():
            selected = fields["support"].currentText()
            custom = selected in ("custom", "inclined")
            for key in ("support_angle", "support_elevation"):
                form.setRowVisible(fields[key], selected == "inclined")
            if selected == "inclined" and previous_support[0] != "inclined":
                for key in RESTRAINT_FIELDS:
                    fields[key].setChecked(False)
            previous_support[0] = selected
            for index, key in enumerate(RESTRAINT_FIELDS):
                form.setRowVisible(fields[key], custom)
                form.labelForField(fields[key]).setText(("Additional " if selected == "inclined" else "")+DOFS[index])
                if not custom:
                    fields[key].setChecked(replace(entity, support=fields["support"].currentText()).restraints[index])
            refresh_movements()
        fields["support"].currentTextChanged.connect(update_support)
        update_support()
        for index, (key, dof) in enumerate(zip(SPRING_FIELDS, DOFS)):
            quantity = "stiffness" if index < 3 else "rotational_stiffness"
            fields[key] = unit_number(getattr(entity, key), project.units, quantity, 0)
            fields[key].setObjectName(key)
            form.addRow(f"Spring {dof} ({getattr(project.units, quantity)})", fields[key])
        from .unilateral import add_node_controls
        add_node_controls(form, fields, entity)
        if entity.support == "inclined":
            reaction = QLabel()
            reaction.setObjectName("inclined_normal_reaction")
            reaction.setProperty("node_id", name)
            form.addRow("Rigid normal reaction", reaction)
            window.update_support_reaction_label()
    elif kind == "members":
        fields["kind"] = choices(("frame", "truss"), entity.kind, "spatial_member_kind")
        form.addRow("Type", fields["kind"])
        from .unilateral import add_member_control
        add_member_control(form, fields, entity)
        for key, label, values in (("start", "Start", project.nodes), ("end", "End", project.nodes),
                                  ("material", "Material", project.materials), ("section", "Section", project.sections)):
            fields[key] = choices(values, getattr(entity, key), "spatial_" + key)
            form.addRow(label, fields[key])
        form.addRow(f"Length ({project.units.length})", QLabel(f"{project.units.to_display(math.dist(project.nodes[entity.start].coords, project.nodes[entity.end].coords), 'length'):.6g}"))
        fields["roll"] = number(entity.roll, -360, 360, 6)
        fields["roll"].setObjectName("spatial_roll")
        fields["roll"].setProperty("initial", fields["roll"].value())
        form.addRow("Roll (deg)", fields["roll"])
        from .spatial_releases import RELEASE_FIELDS, release_axis
        for key in RELEASE_FIELDS:
            axis = release_axis(key)
            end = "Start" if "start" in key else "End"
            fields[key] = QCheckBox("Released")
            fields[key].setObjectName("spatial_"+key)
            fields[key].setChecked(getattr(entity, key))
            fields[key].setToolTip("Member-local end release, including roll. Linear frame-only analysis. "
                "Released member-side translations can differ from joint motion. Unrestrained joint translations remain mechanisms. "
                "Do not release DX/RX at both ends or incompatible bending directions. Clear manual releases before changing to truss.")
            form.addRow(f"{end} local {axis}", fields[key])
        def update_releases():
            for key in RELEASE_FIELDS:
                fields[key].setEnabled(fields["kind"].currentText() == "frame")
        fields["kind"].currentTextChanged.connect(update_releases)
        update_releases()
        from .spatial_results import member_axes
        axes = member_axes(project, name)
        label = QLabel("\n".join(f"{axis}: " + ", ".join(f"{value:.3g}" for value in row) for axis, row in zip(("x", "y", "z"), axes)))
        label.setWordWrap(True)
        form.addRow("Local axes (XYZ)", label)
    else:
        form.addRow("Type", QLabel(entity.kind.capitalize()))
        fields, custom_values = load_fields(form, project, entity)
    def apply():
        if custom_values:
            values = custom_values()
        else:
            values = {key: (widget.currentData() if widget.property('enum_data') else widget.currentText()) if isinstance(widget, QComboBox) else widget.isChecked() if isinstance(widget, QCheckBox)
                      else unit_value(widget, project.units) if widget.property("quantity") else widget.value() for key, widget in fields.items()}
            if kind == "nodes":
                for key, widget in fields.items():
                    if key.startswith("settlement_") and not widget.isEnabled():
                        values[key] = 0.
                if values["support"] not in ("custom", "inclined"):
                    for key in RESTRAINT_FIELDS:
                        values.pop(key)
                for key in ("support_angle", "support_elevation"):
                    values[key] = (getattr(entity, key) if fields[key].value() == fields[key].property("initial") else values[key]) if values["support"] == "inclined" else 0.
            if kind == "members" and fields["roll"].value() == fields["roll"].property("initial"):
                values["roll"] = entity.roll
        def mutate(candidate):
            target = getattr(candidate, kind)[name]
            for key, value in values.items():
                setattr(target, key, value)
        window.edit(f"Edit {name}", mutate)
    button = QPushButton("Apply")
    button.setObjectName("spatial_apply")
    button.clicked.connect(apply)
    form.addRow(button)
    button = QPushButton("Delete")
    button.clicked.connect(window.delete_selected)
    form.addRow(button)
    if kind == "members":
        button = QPushButton("Split...")
        button.setObjectName("spatial_split")
        button.clicked.connect(window.split_selected_member)
        form.addRow(button)
        update_inspector_results(window)


def add_load(window):
    kind, target = window.selected
    dialog = QDialog(window)
    dialog.setWindowTitle(f"3D Load on {target}")
    dialog.setMinimumWidth(420)
    form = QFormLayout(dialog)
    form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
    load_type = choices(("point", "distributed") if kind == "members" else ("point",), "point", "spatial_load_type")
    form.addRow("Type", load_type)
    panel = QFormLayout()
    form.addRow(panel)
    state = {}
    def update_type():
        while panel.rowCount():
            panel.removeRow(0)
        distributed = load_type.currentText() == "distributed"
        load = SpatialLoad("draft", target, magnitude=-.01 if distributed else -10,
                           position=0 if distributed else .5, kind=load_type.currentText(), end_magnitude=-.01,
                           case=window.project.default_load_case)
        fields, values = load_fields(panel, window.project, load)
        state["values"] = values
    load_type.currentTextChanged.connect(update_type)
    update_type()
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    form.addRow(buttons)
    if dialog.exec():
        values = state["values"]()
        def mutate(project):
            name = project.next_name("L", {*project.loads, *getattr(project, "surfaces", {})})
            project.loads[name] = SpatialLoad(name=name, kind=load_type.currentText(), **values)
        window.edit("Add spatial load", mutate)
