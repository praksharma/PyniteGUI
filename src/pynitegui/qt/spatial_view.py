"""Offline Three.js viewport and validated native editing bridge."""
import json
import base64
import math
import os
import sys
from pathlib import Path

import numpy as np
from PySide6.QtCore import QObject, QUrl, Slot, Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton, QStyle, QToolButton, QVBoxLayout, QWidget

from .annotations import combination_loads
from .spatial_model import DOFS
from .support_axes import support_normal
from .spatial_results import LABELS, QUANTITIES, diagram_metadata, member_axes, sampled_member
from .theme import colors


def viewport_payload(window):
    project, result = window.project, window.result
    window.canvas_results.sync()
    units = project.units
    def support_details(node):
        from .support_movements import movement_fields
        values = {key: getattr(node, key) for key in movement_fields(node)}
        rows = []
        for index, (dof, fixed, stiffness) in enumerate(zip(DOFS, node.restraints, node.springs)):
            quantity = "stiffness" if index < 3 else "rotational_stiffness"
            from .unilateral import SPRING_BEHAVIORS, spring_mode_fields
            mode = getattr(node, spring_mode_fields(node)[index])
            label = 'Bilateral' if mode == 'bilateral' else SPRING_BEHAVIORS[mode]
            state = "Fixed" if fixed else (f"{label} spring: {units.to_display(stiffness, quantity):.6g} {getattr(units, quantity)}"
                                          if stiffness else "Free")
            if stiffness and mode != 'bilateral' and result is not None:
                contact = next((item for item in getattr(result.solver, '_brecon_iterations', {}).get(result.combination, {}).get('contacts', [])
                                if item['kind'] == 'springs' and item['name'] == node.name and item['dof'] == dof), None)
                if contact is not None:
                    state += '; active' if contact['active'] else '; inactive'
            rows.append({"dof": dof, "state": state})
            imposed = values["settlement_"+dof.removeprefix("D").lower()] if index < 3 else values["settlement_"+dof.lower()]
            if imposed:
                unit = units.length if index < 3 else "rad"
                state += f"; imposed {units.to_display(imposed, 'length' if index < 3 else 'rotation'):.8g} {unit} in every combination"
                rows[-1]["state"] = state
        if node.support == "inclined":
            normal = ", ".join(f"{v:.6g}" for v in support_normal(node))
            rows.append({"dof": "Normal", "state": f"Fixed translation; global normal ({normal}); az {node.support_angle:g}, el {node.support_elevation:g} deg; imposed {units.to_display(node.settlement_normal, 'length'):.8g} {units.length} in every combination"})
        return rows
    nodes = [{"name": n.name, "position": list(n.coords), "restraints": list(n.restraints), "springs": list(n.springs),
              "supportDetails": support_details(n),
              **({"supportNormal": support_normal(n).tolist()} if n.support == "inclined" else {})}
             for n in project.nodes.values() if window.entity_visible("nodes", n.name)]
    members, peak, samples = [], 0., []
    straight = window.deformation_shape.currentData() == "straight"
    kind = window.view.diagram.currentData()
    axes = {}
    for member in project.members.values():
        if not window.entity_visible("members", member.name):
            continue
        axes[member.name] = member_axes(project, member.name, result)
        definition = {"name": member.name, "start": member.start, "end": member.end, "kind": member.kind, "axes": axes[member.name].tolist(),
                      "releaseLabels": list(member.release_labels) if member.kind == "frame" else ["None", "None"], "active": True if result is None else bool(result.solver.members[member.name].active[result.combination])}
        if result is not None:
            a, b = np.array(project.nodes[member.start].coords), np.array(project.nodes[member.end].coords)
            length = math.dist(a, b)
            if not straight or kind in QUANTITIES[:6]:
                positions, values, displacement = sampled_member(project, result, member.name)
            else:
                positions = np.array([0., length])
            fractions = positions[:, None] / length
            points = a + fractions * (b - a)
            if straight:
                start = np.array(result.displacements[member.start][:3])
                end = np.array(result.displacements[member.end][:3])
                displacement = start + fractions * (end - start)
            definition["points"] = points.tolist()
            definition["displacements"] = displacement.tolist()
            if kind in QUANTITIES[:6]:
                definition["diagramValues"] = values[:, QUANTITIES.index(kind)].tolist()
                samples.append(values)
            peak = max(peak, float(np.linalg.norm(displacement, axis=1).max()))
        members.append(definition)
    extent = max((max(n.coords[i] for n in project.nodes.values()) - min(n.coords[i] for n in project.nodes.values())
                  for i in range(3)), default=0) if project.nodes else 0
    if result is not None and (project.surfaces or project.joint_springs):
        peak = max(peak, *(math.sqrt(sum(value*value for value in values[:3])) for values in result.displacements.values()))
    mode = window.deformation_mode.currentData()
    visible = result is not None and window.deformed_action.isChecked()
    window.deformation_shape.setEnabled(visible)
    window.deformation_mode.setEnabled(visible)
    window.deformation_scale.setEnabled(visible and mode == "custom")
    window.deformation_peak.setVisible(visible)
    factor = 0.15 * max(extent, project.grid) / peak if mode == "auto" and peak else 1 if mode != "custom" else window.deformation_scale.value()
    window.deformation_scale_action.setVisible(mode == "custom")
    peak_label = "Nodal peak (approx.)" if straight else "Peak"
    window.deformation_peak.setText(f"{peak_label} {project.units.to_display(peak, 'length'):.4g} {project.units.length} | {factor:.4g}x" if result else "")
    loads = []
    definitions = combination_loads(project, result) if result else (*project.loads.values(), *project.self_weight_loads())
    for load in definitions:
        if not window.load_visible(load):
            continue
        if load.direction == "Angle":
            vector = np.array([value for _, value in load.components(project, 1.)])
        else:
            axis = "XYZ".index(load.direction[-1].upper())
            vector = np.eye(3)[axis] if load.direction.isupper() else axes[load.target][axis]
        quantity = "intensity" if load.kind == "distributed" else "moment" if load.is_moment else "force"
        label = f"{load.name}: {project.units.to_display(load.magnitude, quantity):.4g}"
        if load.kind == "distributed":
            label += f" to {project.units.to_display(load.end_magnitude, quantity):.4g}"
        label += f" {getattr(project.units, quantity)} | {load.direction}"
        if load.direction == "Angle":
            label += f" (az {load.angle:.4g}, el {load.elevation:.4g} deg)"
        loads.append({"name": load.name, "target": load.target, "kind": load.kind, "vector": vector.tolist(),
                      "moment": load.is_moment, "magnitude": load.magnitude, "endMagnitude": load.end_magnitude,
                      "position": load.position, "endPosition": load.end_position, "label": label})
    diagram = diagram_metadata(project, result, kind, window.view.diagram_scale.value(), samples)
    if diagram:
        diagram["values"] = window.view.diagram_values.isChecked()
        diagram["endValues"] = window.view.diagram_values.isChecked()
        diagram["extrema"] = window.view.diagram_extrema.isChecked()
        diagram["ids"] = window.view.diagram_ids.isChecked()
        if window.canvas_results.style.currentData() == "colour":
            from .canvas_results import signed_palette
            diagram["style"] = "colour"
            diagram["colourBound"] = window.canvas_results.colour_bound()
            diagram["signedColors"] = list(signed_palette())
        index = QUANTITIES.index(kind)
        window.canvas_results.set_legend(
            min(float(v[:, index].min()) for v in samples), max(float(v[:, index].max()) for v in samples),
            diagram["unit"], diagram["label"])
    from .spatial_surfaces import surface_payloads
    from .geometry_tools import preview_geometry
    from .joint_springs import payload as spring_payload
    springs = spring_payload(window)
    if result is not None:
        for item in springs:
            spring = project.joint_springs[item["name"]]
            item["endpoints"] = [list(project.nodes[spring.start].coords), list(project.nodes[spring.end].coords)]
            item["displacements"] = [list(result.displacements[spring.start][:3]), list(result.displacements[spring.end][:3])]
    return {"nodes": nodes, "members": members, "jointSprings": springs,
            "geometryPreview": preview_geometry(project, getattr(window, "geometry_preview", None)),
            "surfaceMeshes": surface_payloads(project, result, window.load_filter.currentData() if window.view.show_loads.isChecked() else False) if window.surface_visibility_action.isChecked() and window.visible_ids is None else [],
            "loads": loads if window.view.show_loads.isChecked() else [], "grid": project.grid, "colors": colors(),
            "revision": window.revision,
            "diagram": diagram,
            "selection": [list(s) for s in window.selections], "mode": window.mode,
            "deformed": visible, "factor": factor,
            "probe": window.canvas_results.probe if window.entity_visible("members", window.canvas_results.inspected) else None,
            "levels": sorted(set(project.levels.values())) if project.snap_levels else [],
            "supports": window.view.show_supports.isChecked(),
            "ids": window.view.diagram_ids.isChecked(),
            "unit": project.units.length, "displayFactor": project.units.to_display(1, "length")}


class Bridge(QObject):
    def __init__(self, view):
        super().__init__(view)
        self.view = view

    @Slot()
    def ready(self):
        self.view.ready = True
        self.view.failure_panel.hide()
        self.view.web.show()
        if self.view.pending_focus is None:
            self.view.pending_fit = True
        self.view.redraw()

    @Slot(str)
    def failed(self, message):
        self.view.render_failure(message)

    @Slot(int)
    def orientation(self, index):
        if 0 <= index <= 7:
            control = self.view.orientation
            previous = control.blockSignals(True)
            control.setCurrentIndex(index)
            control.blockSignals(previous)

    @Slot(str, str, bool)
    def select(self, kind, name, extend):
        window = self.view.window
        if window.view is not self.view or getattr(window.project, "dimension", "2D") != "3D":
            return
        if kind not in ("nodes", "members", "loads", "surfaces") or name not in getattr(window.project, kind):
            if not extend:
                window.select(None)
            return
        selection = (kind, name)
        if extend:
            window.select_many([s for s in window.selections if s != selection] if selection in window.selections
                               else [*window.selections, selection])
        else:
            window.select(selection)

    @Slot(str, str)
    def inspect(self, name, data):
        window = self.view.window
        if window.view is not self.view or window.mcp_mode or window.mode != "select":
            return
        try:
            request = json.loads(data)
            point = request["position"]
            if type(request["revision"]) is not int or request["revision"] != window.revision or len(point) != 3 or any(
                    isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in point):
                return
        except (ValueError, TypeError, KeyError):
            return
        window.canvas_results.inspect_at(name, point)

    @Slot(str, bool)
    def select_many(self, data, extend):
        window = self.view.window
        if window.view is not self.view or window.mode != "select" or getattr(window.project, "dimension", "2D") != "3D":
            return
        try:
            selections = json.loads(data)
            if not isinstance(selections, list) or any(not isinstance(item, list) or len(item) != 2
                    or item[0] not in ("nodes", "members", "surfaces") or not isinstance(item[1], str)
                    or item[1] not in getattr(window.project, item[0]) for item in selections):
                return
        except (ValueError, TypeError):
            return
        window.select_many([*window.selections, *selections] if extend else selections)

    @Slot(str)
    def draw(self, data):
        window = self.view.window
        try:
            points = json.loads(data)
            if (window.mode != "draw" or len(points) != 2 or any(len(p) != 3 for p in points)
                    or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for p in points for v in p)):
                return
        except (ValueError, TypeError):
            return
        window.edit("Draw 3D member", lambda p: p.add_member(*points))

    @Slot()
    def move_unavailable(self):
        if self.view.window.view is self.view:
            self.view.window.statusBar().showMessage("Move nodes: the work plane is edge-on. Choose a different camera view.")

    @Slot(str)
    def move_node(self, data):
        window = self.view.window
        try:
            request = json.loads(data)
            if (window.view is not self.view or window.mode != "select" or not self.view.move_nodes.isChecked()
                    or self.view.box_select.isChecked() or getattr(window.project, "dimension", "2D") != "3D"
                    or not isinstance(request, dict) or set(request) != {"node", "start", "target", "plane", "revision"}
                    or type(request["revision"]) is not int or request["revision"] != window.revision
                    or request["plane"] not in ("XY", "XZ", "YZ") or request["plane"] != self.view.plane.currentText()
                    or not isinstance(request["node"], str) or request["node"] not in window.project.nodes
                    or not window.entity_visible("nodes", request["node"])):
                return
            start, target = request["start"], request["target"]
            if any(not isinstance(point, list) or len(point) != 3 or any(isinstance(value, bool)
                   or not isinstance(value, (int, float)) or not math.isfinite(value) for value in point) for point in (start, target)):
                return
            original = window.project.nodes[request["node"]].coords
            axis = {"XY": 2, "XZ": 1, "YZ": 0}[request["plane"]]
            if (any(abs(value - current) > 1e-8 for value, current in zip(start, original))
                    or target[axis] != original[axis]
                    or any(abs(value - round(value / window.project.grid) * window.project.grid) > 1e-8
                           and not (index == 1 and window.project.snap_levels and any(abs(value-y) <= 1e-8 for y in window.project.levels.values()))
                           for index, value in enumerate(target) if index != axis)):
                return
            def mutate(project):
                node = project.nodes[request["node"]]
                node.x, node.y, node.z = target
            window.edit("Move 3D node", mutate)
            if window.revision != request["revision"]:
                window.select(("nodes", request["node"]))
        except (ValueError, TypeError, OverflowError):
            return
        finally:
            self.view.redraw()

    @Slot(float, float, float)
    def coordinates(self, x, y, z):
        units = self.view.window.project.units
        self.view.window.coordinates.setText("   ".join(f"{axis} {units.to_display(value, 'length'):.5g} {units.length}"
                                                        for axis, value in zip("XYZ", (x, y, z))))


def web_view_class():
    try:
        from PySide6.QtWebEngineWidgets import QWebEngineView
    except ImportError as error:
        # Some Conda hosts preload an older Brotli common library than Qt's decoder.
        if not sys.platform.startswith("linux") or "BrotliSharedDictionaryDestroyInstance" not in str(error):
            raise
        import ctypes
        library = Path("/lib/x86_64-linux-gnu/libbrotlicommon.so.1")
        if not library.exists():
            raise
        ctypes.CDLL(str(library), mode=ctypes.RTLD_GLOBAL)
        from PySide6.QtWebEngineWidgets import QWebEngineView
    return QWebEngineView


class SpatialView(QWidget):
    def __init__(self, window):
        super().__init__(window)
        self.window, self.ready = window, False
        self.pending_fit = True
        self.pending_focus = None
        self.setObjectName("spatial_view")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(6, 4, 6, 4)
        self.plane = QComboBox()
        self.plane.addItems(["XY", "XZ", "YZ"])
        self.plane.setToolTip("Member drawing work plane")
        from .app import unit_number
        self.offset = unit_number(0, window.project.units, "length")
        self.offset.setToolTip("Work plane offset along its perpendicular global axis")
        self.offset.setMaximumWidth(125)
        self.orientation = QComboBox()
        self.orientation.addItems(["Isometric", "Front XY", "Top XZ", "Right YZ", "Back XY", "Bottom XZ", "Left YZ", "Orbit"])
        self.orientation.model().item(7).setEnabled(False)
        self.orientation.setToolTip("Camera orientation")
        self.labels = QCheckBox("Labels")
        self.labels.setChecked(True)
        self.labels.setToolTip("Context labels, including names, loads and local axes. Numerical diagram labels have separate controls.")
        self.axes = QCheckBox("Local axes")
        toolbar.addWidget(QLabel("Plane"))
        toolbar.addWidget(self.plane)
        self.offset_label = QLabel(window.project.units.length)
        toolbar.addWidget(self.offset_label)
        toolbar.addWidget(self.offset)
        toolbar.addWidget(self.orientation)
        toolbar.addWidget(self.labels)
        toolbar.addWidget(self.axes)
        toolbar.addStretch()
        add = QToolButton()
        add.setIcon(window.standard_icon(window.style().StandardPixmap.SP_FileDialogNewFolder))
        add.setToolTip("Add node by XYZ coordinates")
        add.clicked.connect(window.add_spatial_node)
        toolbar.addWidget(add)
        layout.addLayout(toolbar)
        results = QHBoxLayout()
        results.setContentsMargins(6, 4, 6, 4)
        results.addWidget(QLabel("Result"))
        self.diagram = QComboBox()
        self.diagram.addItem("None", None)
        for label, kind in zip(LABELS[:6], QUANTITIES[:6]):
            self.diagram.addItem(label, kind)
        self.diagram.setToolTip("Whole-frame member results in local solver axes")
        results.addWidget(self.diagram)
        from .app import number
        self.diagram_scale = number(1., .05, 10., 2)
        self.diagram_scale.setSingleStep(.1)
        self.diagram_scale.setSuffix("x")
        self.diagram_scale.setMaximumWidth(100)
        self.diagram_scale.setToolTip("Diagram height relative to automatic scaling")
        results.addWidget(QLabel("Scale"))
        results.addWidget(self.diagram_scale)
        self.diagram_values = QCheckBox("End values")
        self.diagram_values.setChecked(True)
        self.diagram_values.setToolTip("Diagram ordinates at member ends, independent of sampled-extrema labels.")
        self.diagram_extrema = QCheckBox("Sampled extrema")
        self.diagram_extrema.setChecked(True)
        self.diagram_extrema.setToolTip("Minimum/maximum of the plotted samples; an extremum can also be at an end.")
        self.diagram_ids = QCheckBox("Node/member IDs")
        self.diagram_ids.setChecked(True)
        self.diagram_ids.setToolTip("Node/member names when Labels is enabled; also names on diagram ordinates. Load descriptions follow Loads/Labels.")
        self.show_loads = QCheckBox("Loads")
        self.show_loads.setChecked(True)
        results.addWidget(self.show_loads)
        self.show_supports = QCheckBox("Supports")
        self.show_supports.setChecked(True)
        self.show_supports.setToolTip("Show global rigid-restraint and bilateral support-spring symbols")
        results.addWidget(self.show_supports)
        self.box_select = QCheckBox("Box select")
        self.box_select.setToolTip("Drag in Select mode. Left-to-right: enclosed; right-to-left: crossing. Ctrl adds. Shift-drag also starts a box.")
        self.box_select.toggled.connect(self.redraw)
        results.addWidget(self.box_select)
        self.move_nodes = QCheckBox("Move nodes")
        self.move_nodes.setToolTip("Select mode: drag a node in the chosen XY/XZ/YZ plane through its original position; grid snapping; Escape cancels. Drawing offset is not used.")
        self.move_nodes.toggled.connect(lambda checked: self.box_select.setChecked(False) if checked else None)
        self.box_select.toggled.connect(lambda checked: self.move_nodes.setChecked(False) if checked else None)
        self.move_nodes.toggled.connect(self.redraw)
        results.addWidget(self.move_nodes)
        results.addStretch()
        self.export_button = QToolButton()
        self.export_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DialogSaveButton))
        self.export_button.setToolTip("Export current 3D view as PNG")
        self.export_button.clicked.connect(self.export_image)
        results.addWidget(self.export_button)
        layout.addLayout(results)
        labels = QHBoxLayout()
        labels.setContentsMargins(6, 0, 6, 4)
        for control in (self.diagram_ids, self.diagram_values, self.diagram_extrema):
            labels.addWidget(control)
        labels.addStretch()
        layout.addLayout(labels)
        self.diagram.currentIndexChanged.connect(self.redraw)
        self.diagram_scale.valueChanged.connect(self.redraw)
        self.diagram_values.toggled.connect(self.redraw)
        self.diagram_extrema.toggled.connect(self.redraw)
        self.diagram_ids.toggled.connect(self.redraw)
        self.show_loads.toggled.connect(self.redraw)
        self.show_supports.toggled.connect(self.redraw)
        self.diagram.setEnabled(False)
        self.diagram_scale.setEnabled(False)
        self.diagram_values.setEnabled(False)
        self.diagram_extrema.setEnabled(False)
        self.export_button.setEnabled(False)
        self.web = None
        self.failure_panel = QWidget()
        self.failure_panel.setObjectName("spatial_render_failure")
        failure_layout = QVBoxLayout(self.failure_panel)
        failure_layout.addStretch()
        self.failure_message = QLabel()
        self.failure_message.setTextFormat(Qt.TextFormat.PlainText)
        self.failure_message.setWordWrap(True)
        failure_layout.addWidget(self.failure_message)
        recovery = QPushButton(self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload), "Use Software Rendering on Restart")
        recovery.setObjectName("spatial_software_restart")
        recovery.clicked.connect(lambda: window.set_graphics_mode("software"))
        failure_layout.addWidget(recovery)
        failure_layout.addStretch()
        self.failure_panel.hide()
        layout.addWidget(self.failure_panel)
        if os.environ.get("PYNITEGUI_NO_WEBENGINE") == "1":
            layout.addWidget(QLabel("3D viewport disabled for automated widget tests."))
            return
        try:
            self.web = web_view_class()(self)
            from PySide6.QtWebChannel import QWebChannel
            from PySide6.QtWebEngineCore import QWebEngineSettings
            self.web.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
            self.channel = QWebChannel(self.web.page())
            self.bridge = Bridge(self)
            self.channel.registerObject("bridge", self.bridge)
            self.web.page().setWebChannel(self.channel)
            self.web.page().renderProcessTerminated.connect(lambda status, code: self.render_failure(f"The 3D rendering process stopped (code {code})."))
            self.web.setUrl(QUrl.fromLocalFile(str(Path(__file__).parent / "viewport3d" / "index.html")))
            layout.addWidget(self.web)
        except ImportError as error:
            label = QLabel("3D rendering requires the Qt WebEngine component.\n" + str(error))
            label.setWordWrap(True)
            layout.addWidget(label)
        self.plane.currentTextChanged.connect(self.redraw)
        self.offset.valueChanged.connect(self.redraw)
        self.orientation.currentIndexChanged.connect(lambda: self.call("orient", self.orientation.currentIndex()))
        self.labels.toggled.connect(self.redraw)
        self.axes.toggled.connect(self.redraw)

    def render_failure(self, message):
        self.ready = False
        self.export_button.setEnabled(False)
        self.failure_message.setText("3D graphics could not start or were interrupted.\n\n" + str(message)[:600])
        self.failure_panel.show()
        if self.web:
            self.web.hide()

    def call(self, method, value=None):
        if self.web and self.ready:
            arguments = "" if value is None else json.dumps(value, allow_nan=False)
            self.web.page().runJavaScript(f"window.pyniteViewer.{method}({arguments});")

    def redraw(self, *unused):
        if getattr(self.window.project, "dimension", "2D") != "3D":
            return
        payload = viewport_payload(self.window)
        self.diagram.setEnabled(self.window.result is not None)
        self.diagram_scale.setEnabled(payload["diagram"] is not None)
        self.diagram_values.setEnabled(payload["diagram"] is not None)
        self.diagram_extrema.setEnabled(payload["diagram"] is not None)
        self.export_button.setEnabled(self.ready and self.web is not None)
        self.box_select.setEnabled(self.window.mode == "select")
        self.move_nodes.setEnabled(self.window.mode == "select")
        from .app import unit_value
        units = self.window.project.units
        previous = self.offset.property("unit_system")
        if previous is not None and previous != units.key:
            from .units import UNIT_SYSTEMS
            canonical = unit_value(self.offset, UNIT_SYSTEMS[previous])
            self.offset.blockSignals(True)
            self.offset.setValue(units.to_display(canonical, "length"))
            self.offset.setProperty("original_value", canonical)
            self.offset.setProperty("initial_value", self.offset.value())
            self.offset.blockSignals(False)
        self.offset.setProperty("unit_system", units.key)
        self.offset_label.setText(units.length)
        payload.update(plane=self.plane.currentText(), offset=unit_value(self.offset, units), labels=self.labels.isChecked(), localAxes=self.axes.isChecked(), boxSelect=self.box_select.isChecked(), moveNodes=self.move_nodes.isChecked())
        self.call("update", payload)
        if self.pending_focus is not None:
            session, revision, bounds = self.pending_focus
            if (session, revision) != (self.window.project_session, self.window.revision):
                self.pending_focus = None
                self.pending_fit = True
            elif self.ready:
                self.pending_focus = None
                self.pending_fit = False
                self.call("focus", bounds)
        if self.pending_fit and self.ready:
            self.pending_fit = False
            self.call("fit")

    def export_image(self):
        if not self.ready or not self.web:
            return
        filename, _ = QFileDialog.getSaveFileName(self, "Export 3D View", "frame-3d.png", "PNG Image (*.png)")
        if not filename:
            return
        if not filename.lower().endswith(".png"):
            filename += ".png"
        self.web.page().runJavaScript("window.pyniteViewer.exportImage();", lambda data: self.save_image(filename, data))

    def save_image(self, filename, data):
        try:
            if not isinstance(data, str) or not data.startswith("data:image/png;base64,"):
                raise ValueError("The 3D renderer did not return an image.")
            image = QImage.fromData(base64.b64decode(data.split(",", 1)[1], validate=True), "PNG")
            if image.isNull() or not image.save(filename, "PNG"):
                raise ValueError("Could not save the PNG image to the selected location.")
        except (ValueError, OSError) as error:
            QMessageBox.warning(self, "Image Export", str(error))

    def focus_bounds(self, bounds):
        self.pending_focus = (self.window.project_session, self.window.revision, bounds)
        self.pending_fit = False
        self.redraw()

    def fit(self):
        self.pending_focus = None
        self.pending_fit = True
        self.redraw()

    def cancel(self):
        self.call("cancel")

    def setDragMode(self, mode):
        self.redraw()

    def setBackgroundBrush(self, brush):
        pass

    def viewport(self):
        return self.web or self
