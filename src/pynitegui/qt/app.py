"""Qt desktop editor for planar and spatial PyNite frames."""
import math
import sys
import uuid
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QPointF, QRect, QRectF, QSize, Qt, QThread, QTimer, QStandardPaths, QSettings
from PySide6.QtGui import QAction, QActionGroup, QColor, QIcon, QPainter, QPainterPath, QPen, QUndoCommand, QUndoStack
from PySide6.QtWidgets import (
    QApplication, QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDockWidget,
    QDoubleSpinBox, QFileDialog, QFormLayout, QGraphicsItem, QGraphicsScene, QGraphicsSimpleTextItem, QGraphicsView,
    QLabel, QMainWindow, QMessageBox, QProgressBar, QPushButton, QToolButton,
    QRubberBand, QScrollArea, QStyle, QTableWidget, QTableWidgetItem, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget, QStackedWidget, QMenu,
)

from .analysis_jobs import AnalysisWorker, CANCELLED
from .annotations import combination_loads, load_label as annotation_load_label, support_label, support_geometry, spring_geometry, release_geometry, moment_geometry
from .model import Load, Project
from .units import UNIT_SYSTEMS
from .theme import colors, configure_theme, theme_name


def number(value, minimum=-1e9, maximum=1e9, decimals=4):
    widget = QDoubleSpinBox()
    widget.setRange(minimum, maximum)
    widget.setDecimals(decimals)
    widget.setValue(value)
    widget.setKeyboardTracking(False)
    return widget


def unit_number(value, units, quantity, minimum=-1e9, maximum=1e9, decimals=6):
    widget = number(units.to_display(value, quantity), units.to_display(minimum, quantity),
                    units.to_display(maximum, quantity), decimals)
    widget.setProperty("quantity", quantity)
    widget.setProperty("original_value", value)
    widget.setProperty("initial_value", widget.value())
    return widget


def unit_value(widget, units, quantity=None):
    quantity = quantity or widget.property("quantity")
    if quantity == widget.property("quantity") and widget.value() == widget.property("initial_value"):
        return widget.property("original_value")
    return units.from_display(widget.value(), quantity)


def load_directions(is_member, kind):
    choices = ["FY", "FX", "Angle"] if kind == "distributed" else ["FY", "FX", "MZ", "Angle"]
    return choices + (["Local x", "Local y", "Local angle"] if is_member else [])


def component_preview(project, load):
    units = project.units
    quantity = "intensity" if load.kind == "distributed" else "force"
    start, end = dict(load.components(project)), dict(load.components(project, load.end_magnitude))
    lines = []
    for direction in ("FX", "FY"):
        value = f"{units.to_display(start.get(direction, 0), quantity):.6g}"
        if load.kind == "distributed":
            value += f" to {units.to_display(end.get(direction, 0), quantity):.6g}"
        lines.append(f"{direction} {value} {getattr(units, quantity)}")
    return "\n".join(lines)


def load_symbol(project, load, magnitude):
    if load.direction == "Angle" or load.direction.startswith("Local"):
        return "Angle", magnitude, load.resolved_angle(project)
    return load.direction, magnitude


def deformation_paths(project, result, straight=False):
    paths = []
    for member in project.members.values():
        a, b = project.nodes[member.start], project.nodes[member.end]
        if straight or member.kind == 'truss':
            paths.append([(a.x, a.y, *result.displacements[member.start][:2]),
                          (b.x, b.y, *result.displacements[member.end][:2])])
            continue
        length = math.hypot(b.x - a.x, b.y - a.y)
        solver_member = result.solver.members[member.name]
        axes = solver_member.T()[:3, :3]
        points = []
        for index in range(41):
            t = index / 40
            dx = solver_member.deflection("dx", t * length, result.combination)
            dy = solver_member.deflection("dy", t * length, result.combination)
            ux = axes[0, 0] * dx + axes[1, 0] * dy
            uy = axes[0, 1] * dx + axes[1, 1] * dy
            points.append((a.x + t * (b.x - a.x), a.y + t * (b.y - a.y), ux, uy))
        paths.append(points)
    return paths


class Edit(QUndoCommand):
    def __init__(self, window, title, before, after):
        super().__init__(title)
        self.window, self.before, self.after = window, before, after

    def redo(self):
        self.window.replace_project(self.after)

    def undo(self):
        self.window.replace_project(self.before)


class EngineeringSymbol(QGraphicsItem):
    def __init__(self, kind, value=None, length=38, highlighted=False):
        super().__init__()
        self.kind, self.value, self.length = kind, value, length
        self.highlighted = highlighted
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)
        self.setZValue(2)

    def boundingRect(self):
        return QRectF(-46, -46, 92, 92)

    def paint(self, painter, option, widget=None):
        c = colors()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(c["accent"] if self.highlighted else c["support"] if self.kind in ("support", "spring") else c["load"]), 1.8))
        if self.kind == "hinge":
            painter.setPen(QPen(QColor(c["highlight"] if theme_name() == "light" else c["accent"]), 1.8))
            painter.setBrush(QColor(c["canvas"]))
            dx, dy = self.value
            painter.drawEllipse(QPointF(dx * 9, dy * 9), 4, 4)
            return
        if self.kind in ("support", "spring", "release"):
            if self.kind == "support":
                support = self.value[0] if isinstance(self.value, tuple) else self.value
                geometry = support_geometry(support, self.value[1:] if isinstance(self.value, tuple) else (),
                                            self.value[1] if support == "inclined" else 0.)
            elif self.kind == "spring":
                geometry = spring_geometry(self.value)
            else:
                painter.setPen(QPen(QColor(c["accent"]), 1.8))
                geometry = release_geometry(self.value[:2], *self.value[2:])
            paths, circles = geometry
            for path in paths:
                for start, end in zip(path, path[1:]):
                    painter.drawLine(QPointF(*start), QPointF(*end))
            for x, y, radius in circles:
                painter.drawEllipse(QPointF(x, y), radius, radius)
        else:
            direction, magnitude = self.value[:2]
            sign = 1 if magnitude >= 0 else -1
            if direction == "MZ":
                for path in moment_geometry(magnitude)[0]:
                    for start, end in zip(path, path[1:]):
                        painter.drawLine(QPointF(*start), QPointF(*end))
                return
            dx, dy = (sign, 0) if direction == "FX" else (0, -sign)
            if direction == "Angle":
                angle = math.radians(self.value[2])
                dx, dy = sign * math.cos(angle), -sign * math.sin(angle)
            head = min(9, self.length * 0.5)
            width = head * 4 / 9
            painter.drawLine(QPointF(-dx * self.length, -dy * self.length), QPointF(0, 0))
            painter.drawLine(QPointF(0, 0), QPointF(-dx * head + dy * width, -dy * head - dx * width))
            painter.drawLine(QPointF(0, 0), QPointF(-dx * head - dy * width, -dy * head + dx * width))


class StructureView(QGraphicsView):
    def __init__(self, window):
        super().__init__(QGraphicsScene(window), window)
        self.window = window
        self.start = None
        self.preview = None
        self.drag_node = None
        self.drag_items = []
        self.box_origin = None
        self.rubber_band = QRubberBand(QRubberBand.Shape.Rectangle, self.viewport())
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setMouseTracking(True)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setBackgroundBrush(QColor(colors()["canvas"]))
        self.setSceneRect(-120, -360, 720, 600)
        self.setDragMode(QGraphicsView.DragMode.NoDrag)

    def drawBackground(self, painter, rect):
        super().drawBackground(painter, rect)
        spacing = self.window.project.grid
        while spacing * abs(self.transform().m11()) < 15:
            spacing *= 2
        painter.setPen(QPen(QColor(colors()["grid"]), 0))
        x = math.floor(rect.left() / spacing) * spacing
        while x <= rect.right():
            painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
            x += spacing
        y = math.floor(rect.top() / spacing) * spacing
        while y <= rect.bottom():
            painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
            y += spacing
        painter.setPen(QPen(QColor(colors()["axis"]), 0))
        painter.drawLine(QPointF(0, rect.top()), QPointF(0, rect.bottom()))
        painter.drawLine(QPointF(rect.left(), 0), QPointF(rect.right(), 0))

    def hit(self, point):
        tolerance = 10 / max(abs(self.transform().m11()), 1e-6)
        project = self.window.project
        nodes = [(math.hypot(n.x - point.x(), -n.y - point.y()), name) for name, n in project.nodes.items() if self.window.entity_visible("nodes", name)]
        if nodes:
            distance, name = min(nodes)
            if distance < tolerance:
                return "nodes", name
        best = (tolerance, None)
        for name, member in project.members.items():
            if not self.window.entity_visible("members", name):
                continue
            a, b = project.nodes[member.start], project.nodes[member.end]
            dx, dy = b.x - a.x, b.y - a.y
            t = max(0, min(1, ((point.x() - a.x) * dx + (-point.y() - a.y) * dy) / (dx * dx + dy * dy)))
            distance = math.hypot(point.x() - a.x - t * dx, -point.y() - a.y - t * dy)
            if distance < best[0]:
                best = distance, name
        return ("members", best[1]) if best[1] else None

    def snapped(self, point):
        hit = self.hit(point)
        if hit and hit[0] == "nodes":
            node = self.window.project.nodes[hit[1]]
            return node.x, node.y
        grid = self.window.project.grid
        from .organization import snap_elevation
        return round(point.x() / grid) * grid, snap_elevation(self.window.project, -point.y())

    def cancel(self):
        self.box_origin = None
        self.rubber_band.hide()
        self.start = None
        self.drag_node = None
        for item in self.drag_items:
            self.scene().removeItem(item)
        self.drag_items.clear()
        if self.preview is not None:
            self.scene().removeItem(self.preview)
            self.preview = None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            self.cancel()
            return
        if event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return
        point = self.mapToScene(event.position().toPoint())
        if self.window.mode == "pan":
            super().mousePressEvent(event)
        elif self.window.mode == "draw":
            xy = self.snapped(point)
            if self.start is None:
                self.start = xy
                self.preview = self.scene().addLine(xy[0], -xy[1], xy[0], -xy[1], QPen(QColor(colors()["accent"]), 0, Qt.PenStyle.DashLine))
            else:
                start = self.start
                self.cancel()
                self.window.edit("Add member", lambda project: project.add_member(start, xy))
        else:
            hit = self.hit(point)
            additive = bool(event.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier))
            if hit:
                if hit[0] == "members" and not additive and self.window.result is not None:
                    self.window.canvas_results.inspect_at(hit[1], (point.x(), -point.y()), redraw=False)
                if additive:
                    selections = list(self.window.selections)
                    if hit in selections:
                        selections.remove(hit)
                    else:
                        selections.append(hit)
                    self.window.select_many(selections)
                else:
                    self.window.select(hit)
            if not hit:
                self.box_origin = event.position().toPoint()
                self.box_previous = list(self.window.selections) if additive else []
                self.rubber_band.setGeometry(QRect(self.box_origin, self.box_origin))
                self.rubber_band.show()
            elif hit[0] == "nodes" and not additive:
                self.drag_node = hit[1]
                self.drag_origin = event.position().toPoint()
                self.drag_target = None

    def mouseMoveEvent(self, event):
        point = self.mapToScene(event.position().toPoint())
        x, y = self.snapped(point)
        units = self.window.project.units
        self.window.coordinates.setText(f"X {units.to_display(x, 'length'):g} {units.length}   Y {units.to_display(y, 'length'):g} {units.length}")
        if self.box_origin is not None:
            self.rubber_band.setGeometry(QRect(self.box_origin, event.position().toPoint()).normalized())
            return
        if self.preview is not None:
            self.preview.setLine(self.start[0], -self.start[1], x, -y)
        if self.drag_node and (event.position().toPoint() - self.drag_origin).manhattanLength() >= QApplication.startDragDistance():
            self.drag_target = x, y
            for item in self.drag_items:
                self.scene().removeItem(item)
            self.drag_items.clear()
            pen = QPen(QColor(colors()["accent"]), 0, Qt.PenStyle.DashLine)
            for member in self.window.project.members.values():
                if self.drag_node in (member.start, member.end) and self.window.entity_visible("members", member.name):
                    other = self.window.project.nodes[member.end if member.start == self.drag_node else member.start]
                    self.drag_items.append(self.scene().addLine(other.x, -other.y, x, -y, pen))
            dot = self.scene().addEllipse(-4, -4, 8, 8, QPen(QColor(colors()["accent"])), QColor(colors()["canvas"]))
            dot.setFlag(dot.GraphicsItemFlag.ItemIgnoresTransformations)
            dot.setPos(x, -y)
            self.drag_items.append(dot)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.box_origin is not None:
            rectangle = QRect(self.box_origin, event.position().toPoint()).normalized()
            previous = self.box_previous
            self.cancel()
            if rectangle.width() + rectangle.height() >= QApplication.startDragDistance():
                area = self.mapToScene(rectangle).boundingRect()
                self.window.select_many([*previous, *self.in_rectangle(area)])
            else:
                self.window.select_many(previous)
            return
        if event.button() == Qt.MouseButton.LeftButton and self.drag_node:
            name, target = self.drag_node, self.drag_target
            self.cancel()
            if target is not None:
                def move(project):
                    project.nodes[name].x, project.nodes[name].y = target
                self.window.edit(f"Move {name}", move)
            return
        super().mouseReleaseEvent(event)

    def in_rectangle(self, area):
        project = self.window.project
        selections = [("nodes", name) for name, node in project.nodes.items()
                      if self.window.entity_visible("nodes", name) and area.contains(QPointF(node.x, -node.y))]
        boundary = QPainterPath()
        boundary.addRect(area)
        for name, member in project.members.items():
            if not self.window.entity_visible("members", name):
                continue
            a, b = project.nodes[member.start], project.nodes[member.end]
            start, end = QPointF(a.x, -a.y), QPointF(b.x, -b.y)
            segment = QPainterPath(start)
            segment.lineTo(end)
            if area.contains(start) or area.contains(end) or boundary.intersects(segment):
                selections.append(("members", name))
        return selections

    def wheelEvent(self, event):
        factor = 1.2 if event.angleDelta().y() > 0 else 1 / 1.2
        scale = abs(self.transform().m11()) * factor
        if 0.02 <= scale <= 100:
            self.scale(factor, factor)

    def fit(self):
        self.cancel()
        rect = self.scene().itemsBoundingRect() if self.window.project.nodes or self.window.geometry_preview is not None else QRectF(-24, -180, 480, 360)
        rect = rect.adjusted(-48, -48, 48, 48)
        self.setSceneRect(rect.adjusted(-rect.width(), -rect.height(), rect.width(), rect.height()))
        self.fitInView(rect, Qt.AspectRatioMode.KeepAspectRatio)
        self.redraw()

    def focus_bounds(self, bounds):
        self.cancel()
        low, high = bounds
        rect = QRectF(low[0], -high[1], high[0]-low[0], high[1]-low[1])
        self.setSceneRect(self.sceneRect().united(rect))
        self.fitInView(rect, Qt.AspectRatioMode.KeepAspectRatio)
        self.redraw()

    def label(self, text, x, y, color=None, offset=(7, 7)):
        item = self.scene().addSimpleText(text)
        item.setBrush(QColor(color or colors()["label"]))
        item.setFlag(item.GraphicsItemFlag.ItemIgnoresTransformations)
        item.setPos(x, -y)
        item.setTransformOriginPoint(0, 0)
        # Offset is in screen units because the item ignores the view transform.
        from PySide6.QtGui import QTransform
        item.setTransform(QTransform.fromTranslate(*offset))
        return item

    def redraw(self):
        self.cancel()
        scene, project = self.scene(), self.window.project
        c = colors()
        units = project.units
        scene.clear()
        selected = set(self.window.selections)
        for name, member in project.members.items():
            if not self.window.entity_visible("members", name):
                continue
            a, b = project.nodes[member.start], project.nodes[member.end]
            pen = QPen(QColor(c["accent"] if ("members", name) in selected else c["member"]), 3)
            if self.window.result is not None and not self.window.result.solver.members[name].active[self.window.result.combination] and ('members',name) not in selected:
                pen.setColor(QColor(c['muted']))
            pen.setCosmetic(True)
            if member.kind == "truss":
                pen.setStyle(Qt.PenStyle.DashLine)
            scene.addLine(a.x, -a.y, b.x, -b.y, pen)
            length = math.hypot(b.x - a.x, b.y - a.y)
            release_start, release_end = member.moment_releases
            for released, node, sign in ((release_start, a, 1), (release_end, b, -1)):
                if released:
                    symbol = EngineeringSymbol("hinge", (sign * (b.x - a.x) / length, -sign * (b.y - a.y) / length))
                    symbol.setToolTip(f"{name}: local RZ moment released")
                    scene.addItem(symbol)
                    symbol.setPos(node.x, -node.y)
            for flags, node, sign in zip(member.end_releases, (a, b), (1, -1)):
                if any(flags[:2]):
                    symbol = EngineeringSymbol("release", (sign * (b.x - a.x) / length, -sign * (b.y - a.y) / length, *flags[:2]))
                    symbol.setToolTip(f"{name}: local " + ", ".join(label for label, released in zip(("DX", "DY", "RZ"), flags) if released) + " released")
                    scene.addItem(symbol)
                    symbol.setPos(node.x, -node.y)
            self.label(name, (a.x + b.x) / 2, (a.y + b.y) / 2, offset=(4, 8))
        from .joint_springs import payload as spring_payload
        for spring in spring_payload(self.window):
            from PySide6.QtGui import QPainterPath
            points=spring['points'];path=QPainterPath(QPointF(points[0][0],-points[0][1]))
            for point in points[1:]:path.lineTo(point[0],-point[1])
            pen=QPen(QColor(c['support'] if spring['active'] else c['muted']),2);pen.setCosmetic(True)
            if not spring['active']:pen.setStyle(Qt.PenStyle.DashLine)
            item=scene.addPath(path,pen);item.setToolTip(spring['name']+' | Joint spring; edit in Tools > Joint Springs')
            middle=points[len(points)//2];self.label(spring['name'],middle[0],middle[1],offset=(4,8))
        for name, node in project.nodes.items():
            if not self.window.entity_visible("nodes", name):
                continue
            color = QColor(c["accent"] if ("nodes", name) in selected else c["member"])
            dot = scene.addEllipse(-4, -4, 8, 8, QPen(QColor(c["base"])), color)
            dot.setFlag(dot.GraphicsItemFlag.ItemIgnoresTransformations)
            dot.setPos(node.x, -node.y)
            self.label(name, node.x, node.y, offset=(-30, -25) if node.spring_rz else (8, -22))
            if node.support == "inclined" or any(node.restraints):
                symbol = EngineeringSymbol("support", ("inclined", node.support_angle) if node.support == "inclined" else ("custom", *node.restraints) if node.support == "custom" else node.support)
                symbol.setToolTip(support_label(project, node))
                scene.addItem(symbol)
                symbol.setPos(node.x, -node.y)
            if any(node.springs):
                symbol = EngineeringSymbol("spring", node.springs)
                symbol.setToolTip(support_label(project, node))
                scene.addItem(symbol)
                symbol.setPos(node.x, -node.y)
        occupied = [item.deviceTransform(self.viewportTransform()).mapRect(item.boundingRect())
                    for item in scene.items() if isinstance(item, QGraphicsSimpleTextItem)]
        def load_label(text, x, y, highlighted=False):
            from PySide6.QtGui import QTransform
            item = self.label(text, x, y, c["accent"] if highlighted else c["load"], (8, -52))
            offset = -52
            obstacles = occupied + [symbol.deviceTransform(self.viewportTransform()).mapRect(symbol.boundingRect())
                                    for symbol in scene.items() if isinstance(symbol, EngineeringSymbol) and symbol.kind == "load"]
            while True:
                rect = item.deviceTransform(self.viewportTransform()).mapRect(item.boundingRect()).adjusted(-2, -2, 2, 2)
                if not any(rect.intersects(previous) for previous in obstacles):
                    occupied.append(rect)
                    break
                offset -= item.boundingRect().height() + 4
                item.setTransform(QTransform.fromTranslate(8, offset))
        loads = combination_loads(project, self.window.result) if self.window.result is not None else (*project.loads.values(), *project.self_weight_loads())
        for definition in loads:
            if not self.window.load_visible(definition):
                continue
            load = definition
            highlighted = definition.name in project.loads and ("loads", definition.name) in selected
            if load.target in project.nodes:
                node = project.nodes[load.target]
                x, y = node.x, node.y
            else:
                member = project.members[load.target]
                a, b = project.nodes[member.start], project.nodes[member.end]
                x, y = a.x + (b.x - a.x) * load.position, a.y + (b.y - a.y) * load.position
            if load.kind == "distributed":
                maximum = max(abs(load.magnitude), abs(load.end_magnitude), 1e-12)
                for index in range(9):
                    ratio = index / 8
                    fraction = load.position + ratio * (load.end_position - load.position)
                    intensity = load.magnitude + ratio * (load.end_magnitude - load.magnitude)
                    if abs(intensity) < maximum * 1e-8:
                        continue
                    symbol = EngineeringSymbol("load", load_symbol(project, load, intensity), 38 * abs(intensity) / maximum, highlighted=highlighted)
                    scene.addItem(symbol)
                    symbol.setPos(a.x + (b.x - a.x) * fraction, -a.y - (b.y - a.y) * fraction)
                midpoint = (load.position + load.end_position) / 2
                x, y = a.x + (b.x - a.x) * midpoint, a.y + (b.y - a.y) * midpoint
                load_label(annotation_load_label(project, load), x, y, highlighted)
                continue
            symbol = EngineeringSymbol("load", load_symbol(project, load, load.magnitude), highlighted=highlighted)
            scene.addItem(symbol)
            symbol.setPos(x, -y)
            load_label(annotation_load_label(project, load), x, y, highlighted)
        visible = bool(self.window.result and self.window.deformed_action.isChecked())
        self.window.deformation_shape.setEnabled(visible)
        self.window.deformation_mode.setEnabled(visible)
        self.window.deformation_scale.setEnabled(visible and self.window.deformation_mode.currentData() == "custom")
        self.window.deformation_scale_action.setVisible(self.window.deformation_mode.currentData() == "custom")
        self.window.deformation_peak.setVisible(visible)
        if visible:
            straight = self.window.deformation_shape.currentData() == "straight"
            paths = deformation_paths(project, self.window.result, straight)
            paths = [path for name, path in zip(project.members, paths) if self.window.entity_visible("members", name)]
            for spring in project.joint_springs.values():
                if all(self.window.entity_visible("nodes", n) for n in (spring.start, spring.end)):
                    a, b = project.nodes[spring.start], project.nodes[spring.end]
                    paths.append([(a.x, a.y, *self.window.result.displacements[spring.start][:2]),
                                  (b.x, b.y, *self.window.result.displacements[spring.end][:2])])
            peak = max((math.hypot(ux, uy) for path in paths for _, _, ux, uy in path), default=0)
            mode = self.window.deformation_mode.currentData()
            scale = self.window.deformation_scale.value()
            if mode == "auto":
                xs = [node.x for node in project.nodes.values()]
                ys = [node.y for node in project.nodes.values()]
                span = math.hypot(max(xs) - min(xs), max(ys) - min(ys)) if xs else 0
                scale = 0.15 * span / peak if peak > 1e-12 else 1.0
            elif mode == "true":
                scale = 1.0
            label = "Nodal max (approx.)" if straight else "Max"
            self.window.deformation_peak.setText(f"Factor {scale:.6g}x | {label} {units.to_display(peak, 'length'):.6g} {units.length}")
            pen = QPen(QColor(c["load"]), 2)
            pen.setCosmetic(True)
            for path in paths:
                previous = None
                for x, y, ux, uy in path:
                    point = QPointF(x + scale * ux, -(y + scale * uy))
                    if previous is not None:
                        scene.addLine(previous.x(), previous.y(), point.x(), point.y(), pen)
                    previous = point
        if hasattr(self.window, "canvas_results"):
            self.window.canvas_results.draw_planar(self)
        from .geometry_panel import draw_planar_preview
        draw_planar_preview(self)


class MainWindow(QMainWindow):
    def __init__(self, recovery_directory=None, settings=None):
        super().__init__()
        self.settings_store = settings
        if settings is not None:
            configure_theme(QApplication.instance(), settings.value("theme", "light"))
        self.recovery = None
        self.recovery_error = None
        self.last_autosave = None
        if recovery_directory is not None:
            from .recovery import RecoveryStore
            try:
                self.recovery = RecoveryStore(recovery_directory)
            except OSError as error:
                self.recovery_error = str(error)
        self.project = Project()
        self.saved = self.project.to_dict()
        self.path = None
        self.selected = None
        self.mode = "select"
        self.result = None
        self.revision = 0
        self.mcp_mode = False
        self.geometry_preview = None
        self.project_session = uuid.uuid4().hex
        self.automation_revision = 0
        self.automation_server = self.automation_panel = None
        self.analysis_job_id = self.analysis_job_session = None
        self.analysis_error = ""
        self.analysis_remote = False
        self.thread = None
        self.worker = None
        self.analysis_cancel_requested = False
        self.analysis_automatic = False
        from .live_analysis import LiveRecalculation
        self.live_analysis = LiveRecalculation(self)
        self.close_after_analysis = False
        self.undo = QUndoStack(self)
        self.resize(1280, 820)
        self.setMinimumSize(820, 560)
        self.planar_view = StructureView(self)
        self.spatial_view = None
        self.view = self.planar_view
        self.view_stack = QStackedWidget()
        self.view_stack.addWidget(self.planar_view)
        self.setCentralWidget(self.view_stack)
        self.build_actions()
        self.build_panels()
        from .workspaces import Workspaces
        self.workspaces = Workspaces(self)
        from .help_menu import build_help_menu
        build_help_menu(self)
        self.analysis_phase = QLabel()
        self.analysis_phase.setMaximumWidth(300)
        self.analysis_progress = QProgressBar()
        self.analysis_progress.setRange(0, 0)
        self.analysis_progress.setFixedWidth(100)
        self.analysis_cancel_button = QToolButton()
        self.analysis_cancel_button.setDefaultAction(self.cancel_analysis_action)
        for widget in (self.analysis_phase, self.analysis_progress, self.analysis_cancel_button):
            self.statusBar().addPermanentWidget(widget)
            widget.hide()
        self.coordinates = QLabel()
        self.statusBar().addPermanentWidget(self.coordinates)
        self.unit_selector = QComboBox()
        self.unit_selector.setToolTip("Project display and input units")
        for key, units in UNIT_SYSTEMS.items():
            self.unit_selector.addItem(units.label, key)
        self.unit_selector.currentIndexChanged.connect(lambda: self.set_units(self.unit_selector.currentData()))
        self.statusBar().addPermanentWidget(self.unit_selector)
        self.statusBar().showMessage(f"Ready | 2D frame | {self.project.units.summary}")
        self.undo.indexChanged.connect(self.update_title)
        from .automation_mode import AutomationMode
        self.automation_mode = AutomationMode(self)
        self.mcp_mode_button = QToolButton()
        self.mcp_mode_button.setProperty("pynitegui_non_model_controls", True)
        self.mcp_mode_button.setDefaultAction(self.automation_mode.action)
        self.statusBar().addPermanentWidget(self.mcp_mode_button)
        self.refresh()
        self.view.fit()
        self.default_layout_state = self.saveState()
        self.autosave_timer = QTimer(self)
        self.autosave_timer.setInterval(30000)
        self.autosave_timer.timeout.connect(self.autosave_now)
        if self.recovery is not None:
            self.autosave_timer.start()
        elif self.recovery_error:
            QMessageBox.warning(self, "Autosave Unavailable", "The recovery directory could not be opened. Autosave is disabled for this session.\n\n" + self.recovery_error)

    def action(self, text, callback, shortcut=None, icon=None):
        action = QAction(text, self)
        action.setProperty("command_label", text)
        if shortcut:
            action.setShortcut(shortcut)
        if icon:
            fallback = {
                "document-new": QStyle.StandardPixmap.SP_FileIcon,
                "document-open": QStyle.StandardPixmap.SP_DialogOpenButton,
                "document-save": QStyle.StandardPixmap.SP_DialogSaveButton,
                "edit-delete": QStyle.StandardPixmap.SP_TrashIcon,
                "zoom-fit-best": QStyle.StandardPixmap.SP_TitleBarMaxButton,
                "media-playback-start": QStyle.StandardPixmap.SP_MediaPlay,
                "media-playback-stop": QStyle.StandardPixmap.SP_MediaStop,
                "media-seek-forward": QStyle.StandardPixmap.SP_MediaSeekForward,
            }
            action.setProperty("standard_pixmap", fallback[icon].value)
            action.setIcon(self.standard_icon(fallback[icon]))
        action.triggered.connect(callback)
        return action

    def standard_icon(self, standard):
        icon = self.style().standardIcon(standard)
        if theme_name() == "dark" and standard in (QStyle.StandardPixmap.SP_MediaPlay, QStyle.StandardPixmap.SP_MediaStop, QStyle.StandardPixmap.SP_TitleBarMaxButton):
            pixmap = icon.pixmap(24, 24)
            painter = QPainter(pixmap)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
            painter.fillRect(pixmap.rect(), QColor(colors()["text"]))
            painter.end()
            icon = QIcon(pixmap)
        return icon

    def set_theme(self, name):
        configure_theme(QApplication.instance(), name)
        if self.settings_store is not None:
            self.settings_store.setValue("theme", theme_name())

    def set_graphics_mode(self, name):
        from .graphics import graphics_mode
        name = graphics_mode(name)
        if self.settings_store is not None:
            self.settings_store.setValue("graphics", name)
        for key, action in self.graphics_actions.items():
            action.setChecked(key == name)
        QMessageBox.information(self, "3D Rendering", "Rendering changes take effect after restarting Brecon. Save your project before closing.\n\n"
                                + ("Software mode uses CPU compositing and requests a software graphics backend. Qt may choose a platform-specific WebGL driver." if name == "software" else "Automatic mode uses the default graphics backend."))

    def apply_theme(self):
        if not hasattr(self, "theme_actions"):
            return
        for key, action in self.theme_actions.items():
            action.setChecked(key == theme_name())
        for action in self.findChildren(QAction):
            tool = action.property("tool_icon")
            if tool:
                from .toolbar_icons import tool_icon
                action.setIcon(tool_icon(tool))
            standard = action.property("standard_pixmap")
            if standard is not None:
                action.setIcon(self.standard_icon(QStyle.StandardPixmap(standard)))
        from .toolbar_icons import tool_icon
        self.properties_button.setIcon(tool_icon("properties"))
        self.planar_view.setBackgroundBrush(QColor(colors()["canvas"]))
        self.view.setBackgroundBrush(QColor(colors()["canvas"]))
        self.view.redraw()
        self.view.viewport().update()
        if hasattr(self, "results_panel"):
            self.results_panel.surfaces.apply_theme()

    def build_actions(self):
        file_menu = self.menuBar().addMenu("&File")
        self.new_action = self.action("New", self.new_project, "Ctrl+N", "document-new")
        self.open_action = self.action("Open...", self.open_project, "Ctrl+O", "document-open")
        self.save_action = self.action("Save", self.save_project, "Ctrl+S", "document-save")
        for action in (self.new_action, self.open_action, self.save_action):
            file_menu.addAction(action)
        file_menu.addAction(self.action("New 3D Frame", self.new_spatial_project))
        self.convert_spatial_action = self.action("Create 3D Copy...", self.convert_spatial_project)
        file_menu.addAction(self.convert_spatial_action)
        file_menu.addAction(self.action("Save As...", lambda: self.save_project(True), "Ctrl+Shift+S"))
        from .reports import ResultExportMenu
        self.export_menu = ResultExportMenu(self, lambda: (self.project, self.result, str(self.path or "Untitled")))
        self.export_menu.setEnabled(False)
        file_menu.addMenu(self.export_menu)
        self.recent_menu = file_menu.addMenu("Recent Projects")
        self.update_recent_menu()
        file_menu.aboutToShow.connect(self.update_recent_menu)
        if self.recovery is not None:
            file_menu.addAction(self.action("Recover Autosave...", self.offer_recovery))
        file_menu.addSeparator()
        from .examples import EXAMPLES, EXAMPLE_GROUPS
        self.browse_examples_action = self.action("Browse Examples…", self.browse_examples)
        file_menu.addAction(self.browse_examples_action)
        self.examples_menu = file_menu.addMenu("Examples")
        for category, keys in EXAMPLE_GROUPS.items():
            submenu = self.examples_menu.addMenu(category)
            for key in keys:
                action = self.action(EXAMPLES[key], lambda checked=False, key=key: self.example(key))
                action.setData(key)
                submenu.addAction(action)
        from .official_plate import PLATE_CATEGORY, PLATE_EXAMPLES
        plate_menu = self.examples_menu.addMenu(PLATE_CATEGORY)
        for key, label in PLATE_EXAMPLES.items():
            action = self.action(label, lambda checked=False, key=key: self.example(key))
            action.setData(key)
            plate_menu.addAction(action)
        from .official_shell import SHELL_CATEGORY, SHELL_EXAMPLES
        shell_menu = self.examples_menu.addMenu(SHELL_CATEGORY)
        for key, label in SHELL_EXAMPLES.items():
            action = self.action(label, lambda checked=False, key=key: self.example(key))
            action.setData(key)
            shell_menu.addAction(action)
        file_menu.addSeparator()
        file_menu.addAction(self.action("Exit", self.close, "Ctrl+Q"))
        edit_menu = self.menuBar().addMenu("&Edit")
        undo = self.undo.createUndoAction(self, "Undo")
        undo.setShortcut("Ctrl+Z")
        redo = self.undo.createRedoAction(self, "Redo")
        redo.setShortcuts(["Ctrl+Shift+Z", "Ctrl+Y"])
        undo.setProperty("command_label", "Undo")
        redo.setProperty("command_label", "Redo")
        edit_menu.addActions([undo, redo])
        edit_menu.addAction(self.action("Delete Selection", self.delete_selected, "Delete", "edit-delete"))
        edit_menu.addAction(self.action("Select All", self.select_all, "Ctrl+A"))
        edit_menu.addAction(self.action("Groups and Levels...", self.manage_organization))
        from .geometry_panel import open_geometry_tool
        edit_menu.addAction(self.action("Transform Selection...", lambda: open_geometry_tool(self, 0)))
        edit_menu.addAction(self.action("Merge Two Nodes...", lambda: open_geometry_tool(self, 2)))
        self.property_actions = [self.action(text, callback) for text, callback in (
            ("Model Tables...", self.manage_model_tables), ("Materials...", self.manage_materials),
            ("Sections...", self.manage_sections), ("Load Cases and Combinations...", self.manage_load_cases),
            ("Self-Weight...", self.manage_self_weight), ("Analysis Method...", self.manage_analysis_method))]
        edit_menu.addActions(self.property_actions)
        edit_menu.addAction(self.action("Grid...", self.settings))
        edit_menu.addAction(self.action("Units...", self.choose_units))
        edit_menu.addSeparator()
        edit_menu.addAction(self.action("Split Selected Member...", self.split_selected_member))
        edit_menu.addAction(self.action("Subdivide Selected Members...", self.subdivide_selected_members))
        edit_menu.addAction(self.action("Perpendicular Connection...", lambda: self.construct_connection("perpendicular")))
        edit_menu.addAction(self.action("Connect Member Midpoints...", lambda: self.construct_connection("midpoints")))
        edit_menu.addAction(self.action("Connect Intersections", self.connect_intersections))
        edit_menu.addAction(self.action("Check Model", self.check_model))
        from .organization import show_all
        self.show_all_action = self.action("Show All Geometry", lambda: show_all(self))
        tools_menu = self.tools_menu = self.menuBar().addMenu("&Tools")
        tools_menu.addAction(self.action("Beam / Frame Generator...", lambda: open_geometry_tool(self, 1)))
        tools_menu.addAction(self.action("Surface Meshing (Experimental)...", lambda: self.show_mesh_workspace()))
        tools_menu.addAction(self.action("Rectangular Plate (Experimental)...", self.show_plate_workspace))
        tools_menu.addAction(self.action("Curved Shell Analysis (Experimental)...", lambda: self.show_shell_workspace()))
        tools_menu.addAction(self.action("Joint Springs...",self.manage_joint_springs))
        tools_menu.addAction(self.action("Vibration Modes...", self.show_modal_workspace))
        tools_menu.addAction(self.action("Steel Pushover...", self.show_pushover_workspace))
        tools_menu.addAction(self.action("Automation Server...", self.show_automation_server))
        from .toolbar_icons import tool_icon
        def icon_action(action, name, tooltip):
            action.setProperty("tool_icon", name)
            action.setIcon(tool_icon(name))
            action.setToolTip(tooltip)
            return action
        def group(title):
            toolbar = self.addToolBar(title)
            toolbar.setObjectName(f"toolbar_{title.lower()}")
            toolbar.setMovable(False)
            toolbar.setIconSize(QSize(20, 20))
            toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
            if title != "File":
                toolbar.addSeparator()
            return toolbar
        group("File").addActions([self.new_action, self.open_action, self.save_action])
        toolbar = group("View")
        self.mode_group = QActionGroup(self)
        self.mode_actions = {}
        for mode, text, shortcut in (("select", "Select", "V"), ("draw", "Member", "M"), ("pan", "Pan", "P")):
            action = self.action(text, lambda checked=False, mode=mode: self.set_mode(mode), shortcut)
            action.setCheckable(True)
            action.setChecked(mode == "select")
            self.mode_group.addAction(action)
            self.mode_actions[mode] = action
            icon_action(action, {"select":"select", "draw":"member", "pan":"pan"}[mode], f"{text} ({shortcut})")
            if mode != "draw":
                toolbar.addAction(action)
        self.addAction(self.action("Cancel", self.cancel_interaction, "Escape"))
        toolbar.addAction(self.action("Fit", lambda: self.view.fit(), "F", "zoom-fit-best"))
        toolbar = group("Edit")
        toolbar.addAction(self.mode_actions["draw"])
        property_menu = QMenu(self)
        property_menu.addActions(self.property_actions)
        self.properties_button = QToolButton()
        self.properties_button.setIcon(tool_icon("properties"))
        self.properties_button.setToolTip("Properties: model tables, materials, sections, cases and self-weight")
        self.properties_button.setAccessibleName("Model properties")
        self.properties_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.properties_button.setMenu(property_menu)
        toolbar.addWidget(self.properties_button)
        toolbar = group("Loads")
        toolbar.addAction(icon_action(self.action("Load...", self.add_load, "L"), "load", "Add load (L)"))
        toolbar.addAction(icon_action(self.action("Support...", self.assign_support), "support", "Assign supports"))
        toolbar = group("Analysis")
        self.analyze_action = self.action("Analyze", self.run_analysis, "F5", "media-playback-start")
        toolbar.addAction(self.analyze_action)
        self.cancel_analysis_action = self.action("Cancel Analysis", self.cancel_analysis, icon="media-playback-stop")
        self.cancel_analysis_action.setEnabled(False)
        toolbar.addAction(self.cancel_analysis_action)
        self.live_analysis_action = icon_action(self.action("Live recalculation", self.live_analysis.set_enabled), "live",
            "Live recalculation: solve 750 ms after completed edits; off by default")
        self.live_analysis_action.setCheckable(True)
        toolbar.addAction(self.live_analysis_action)
        edit_menu.addAction(self.live_analysis_action)
        self.diagrams_action = icon_action(self.action("Diagrams...", self.diagrams), "diagram", "Open solved force diagrams and Member Detail")
        self.diagrams_action.setEnabled(False)
        results_toolbar = group("Results")
        results_toolbar.addAction(self.diagrams_action)
        self.animation_action = self.action("Animate Static Deformation…", self.animate_deformation, icon="media-seek-forward")
        self.animation_action.setToolTip("Animate a retained static displacement field (display only; no dynamics)")
        self.animation_action.setEnabled(False)
        results_toolbar.addAction(self.animation_action)
        self.tools_menu.addAction(self.animation_action)
        self.addToolBarBreak()
        deformation_toolbar = self.addToolBar("Deformation")
        deformation_toolbar.setObjectName("toolbar_deformation")
        deformation_toolbar.setMovable(False)
        self.deformed_action = self.action("Deformed", lambda: self.view.redraw())
        self.deformed_action.setCheckable(True)
        self.deformed_action.setEnabled(False)
        deformation_toolbar.addAction(self.deformed_action)
        self.deformation_shape = QComboBox()
        self.deformation_shape.addItem("Sampled curves", "sampled")
        self.deformation_shape.addItem("Straight preview (approx.)", "straight")
        self.deformation_shape.setToolTip("Straight preview joins displaced member ends; it omits bending between nodes. Numerical results and reports retain full solver values.")
        self.deformation_shape.currentIndexChanged.connect(lambda: self.view.redraw())
        deformation_toolbar.addWidget(self.deformation_shape)
        self.deformation_mode = QComboBox()
        for label, key in (("Auto", "auto"), ("True Scale", "true"), ("Custom", "custom")):
            self.deformation_mode.addItem(label, key)
        self.deformation_mode.setToolTip("Auto: fit displacement to 15% of model extent; True Scale: 1x; Custom: chosen factor")
        self.deformation_mode.currentIndexChanged.connect(lambda: self.view.redraw())
        deformation_toolbar.addWidget(self.deformation_mode)
        self.deformation_scale = number(100, 0.001, 1e9, 3)
        self.deformation_scale.setSuffix("x")
        self.deformation_scale.setToolTip("Custom displacement amplification factor")
        self.deformation_scale.setFixedWidth(140)
        self.deformation_scale.valueChanged.connect(lambda: self.view.redraw())
        self.deformation_scale_action = deformation_toolbar.addWidget(self.deformation_scale)
        self.deformation_peak = QLabel()
        self.deformation_peak.setMargin(6)
        self.deformation_peak.setToolTip("Unamplified displacement magnitude: sampled along members in curve mode; nodal maximum only in approximate straight preview")
        deformation_toolbar.addWidget(self.deformation_peak)

    def dock(self, title, widget, area):
        dock = QDockWidget(title, self)
        dock.setObjectName("dock_" + title.lower().replace(" ", "_"))
        dock.setWidget(widget)
        dock.setAllowedAreas(Qt.DockWidgetArea.AllDockWidgetAreas)
        self.addDockWidget(area, dock)
        self.menuBar_view.addAction(dock.toggleViewAction())
        return dock

    def build_panels(self):
        self.menuBar_view = QMenu("&View", self)
        self.menuBar().insertMenu(self.tools_menu.menuAction(), self.menuBar_view)
        self.menuBar_view.addAction(self.show_all_action)
        appearance = self.menuBar_view.addMenu("Appearance")
        self.theme_group = QActionGroup(self)
        self.theme_actions = {}
        for key, label in (("light", "Light"), ("dark", "Dark")):
            action = self.action(label, lambda checked=False, key=key: self.set_theme(key))
            action.setCheckable(True)
            action.setChecked(key == theme_name())
            self.theme_group.addAction(action)
            self.theme_actions[key] = action
            appearance.addAction(action)
        self.fit_selection_action = self.action("Fit Selection", self.fit_selection, "Shift+F")
        self.fit_selection_action.setEnabled(False)
        self.fit_selection_action.setToolTip("Frame selected nodes, members, loaded spans or surfaces (Shift+F)")
        self.menuBar_view.addAction(self.fit_selection_action)
        self.menuBar_view.addSeparator()
        rendering = self.menuBar_view.addMenu("3D Rendering")
        self.graphics_group = QActionGroup(self)
        self.graphics_actions = {}
        from .graphics import graphics_mode
        saved_graphics = self.settings_store.value("graphics", "auto") if self.settings_store is not None else "auto"
        active_graphics = graphics_mode(QApplication.instance().property("pynitegui_graphics") or saved_graphics)
        for key, label in (("auto", "Automatic (GPU)"), ("software", "Software (CPU Compositing)")):
            action = self.action(label, lambda checked=False, key=key: self.set_graphics_mode(key))
            action.setCheckable(True)
            action.setChecked(key == active_graphics)
            action.setToolTip("Requires application restart")
            self.graphics_group.addAction(action)
            self.graphics_actions[key] = action
            rendering.addAction(action)
        rendering.addSeparator()
        from .graphics_diagnostics import show_graphics_diagnostics
        rendering.addAction(self.action("Diagnostics...", lambda: show_graphics_diagnostics(self)))
        self.surface_visibility_action = self.action("Surface Geometry", lambda: self.view.redraw())
        self.surface_visibility_action.setCheckable(True)
        self.surface_visibility_action.setChecked(True)
        self.surface_visibility_action.setToolTip("Show surface meshes; hiding them does not remove them from analysis")
        self.menuBar_view.addAction(self.surface_visibility_action)
        self.menuBar_view.addSeparator()
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Model", "Properties"])
        self.tree.setMinimumWidth(210)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tree.itemSelectionChanged.connect(self.tree_selection)
        structure_panel = QWidget()
        structure_layout = QVBoxLayout(structure_panel)
        structure_layout.setContentsMargins(0, 0, 0, 0)
        self.load_filter = QComboBox()
        self.load_filter.setToolTip("Visible load cases; analysis always uses all model loads")
        self.load_filter.currentIndexChanged.connect(self.filter_loads)
        structure_layout.addWidget(self.load_filter)
        structure_layout.addWidget(self.tree)
        self.structure_dock = self.dock("Structure", structure_panel, Qt.DockWidgetArea.LeftDockWidgetArea)
        self.inspector = QWidget()
        self.form = QFormLayout(self.inspector)
        self.form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.inspector.setMinimumWidth(240)
        self.inspector_scroll = QScrollArea()
        self.inspector_scroll.setWidgetResizable(True)
        self.inspector_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.inspector_scroll.setMinimumWidth(260)
        self.inspector_scroll.setWidget(self.inspector)
        self.properties_dock = self.dock("Properties", self.inspector_scroll, Qt.DockWidgetArea.RightDockWidgetArea)
        from .results_panel import ResultsPanel
        self.results_panel = ResultsPanel(self)
        self.results_table = self.results_panel.tables["nodes"]
        self.results_panel.entities_selected.connect(self.select_many)
        self.results_panel.member_activated.connect(self.open_result_member)
        results_panel = QWidget()
        results_layout = QVBoxLayout(results_panel)
        results_layout.setContentsMargins(0, 0, 0, 0)
        self.result_combination = QComboBox()
        self.result_combination.setToolTip("Results combination")
        self.result_combination.setEnabled(False)
        self.result_combination.currentTextChanged.connect(self.select_result_combination)
        results_layout.addWidget(self.result_combination)
        from .canvas_results import CanvasResults
        self.canvas_results = CanvasResults(self)
        results_layout.addWidget(self.canvas_results)
        results_layout.addWidget(self.results_panel)
        self.results_dock = self.dock("Results", results_panel, Qt.DockWidgetArea.BottomDockWidgetArea)
        self.results_dock.hide()
        from .model_findings import ModelFindings
        self.model_findings = ModelFindings(self)
        self.model_findings.entities_requested.connect(self.select_finding_entities)
        self.model_findings.focus_requested.connect(self.focus_finding_entities)
        self.model_findings.merge_requested.connect(self.review_node_merge)
        self.findings_dock = self.dock("Model Findings", self.model_findings, Qt.DockWidgetArea.BottomDockWidgetArea)
        self.findings_dock.hide()
        self.menuBar_view.addSeparator()
        self.restore_layout_action = self.action("Restore Default Layout", self.restore_default_layout)
        self.restore_layout_action.setStatusTip("Restore the editor panels and toolbars without changing your model or view")
        self.menuBar_view.addAction(self.restore_layout_action)

    def restore_default_layout(self):
        if self.mcp_mode:
            return
        self.restoreState(self.default_layout_state)
        self.workspaces.reset()
        if self.result is not None:
            self.results_dock.show()
        if self.model_findings.list.count():
            self.findings_dock.show()
        self.statusBar().showMessage("Default panel and toolbar layout restored", 5000)

    def update_title(self):
        dirty = self.project.to_dict() != self.saved
        isolation = f" | Isolated: {self.isolated_group}" if getattr(self, "isolated_group", None) else ""
        self.setWindowTitle(f"{'* ' if dirty else ''}{self.path.name if self.path else 'Untitled'} | Brecon{isolation}")

    def set_mode(self, mode):
        if mode == "draw" and getattr(self, "isolated_group", None) is not None:
            from .organization import show_all
            show_all(self)
        self.view.cancel()
        self.mode = mode
        self.mode_actions[mode].setChecked(True)
        self.view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag if mode == "pan" else QGraphicsView.DragMode.NoDrag)
        self.view.setCursor(Qt.CursorShape.CrossCursor if mode == "draw" else Qt.CursorShape.ArrowCursor)
        surface_state = (" | Coupled slabs (experimental)" if self.project.surface_analysis_enabled else " | Uncoupled surfaces: geometry only") if getattr(self.project, "surfaces", {}) else ""
        self.statusBar().showMessage(f"{mode.capitalize()} | {getattr(self.project, 'dimension', '2D')} frame | {self.project.units.summary}{surface_state}")

    def edit(self, title, mutate):
        if self.mcp_mode:
            return
        before = self.project.clone()
        after = self.project.clone()
        try:
            mutate(after)
            from .organization import prune_groups
            prune_groups(after)
            after.validate()
        except Exception as error:
            QMessageBox.warning(self, title, str(error))
            return
        if before.to_dict() != after.to_dict():
            self.undo.push(Edit(self, title, before, after))

    def set_units(self, key):
        if key != self.project.unit_system:
            self.edit("Change units", lambda p: setattr(p, "unit_system", key))

    def choose_units(self):
        from .units import units_dialog, unit_key
        dialog = units_dialog(self, self.project.units)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.set_units(unit_key(dialog.length.currentText(), dialog.force.currentText()))

    def replace_project(self, project):
        if hasattr(self, "geometry_panel"):
            self.geometry_panel.clear_preview()
        before, after = self.project.to_dict(), project.to_dict()
        if before != after:
            self.automation_revision += 1
        before.pop("unit_system")
        after.pop("unit_system")
        from .organization import FIELDS
        for key in FIELDS:
            before.pop(key, None)
            after.pop(key, None)
        presentation_only = before == after and self.project.to_dict() != project.to_dict()
        units_changed = self.project.unit_system != project.unit_system
        self.project = project.clone()
        if hasattr(self, "geometry_panel"):
            self.geometry_panel.model_changed()
        if presentation_only:
            self.refresh()
            if self.result is not None and units_changed:
                self.select_result_combination(self.result.combination)
            else:
                self.statusBar().showMessage(f"Display/editing metadata updated | {self.project.units.summary}")
            return
        self.revision += 1
        self.model_findings.clear()
        self.result = None
        self.export_menu.setEnabled(False)
        self.result_combination.setEnabled(False)
        self.result_combination.clear()
        self.results_panel.clear(self.project)
        self.results_dock.setWindowTitle("Results - Outdated")
        self.deformed_action.setEnabled(False)
        self.diagrams_action.setEnabled(False)
        self.animation_action.setEnabled(False)
        self.deformed_action.setChecked(False)
        self.refresh()
        state = "Results require analysis"
        if getattr(self.project, "surfaces", {}):
            from .spatial_surfaces import surface_analysis_issue
            state = surface_analysis_issue(self.project) or "Coupled slab results require analysis"
        self.statusBar().showMessage(f"Model updated | {state} | {self.project.units.summary}")
        self.live_analysis.schedule()

    def refresh(self):
        from .organization import visible_ids
        if getattr(self, "isolated_group", None) not in self.project.groups:
            self.isolated_group = None
        self.visible_ids = visible_ids(self)
        self.show_all_action.setEnabled(self.visible_ids is not None)
        self.show_all_action.setText(f"Show All Geometry (isolated: {self.isolated_group})" if self.visible_ids is not None else "Show All Geometry")
        from .analysis_method import METHODS
        self.analyze_action.setToolTip(f"Analyze (F5) | {METHODS[self.project.analysis_method]}; change in Edit > Analysis Method")
        spatial = getattr(self.project, "dimension", "2D") == "3D"
        self.surface_visibility_action.setEnabled(spatial)
        self.convert_spatial_action.setEnabled(not spatial and bool(self.project.members or self.project.joint_springs))
        if spatial and self.spatial_view is None:
            from .spatial_view import SpatialView
            self.spatial_view = SpatialView(self)
            self.view_stack.addWidget(self.spatial_view)
        self.view = self.spatial_view if spatial else self.planar_view
        self.view_stack.setCurrentWidget(self.view)
        self.selections = [selection for selection in self.selections
                           if selection[1] in getattr(self.project, selection[0]) and self.entity_visible(*selection)]
        units = self.project.units
        visible_case = self.load_filter.currentData()
        self.load_filter.blockSignals(True)
        self.load_filter.clear()
        self.load_filter.addItem("All load cases", None)
        self.load_filter.addItem("Hide loads", False)
        for case in self.project.load_cases:
            self.load_filter.addItem(case, case)
        index = self.load_filter.findData(visible_case)
        self.load_filter.setCurrentIndex(max(0, index))
        self.load_filter.blockSignals(False)
        self.selections = [selection for selection in self.selections if selection[0] != "loads"
                           or self.load_visible(self.project.loads[selection[1]])]
        selected = set(self.selections)
        self.unit_selector.blockSignals(True)
        self.unit_selector.setCurrentIndex(self.unit_selector.findData(self.project.unit_system))
        self.unit_selector.blockSignals(False)
        self.results_panel.set_headers(self.project)
        self.coordinates.setText("   ".join(f"{axis} 0 {units.length}" for axis in ("XYZ" if spatial else "XY")))
        from .diagrams import DiagramDialog
        for dialog in self.findChildren(DiagramDialog):
            dialog.set_unit_system(self.project.unit_system)
            dialog.update_snapshot_status()
        from .spatial_diagrams import SpatialDiagramDialog
        for dialog in self.findChildren(SpatialDiagramDialog):
            dialog.set_unit_system(self.project.unit_system)
            dialog.update_snapshot_status()
        from .deformation_animation import StaticDeformationDialog
        for dialog in self.findChildren(StaticDeformationDialog):
            dialog.set_unit_system(self.project.unit_system)
        self.tree.blockSignals(True)
        self.tree.clear()
        collections = [("nodes", "Nodes"), ("members", "Members"), ("loads", "Loads")]
        if spatial:
            collections.append(("surfaces", "Surfaces"))
        for kind, title in collections:
            parent = QTreeWidgetItem(self.tree, [f"{title} ({len(getattr(self.project, kind))})"])
            if kind == "surfaces":
                parent.setText(1, "Uncoupled geometry")
                parent.setToolTip(1, "Surface nodes are independent from frame joints; mixed analysis is not enabled.")
            parent.setFlags(parent.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            for name, entity in getattr(self.project, kind).items():
                if not self.entity_visible(kind, name):
                    continue
                if kind == "loads" and not self.load_visible(entity):
                    continue
                if kind == "nodes":
                    coordinates = entity.coords if spatial else (entity.x, entity.y)
                    detail = ", ".join(f"{units.to_display(v, 'length'):g}" for v in coordinates) + f" {units.length} | {entity.support}"
                    dofs = ("DX", "DY", "DZ", "RX", "RY", "RZ") if spatial else ("DX", "DY", "RZ")
                    if entity.support == "custom":
                        detail += " " + ",".join(label for label, fixed in zip(dofs, entity.restraints) if fixed)
                    if entity.support == "inclined":
                        detail += (f" | normal az {entity.support_angle:g}, el {entity.support_elevation:g} deg" if hasattr(entity, "z") else f" | tangent {entity.support_angle:g} deg")
                    if any(entity.springs):
                        detail += " | springs: " + ", ".join(label for label, k in zip(dofs, entity.springs) if k)
                    from .support_movements import movement_summary
                    movement = movement_summary(entity, units)
                    if movement != "None":
                        detail += " | imposed: "+movement
                elif kind == "members":
                    detail = f"{entity.start} - {entity.end}"
                    if entity.kind == "truss":
                        detail += " | truss (axial only)"
                elif kind == "surfaces":
                    from .mesh_model import GENERATORS
                    from .spatial_surfaces import surface_geometry
                    node_names, elements, _, _ = surface_geometry(entity)
                    detail = f"{GENERATORS[entity.generator][0]} | {len(node_names)} nodes | {len(elements)} {entity.element_type} | geometry only"
                else:
                    quantity = "intensity" if entity.kind == "distributed" else "moment" if entity.direction.upper().startswith("M") else "force"
                    detail = f"{entity.target} | {entity.direction} {units.to_display(entity.magnitude, quantity):g}"
                    if entity.kind == "distributed":
                        detail += f" to {units.to_display(entity.end_magnitude, quantity):g}"
                    detail += f" {getattr(units, quantity)}"
                    if entity.direction in ("Angle", "Local angle"):
                        detail += f" | az {entity.angle:g}, el {entity.elevation:g} deg" if spatial else f" @ {entity.angle:g} deg"
                if kind == "members" and entity.kind == "frame":
                    for end, label in zip(("start", "end"), entity.release_labels):
                        if label != "None":
                            detail += f" | {end} releases: {label} (local)"
                if kind == "loads":
                    detail += f" | {entity.case}"
                item = QTreeWidgetItem(parent, [name, detail])
                item.setToolTip(1, detail)
                item.setData(0, Qt.ItemDataRole.UserRole, (kind, name))
                if (kind, name) in selected:
                    item.setSelected(True)
            parent.setExpanded(True)
        if self.project.joint_springs:
            from .joint_springs import BEHAVIORS
            parent=QTreeWidgetItem(self.tree,[f'Joint springs ({len(self.project.joint_springs)})','Tools > Joint Springs'])
            parent.setFlags(parent.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            for spring in self.project.joint_springs.values():
                item=QTreeWidgetItem(parent,[spring.name,f'{spring.start} - {spring.end} | {units.to_display(spring.stiffness,"stiffness"):g} {units.stiffness} | {BEHAVIORS[spring.behavior]}'])
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            parent.setExpanded(True)
        if self.project.self_weight_case is not None:
            generated = [load for load in self.project.self_weight_loads() if self.load_visible(load)]
            parent = QTreeWidgetItem(self.tree, [f"Self-weight ({len(generated)})", f"{self.project.self_weight_case} | factor {self.project.self_weight_factor:g}"])
            parent.setFlags(parent.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            for load in generated:
                quantity = "intensity" if load.kind == "distributed" else "force"
                item = QTreeWidgetItem(parent, [load.target, f"FY {units.to_display(load.magnitude, quantity):g} {getattr(units, quantity)}"])
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
                item.setToolTip(1, f"{load.name}: generated from material weight density and section area; configure via Edit > Self-Weight.")
            parent.setExpanded(True)
        self.tree.blockSignals(False)
        self.fit_selection_action.setEnabled(bool(self.selections))
        self.results_panel.sync_selection(self.selections, reveal=False)
        self.update_inspector()
        self.view.redraw()
        self.update_title()
        self.automation_mode.sync_filters()
        if hasattr(self, "_modal_controller"):
            self._modal_controller.changed.emit()
        if hasattr(self, "_pushover_controller"):
            self._pushover_controller.changed.emit()

    def load_visible(self, load):
        case = self.load_filter.currentData()
        kind = "nodes" if load.target in self.project.nodes else "members"
        return self.entity_visible(kind, load.target) and (case is None or (case is not False and load.case == case))

    def entity_visible(self, kind, name):
        from .organization import entity_visible
        return entity_visible(self, kind, name)

    def manage_organization(self):
        if not self.mcp_mode:
            from .organization_dialog import OrganizationDialog
            dialog = OrganizationDialog(self)
            dialog.exec()
            dialog.deleteLater()

    def filter_loads(self):
        self.selections = [selection for selection in self.selections if selection[0] != "loads"
                           or self.load_visible(self.project.loads[selection[1]])]
        self.refresh()

    def tree_selection(self):
        items = self.tree.selectedItems()
        self.select_many([item.data(0, Qt.ItemDataRole.UserRole) for item in items], sync_tree=False)

    @property
    def selected(self):
        return self.selections[0] if len(self.selections) == 1 else None

    @selected.setter
    def selected(self, selection):
        self.selections = [tuple(selection)] if selection else []

    def select(self, selection):
        self.select_many([selection] if selection else [])

    def select_all(self):
        kinds = ("nodes", "members", "loads", "surfaces") if getattr(self.project, "dimension", "2D") == "3D" else ("nodes", "members", "loads")
        self.select_many([(kind, name) for kind in kinds
                          for name in getattr(self.project, kind)])

    def select_many(self, selections, sync_tree=True):
        self.selections = list(dict.fromkeys(tuple(selection) for selection in selections if selection
                                           and selection[1] in getattr(self.project, selection[0])
                                           and self.entity_visible(*selection)
                                           and (selection[0] != "loads" or self.load_visible(self.project.loads[selection[1]]))))
        if sync_tree:
            selected = set(self.selections)
            self.tree.blockSignals(True)
            self.tree.clearSelection()
            for index in range(self.tree.topLevelItemCount()):
                parent = self.tree.topLevelItem(index)
                for row in range(parent.childCount()):
                    item = parent.child(row)
                    identity = item.data(0, Qt.ItemDataRole.UserRole)
                    if identity and tuple(identity) in selected:
                        item.setSelected(True)
            self.tree.blockSignals(False)
        self.fit_selection_action.setEnabled(bool(self.selections))
        self.results_panel.sync_selection(self.selections)
        self.update_inspector()
        self.view.redraw()

    def update_inspector(self):
        while self.form.rowCount():
            self.form.removeRow(0)
        if getattr(self.project, "dimension", "2D") == "3D":
            from .spatial_editor import populate_inspector
            populate_inspector(self)
            return
        if len(self.selections) > 1:
            from .bulk_edit import populate_bulk_inspector
            populate_bulk_inspector(self)
            return
        if not self.selected:
            self.form.addRow("Units", QLabel(self.project.units.label))
            self.form.addRow("Default material", QLabel(self.project.default_material))
            self.form.addRow("Default section", QLabel(self.project.default_section))
            grid = unit_number(self.project.grid, self.project.units, "length", 0.001, 1e6)
            self.form.addRow(f"Grid ({self.project.units.length})", grid)
            button = QPushButton("Apply")
            button.clicked.connect(lambda: self.edit("Change grid", lambda p: setattr(p, "grid", unit_value(grid, self.project.units))))
            self.form.addRow(button)
            return
        kind, name = self.selected
        entity = getattr(self.project, kind)[name]
        self.form.addRow("ID", QLabel(name))
        fields = {}
        if kind == "nodes":
            for key in ("x", "y"):
                fields[key] = unit_number(getattr(entity, key), self.project.units, "length")
                self.form.addRow(f"{key.upper()} ({self.project.units.length})", fields[key])
            fields["support"] = QComboBox()
            fields["support"].addItems(["free", "pin", "roller", "fixed", "custom", "inclined"])
            fields["support"].setCurrentText(entity.support)
            self.form.addRow("Support", fields["support"])
            fields["support_angle"] = number(entity.support_angle, -180, 180, 8)
            fields["support_angle"].setObjectName("support_angle")
            fields["support_angle"].setProperty("original_angle", entity.support_angle)
            fields["support_angle"].setProperty("initial_angle", fields["support_angle"].value())
            fields["support_angle"].setToolTip("Roller tangent, degrees counterclockwise from global +X. 0: vertical reaction; 90: horizontal reaction. Frame/truss linear analysis and supported frame P-Delta analysis.")
            self.form.addRow("Roller tangent (deg)", fields["support_angle"])
            for key, label, fixed in zip(("restraint_x", "restraint_y", "restraint_rz"),
                                         ("Horizontal DX", "Vertical DY", "Rotation RZ"), entity.restraints):
                fields[key] = QCheckBox("Restrained")
                fields[key].setObjectName(key)
                fields[key].setChecked(fixed)
                self.form.addRow(label, fields[key])
            from .support_movements import add_movement_controls
            refresh_movements = add_movement_controls(self.form, fields, entity, self.project.units)
            def update_support():
                custom = fields["support"].currentText() == "custom"
                self.form.setRowVisible(fields["support_angle"], fields["support"].currentText() == "inclined")
                for index, key in enumerate(("restraint_x", "restraint_y", "restraint_rz")):
                    self.form.setRowVisible(fields[key], custom)
                    if not custom:
                        fields[key].setChecked(replace(entity, support=fields["support"].currentText()).restraints[index])
                refresh_movements()
            fields["support"].currentTextChanged.connect(update_support)
            update_support()
            for key, label, quantity in (("spring_x", "Spring DX", "stiffness"),
                                          ("spring_y", "Spring DY", "stiffness"),
                                          ("spring_rz", "Spring RZ", "rotational_stiffness")):
                fields[key] = unit_number(getattr(entity, key), self.project.units, quantity, 0)
                fields[key].setObjectName(key)
                fields[key].setToolTip("Global bilateral support spring. Zero means no spring; free this direction before assigning a positive stiffness.")
                self.form.addRow(f"{label} ({getattr(self.project.units, quantity)})", fields[key])
            from .unilateral import add_node_controls
            add_node_controls(self.form, fields, entity)
            if entity.support == "inclined":
                reaction = QLabel("Analyze to inspect")
                reaction.setObjectName("inclined_normal_reaction")
                reaction.setProperty("node_id", name)
                self.form.addRow("Rigid normal reaction", reaction)
                self.update_support_reaction_label()
        elif kind == "members":
            for key in ("start", "end"):
                fields[key] = QComboBox()
                fields[key].addItems(list(self.project.nodes))
                fields[key].setCurrentText(getattr(entity, key))
                self.form.addRow(key.capitalize(), fields[key])
            a, b = self.project.nodes[entity.start], self.project.nodes[entity.end]
            self.form.addRow(f"Length ({self.project.units.length})", QLabel(f"{self.project.units.to_display(math.hypot(b.x - a.x, b.y - a.y), 'length'):g}"))
            fields["section"] = QComboBox()
            fields["section"].addItems(list(self.project.sections))
            for index, section in enumerate(self.project.sections.values()):
                fields["section"].setItemData(index, section.source_label, Qt.ItemDataRole.ToolTipRole)
            fields["section"].setCurrentText(entity.section)
            self.form.addRow("Section", fields["section"])
            fields["material"] = QComboBox()
            fields["material"].addItems(list(self.project.materials))
            for index, material in enumerate(self.project.materials.values()):
                fields["material"].setItemData(index, material.source_label, Qt.ItemDataRole.ToolTipRole)
            fields["material"].setCurrentText(entity.material)
            self.form.addRow("Material", fields["material"])
            fields["kind"] = QComboBox()
            fields["kind"].setObjectName("member_type")
            fields["kind"].addItems(["frame", "truss"])
            fields["kind"].setCurrentText(entity.kind)
            self.form.addRow("Type", fields["kind"])
            from .unilateral import add_member_control
            add_member_control(self.form, fields, entity)
            release_fields = (("release_start_x", "Start axial DX"), ("release_start_y", "Start shear DY"),
                              ("release_start", "Start moment RZ"), ("release_end_x", "End axial DX"),
                              ("release_end_y", "End shear DY"), ("release_end", "End moment RZ"))
            for key, label in release_fields:
                fields[key] = QCheckBox("Released")
                fields[key].setObjectName(key)
                fields[key].setChecked(getattr(entity, key))
                fields[key].setToolTip("Member-local end release: DX axial, DY transverse shear, RZ in-plane moment. Does not change the joint support.")
                self.form.addRow(label, fields[key])
            def update_member_type():
                for key, label in release_fields:
                    self.form.setRowVisible(fields[key], fields["kind"].currentText() == "frame")
            fields["kind"].currentTextChanged.connect(update_member_type)
            update_member_type()
        else:
            fields["target"] = QComboBox()
            fields["target"].addItems(list(self.project.members) if entity.kind == "distributed" else [*self.project.nodes, *self.project.members])
            fields["target"].setCurrentText(entity.target)
            fields["direction"] = QComboBox()
            fields["direction"].setObjectName("load_direction")
            fields["direction"].addItems(load_directions(entity.target in self.project.members, entity.kind))
            fields["direction"].setCurrentText(entity.direction)
            quantity = "intensity" if entity.kind == "distributed" else "moment" if entity.direction == "MZ" else "force"
            fields["magnitude"] = unit_number(entity.magnitude, self.project.units, quantity)
            fields["magnitude"].setObjectName("load_magnitude")
            fields["magnitude"].setToolTip("Signed load value; a negative angled force reverses the specified angle")
            fields["position"] = number(entity.position, 0, 1, 6 if entity.kind == "distributed" else 4)
            fields["case"] = QComboBox()
            fields["case"].setObjectName("load_case")
            fields["case"].addItems(self.project.load_cases)
            fields["case"].setCurrentText(entity.case)
            self.form.addRow("Case", fields["case"])
            self.form.addRow("Type", QLabel(entity.kind.capitalize()))
            for key, label in (("target", "Target"), ("direction", "Direction"),
                               ("magnitude", f"Start ({self.project.units.intensity})" if entity.kind == "distributed" else getattr(self.project.units, quantity)),
                               ("position", "Start fraction" if entity.kind == "distributed" else "Member fraction")):
                self.form.addRow(label, fields[key])
            if entity.kind == "distributed":
                fields["end_magnitude"] = unit_number(entity.end_magnitude, self.project.units, "intensity")
                fields["end_magnitude"].setObjectName("load_end_magnitude")
                fields["magnitude"].setDecimals(6)
                fields["end_position"] = number(entity.end_position, 0, 1, 6)
                fields["position"].setDecimals(6)
                self.form.addRow(f"End ({self.project.units.intensity})", fields["end_magnitude"])
                self.form.addRow("End fraction", fields["end_position"])
            fields["angle"] = number(entity.angle, -360, 360, 4)
            fields["angle"].setProperty("original_angle", entity.angle)
            fields["angle"].setProperty("initial_angle", fields["angle"].value())
            fields["angle"].setObjectName("load_angle")
            self.form.addRow("Angle (deg)", fields["angle"])
            components = QLabel()
            components.setMinimumHeight(2 * components.fontMetrics().lineSpacing() + 4)
            self.form.addRow("Components", components)
            previous_target = [entity.target]
            def update_force():
                direction = fields["direction"].currentText()
                self.form.setRowVisible(fields["angle"], direction in ("Angle", "Local angle"))
                self.form.setRowVisible(components, direction == "Angle" or direction.startswith("Local"))
                local_angle = direction == "Local angle"
                self.form.labelForField(fields["angle"]).setText("Local angle (deg)" if local_angle else "Angle (deg)")
                fields["angle"].setToolTip("Counterclockwise from member start-to-end (+local x)" if local_angle else "Global angle: 0 deg right, 90 deg up, -90 deg down; counterclockwise positive")
                quantity = "intensity" if entity.kind == "distributed" else "moment" if direction == "MZ" else "force"
                self.form.labelForField(fields["magnitude"]).setText(f"Start ({self.project.units.intensity})" if entity.kind == "distributed" else getattr(self.project.units, quantity))
                preview = replace(entity, target=fields["target"].currentText(), direction=direction,
                                  magnitude=self.project.units.from_display(fields["magnitude"].value(), quantity),
                                  end_magnitude=self.project.units.from_display(fields["end_magnitude"].value(), "intensity") if entity.kind == "distributed" else 0,
                                  angle=fields["angle"].value())
                components.setText(component_preview(self.project, preview))
            def update_target():
                direction = fields["direction"].currentText()
                target = fields["target"].currentText()
                if direction.startswith("Local") and target not in self.project.members:
                    preview = replace(entity, target=previous_target[0], direction=direction, angle=fields["angle"].value())
                    fields["angle"].blockSignals(True)
                    fields["angle"].setValue(preview.resolved_angle(self.project))
                    fields["angle"].setProperty("original_angle", preview.resolved_angle(self.project))
                    fields["angle"].setProperty("initial_angle", fields["angle"].value())
                    fields["angle"].blockSignals(False)
                    direction = "Angle"
                fields["direction"].blockSignals(True)
                fields["direction"].clear()
                fields["direction"].addItems(load_directions(target in self.project.members, entity.kind))
                fields["direction"].setCurrentText(direction)
                fields["direction"].blockSignals(False)
                previous_target[0] = target
                update_force()
            fields["target"].currentTextChanged.connect(update_target)
            fields["direction"].currentTextChanged.connect(update_force)
            fields["angle"].valueChanged.connect(update_force)
            fields["magnitude"].valueChanged.connect(update_force)
            if entity.kind == "distributed":
                fields["end_magnitude"].valueChanged.connect(update_force)
            update_force()
        def apply():
            values = {key: (widget.currentData() if widget.property('enum_data') else widget.currentText()) if isinstance(widget, QComboBox) else widget.isChecked() if isinstance(widget, QCheckBox) else widget.value() for key, widget in fields.items()}
            if kind == "loads" and fields["angle"].value() == fields["angle"].property("initial_angle"):
                values["angle"] = fields["angle"].property("original_angle")
            if kind == "nodes" and values["support"] != "custom":
                for key in ("restraint_x", "restraint_y", "restraint_rz"):
                    values.pop(key)
            if kind == "nodes" and values["support"] != "inclined":
                values["support_angle"] = 0.
            elif kind == "nodes" and fields["support_angle"].value() == fields["support_angle"].property("initial_angle"):
                values["support_angle"] = fields["support_angle"].property("original_angle")
            for key, widget in fields.items():
                if isinstance(widget, QDoubleSpinBox) and widget.property("quantity"):
                    quantity = widget.property("quantity")
                    if kind == "loads" and key == "magnitude" and entity.kind == "point":
                        quantity = "moment" if values["direction"] == "MZ" else "force"
                    values[key] = 0. if key.startswith("settlement_") and not widget.isEnabled() else unit_value(widget, self.project.units, quantity)
            def mutate(project):
                target = getattr(project, kind)[name]
                for key, value in values.items():
                    setattr(target, key, value)
            self.edit(f"Edit {name}", mutate)
        button = QPushButton("Apply")
        button.clicked.connect(apply)
        self.form.addRow(button)
        delete = QPushButton("Delete")
        delete.clicked.connect(self.delete_selected)
        self.form.addRow(delete)
        if kind == "members":
            split = QPushButton("Split...")
            split.clicked.connect(self.split_selected_member)
            self.form.addRow(split)

    def split_selected_member(self):
        if not self.selected or self.selected[0] != "members":
            QMessageBox.information(self, "Split Member", "Select a member first.")
            return
        from PySide6.QtWidgets import QInputDialog
        name = self.selected[1]
        fraction, accepted = QInputDialog.getDouble(
            self, f"Split {name}", "Fraction from start", 0.5, 0.000001, 0.999999, 6
        )
        if accepted:
            self.edit(f"Split {name}", lambda project: project.split_member(name, fraction))

    def connect_intersections(self):
        before = len(self.project.members)
        self.edit("Connect intersections", lambda project: project.connect_intersections())
        added = len(self.project.members) - before
        if added:
            self.statusBar().showMessage(f"Connected intersections | {added} additional member segments | Results require analysis")

    def subdivide_selected_members(self):
        names = [name for kind, name in self.selections if kind == "members"]
        if not names:
            QMessageBox.information(self, "Subdivide Members", "Select one or more members first.")
            return
        from PySide6.QtWidgets import QInputDialog
        count, accepted = QInputDialog.getInt(self, "Subdivide Members",
            f"Equal segments per member ({len(names)} selected)", 2, 2, 100)
        if not accepted:
            return
        segments = {}
        revision = self.revision
        self.edit("Subdivide members", lambda project: segments.update(project.subdivide_members(names, count)))
        if self.revision != revision:
            self.select_many([("members", name) for values in segments.values() for name in values])
            self.statusBar().showMessage(f"Subdivided {len(names)} members into {len(self.selections)} segments | Results require analysis")

    def select_finding_entities(self, entities):
        if any(not self.entity_visible(kind, name) for kind, name in entities):
            from .organization import show_all
            show_all(self)
        if any(kind == "loads" for kind, name in entities):
            self.load_filter.setCurrentText("All load cases")
        self.set_mode("select")
        self.select_many(entities)
        self.statusBar().showMessage(f"Selected {len(self.selections)} entities from Model Findings")

    def fit_selection(self):
        if self.mcp_mode:
            return False
        from .view_focus import selection_bounds
        bounds = selection_bounds(self.project, self.selections)
        if bounds is None:
            self.statusBar().showMessage("Select geometry to fit", 4000)
            return False
        if any(kind == "surfaces" for kind, _ in self.selections):
            self.surface_visibility_action.setChecked(True)
        if any(kind == "loads" for kind, _ in self.selections) and self.view is self.spatial_view:
            self.view.show_loads.setChecked(True)
        self.view.focus_bounds(bounds)
        self.statusBar().showMessage(f"Focused {len(self.selections)} selected item(s)", 4000)
        return True

    def focus_finding_entities(self, entities):
        if self.mcp_mode:
            return
        self.select_finding_entities(entities)
        self.fit_selection()

    def cancel_interaction(self):
        if hasattr(self, "geometry_panel"):
            self.geometry_panel.clear_preview()
        self.set_mode("select")

    def review_node_merge(self, entities):
        if self.mcp_mode:
            return
        self.select_finding_entities(entities)
        from .geometry_panel import open_geometry_tool
        open_geometry_tool(self, 2)

    def construct_connection(self, operation):
        from .construction import ConnectionPreview, plan_connection
        title = "Perpendicular Connection" if operation == "perpendicular" else "Connect Member Midpoints"
        original = self.project.to_dict()
        try:
            plan = plan_connection(self.project, operation, self.selections)
        except ValueError as error:
            QMessageBox.warning(self, title, str(error))
            return
        dialog = ConnectionPreview(self, self.project, plan, title)
        accepted = dialog.exec() == QDialog.DialogCode.Accepted
        dialog.deleteLater()
        if not accepted:
            return
        if self.project.to_dict() != original:
            QMessageBox.warning(self, title, "The model changed while the preview was open. Open a new preview before applying.")
            return
        revision = self.revision
        def mutate(project):
            candidate = plan.definition.clone()
            project.nodes, project.members, project.loads, project.groups = (
                candidate.nodes,
                candidate.members,
                candidate.loads,
                candidate.groups,
            )
        self.edit(title, mutate)
        if self.revision != revision:
            self.select(("members", plan.connector))
            self.statusBar().showMessage(f"Created {plan.connector} | Results require analysis")

    def show_model_findings(self, messages, title):
        self.model_findings.show_findings(self.project, messages, title)
        self.findings_dock.show()
        self.findings_dock.raise_()

    def check_model(self):
        try:
            self.project.validate()
            issues = self.project.analysis_topology_issues() + self.project.analysis_release_issues()
        except ValueError as error:
            issues = [str(error)]
        if issues:
            self.show_model_findings(issues, "Model Check")
        else:
            self.model_findings.show_findings(self.project, [], "Model Check: no issues found")
            QMessageBox.information(self, "Model Check", "No geometry, connectivity, or release/load issues found.")

    def delete_selected(self):
        if self.selections:
            selections = list(self.selections)
            def mutate(project):
                for kind, name in selections:
                    if name in getattr(project, kind):
                        project.delete(kind, name)
            self.edit(f"Delete {len(selections)} selected" if len(selections) > 1 else f"Delete {selections[0][1]}", mutate)

    def add_load(self):
        if not self.selected or self.selected[0] not in ("nodes", "members"):
            QMessageBox.information(self, "Load", "Select a node or member first.")
            return
        kind, target = self.selected
        if kind == "members" and self.project.members[target].kind == "truss":
            QMessageBox.information(self, "Truss Load", "Truss members accept joint loads only. Select a node at a properly restrained or braced joint.")
            return
        if getattr(self.project, "dimension", "2D") == "3D":
            from .spatial_editor import add_load
            add_load(self)
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Load on {target}")
        dialog.setMinimumWidth(360)
        form = QFormLayout(dialog)
        load_type = QComboBox()
        load_type.addItems(["Point", "Distributed"] if kind == "members" else ["Point"])
        form.addRow("Type", load_type)
        direction = QComboBox()
        direction.addItems(load_directions(kind == "members", "point"))
        magnitude = number(-10)
        magnitude.setObjectName("load_magnitude")
        magnitude.setToolTip("Signed load value; a negative angled force reverses the specified angle")
        position = number(0.5, 0, 1)
        end_magnitude = number(-0.1, decimals=6)
        end_magnitude.setObjectName("load_end_magnitude")
        end_position = number(1, 0, 1, 6)
        form.addRow("Direction", direction)
        case = QComboBox()
        case.addItems(self.project.load_cases)
        case.setCurrentText(self.project.default_load_case)
        form.addRow("Case", case)
        form.addRow(self.project.units.force, magnitude)
        angle = number(-90, -360, 360, 4)
        angle.setObjectName("load_angle")
        angle.setToolTip("Global angle: 0 deg right, 90 deg up, -90 deg down; counterclockwise positive")
        form.addRow("Angle (deg)", angle)
        components = QLabel()
        components.setMinimumHeight(2 * components.fontMetrics().lineSpacing() + 4)
        form.addRow("Components", components)
        if kind == "members":
            form.addRow("Fraction from start", position)
        form.addRow(f"End ({self.project.units.intensity})", end_magnitude)
        form.addRow("End fraction", end_position)
        def update_type():
            distributed = load_type.currentText() == "Distributed"
            previous = direction.currentText()
            direction.blockSignals(True)
            direction.clear()
            choices = load_directions(kind == "members", "distributed" if distributed else "point")
            direction.addItems(choices)
            direction.setCurrentText(previous if previous in choices else "FY")
            direction.blockSignals(False)
            magnitude.setDecimals(6 if distributed else 4)
            magnitude.setValue(-0.1 if distributed else -10)
            position.setDecimals(6)
            position.setValue(0 if distributed else 0.5)
            form.labelForField(magnitude).setText(f"Start ({self.project.units.intensity})" if distributed else self.project.units.moment if direction.currentText() == "MZ" else self.project.units.force)
            if kind == "members":
                form.labelForField(position).setText("Start fraction" if distributed else "Fraction from start")
            form.setRowVisible(end_magnitude, distributed)
            form.setRowVisible(end_position, distributed)
            update_direction()
        def update_direction():
            chosen = direction.currentText()
            form.setRowVisible(angle, chosen in ("Angle", "Local angle"))
            form.setRowVisible(components, chosen == "Angle" or chosen.startswith("Local"))
            form.labelForField(angle).setText("Local angle (deg)" if chosen == "Local angle" else "Angle (deg)")
            angle.setToolTip("Counterclockwise from member start-to-end (+local x)" if chosen == "Local angle" else "Global angle: 0 deg right, 90 deg up, -90 deg down; counterclockwise positive")
            quantity = "intensity" if load_type.currentText() == "Distributed" else "moment" if chosen == "MZ" else "force"
            preview = Load("", target, chosen, self.project.units.from_display(magnitude.value(), quantity),
                           kind=load_type.currentText().lower(), angle=angle.value(),
                           end_magnitude=self.project.units.from_display(end_magnitude.value(), "intensity"))
            components.setText(component_preview(self.project, preview))
        direction.currentTextChanged.connect(update_direction)
        angle.valueChanged.connect(update_direction)
        magnitude.valueChanged.connect(update_direction)
        end_magnitude.valueChanged.connect(update_direction)
        direction.currentTextChanged.connect(lambda: form.labelForField(magnitude).setText(
            f"Start ({self.project.units.intensity})" if load_type.currentText() == "Distributed" else
            self.project.units.moment if direction.currentText() == "MZ" else self.project.units.force))
        load_type.currentTextChanged.connect(update_type)
        update_type()
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec():
            def mutate(project):
                name = project.next_name("L", project.loads)
                quantity = "intensity" if load_type.currentText() == "Distributed" else "moment" if direction.currentText() == "MZ" else "force"
                project.loads[name] = Load(name, target, direction.currentText(), project.units.from_display(magnitude.value(), quantity), position.value(),
                                           load_type.currentText().lower(), project.units.from_display(end_magnitude.value(), "intensity"), end_position.value(), case.currentText(), angle.value())
            self.edit("Add load", mutate)

    def assign_support(self):
        if not self.selected or self.selected[0] != "nodes":
            QMessageBox.information(self, "Support", "Select a node first.")
            return
        from PySide6.QtWidgets import QInputDialog
        name = self.selected[1]
        current = self.project.nodes[name].support
        choices = ["free", "pin", "roller", "fixed", "custom", "inclined"]
        value, accepted = QInputDialog.getItem(self, f"Support on {name}", "Type", choices, choices.index(current), False)
        if accepted:
            def assign(project):
                node = project.nodes[name]
                if value == "custom" and node.support != "custom":
                    if getattr(project, "dimension", "2D") == "3D":
                        from .spatial_model import RESTRAINT_FIELDS
                        for key, fixed in zip(RESTRAINT_FIELDS, node.restraints):
                            setattr(node, key, fixed)
                    else:
                        node.restraint_x, node.restraint_y, node.restraint_rz = node.restraints
                if value == "inclined" and node.support != "inclined" and hasattr(node, "z"):
                    from .spatial_model import RESTRAINT_FIELDS
                    for key in RESTRAINT_FIELDS:
                        setattr(node, key, False)
                node.support = value
                if value != "inclined":
                    node.support_angle = 0.
                    if hasattr(node, "support_elevation"):
                        node.support_elevation = 0.
                from .support_movements import clear_inapplicable_movements
                clear_inapplicable_movements(node)
            self.edit("Assign support", assign)

    def manage_joint_springs(self):
        if self.mcp_mode:return
        from .joint_spring_editor import JointSpringsDialog
        dialog=JointSpringsDialog(self,self.project)
        if dialog.exec()==QDialog.DialogCode.Accepted:
            from copy import deepcopy
            self.edit('Edit joint springs',lambda p:setattr(p,'joint_springs',deepcopy(dialog.project.joint_springs)))
        dialog.deleteLater()

    def manage_materials(self):
        from .materials import MaterialDialog
        MaterialDialog(self).exec()

    def manage_load_cases(self):
        from .load_cases import LoadCasesDialog
        LoadCasesDialog(self).exec()

    def manage_sections(self):
        from .sections import SectionDialog
        SectionDialog(self).exec()

    def manage_model_tables(self):
        from .model_tables import ModelTablesDialog
        dialog = ModelTablesDialog(self, self.project)
        if dialog.exec():
            def mutate(project):
                definition = dialog.definition.clone()
                for kind in ("nodes", "members", "loads", "groups"):
                    setattr(project, kind, getattr(definition, kind))
            self.edit("Edit model tables", mutate)

    def manage_analysis_method(self):
        from .analysis_method import settings_dialog
        dialog = settings_dialog(self, self.project)
        if dialog.exec():
            values = dialog.settings_values()
            def mutate(project):
                for key, value in values.items():
                    setattr(project, key, value)
            self.edit("Change analysis method", mutate)

    def manage_self_weight(self):
        from .self_weight import SelfWeightDialog
        dialog = SelfWeightDialog(self, self.project)
        if dialog.exec():
            case, factor = dialog.definition
            def mutate(project):
                project.self_weight_case, project.self_weight_factor = case, factor
            self.edit("Edit self-weight", mutate)

    def settings(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Grid")
        form = QFormLayout(dialog)
        fields = {}
        labels = {"grid": f"Grid ({self.project.units.length})"}
        for key, label in labels.items():
            fields[key] = unit_number(getattr(self.project, key), self.project.units, "length", 0, 1e12, 8)
            form.addRow(label, fields[key])
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec():
            def mutate(project):
                for key, widget in fields.items():
                    setattr(project, key, unit_value(widget, self.project.units))
            self.edit("Edit grid", mutate)

    def confirm_discard(self):
        if self.project.to_dict() == self.saved:
            return True
        answer = QMessageBox.question(self, "Unsaved Project", "Save changes before continuing?", QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel)
        if answer == QMessageBox.StandardButton.Save:
            return self.save_project()
        return answer == QMessageBox.StandardButton.Discard

    def load_project(self, project, path=None):
        self.isolated_group = None
        self.project_session = uuid.uuid4().hex
        self.automation_revision = 0
        self.selected = None
        self.replace_project(project)
        self.undo.clear()
        self.path = path
        self.saved = project.to_dict()
        self.clear_autosave()
        if path is not None:
            self.record_recent(path)
        self.set_mode("select")
        self.update_title()
        self.view.fit()

    def new_project(self):
        if self.confirm_discard():
            self.load_project(Project(unit_system=self.project.unit_system))

    def new_spatial_project(self):
        if self.confirm_discard():
            from .spatial_model import SpatialProject
            self.load_project(SpatialProject(unit_system=self.project.unit_system))

    def convert_spatial_project(self):
        if getattr(self.project, "dimension", "2D") != "2D" or not (self.project.members or self.project.joint_springs):
            return
        from .spatial_conversion import conversion_dialog, to_spatial
        dialog = conversion_dialog(self, self.project)
        if not dialog.exec():
            return
        try:
            converted = to_spatial(self.project, dialog.mode.currentData(),
                                   unit_value(dialog.offset, self.project.units))
        except ValueError as error:
            QMessageBox.warning(self, "Create 3D Copy", str(error))
            return
        directory = self.recovery.directory if self.recovery is not None else None
        window = MainWindow(directory, self.settings_store)
        window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        # Independent top-level windows must survive the source window closing.
        application = QApplication.instance()
        if not hasattr(application, "project_windows"):
            application.project_windows = set()
        application.project_windows.add(window)
        window.destroyed.connect(lambda: application.project_windows.discard(window))
        window.load_project(converted)
        window.saved = type(converted)(unit_system=converted.unit_system).to_dict()
        window.update_title()
        window.statusBar().showMessage(f"3D copy of {self.path.name if self.path else 'Untitled'} | "
                                      f"{dialog.mode.currentText()} | {converted.units.summary}")
        window.show()
        return window

    def add_spatial_node(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Add 3D Node")
        form = QFormLayout(dialog)
        fields = [unit_number(0, self.project.units, "length") for _ in range(3)]
        for axis, field in zip("XYZ", fields):
            form.addRow(f"{axis} ({self.project.units.length})", field)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec():
            coordinates = [unit_value(field, self.project.units) for field in fields]
            self.edit("Add 3D node", lambda project: project.node_at(*coordinates))

    def open_project(self):
        if not self.confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Open Project", "", "Brecon Project (*.pynite.json);;JSON (*.json)")
        if path:
            try:
                self.load_project(Project.open(path), Path(path))
            except Exception as error:
                QMessageBox.warning(self, "Open Project", str(error))

    def save_project(self, save_as=False):
        path = self.path
        if save_as or path is None:
            filename, _ = QFileDialog.getSaveFileName(self, "Save Project", str(path or "structure.pynite.json"), "Brecon Project (*.pynite.json)")
            if not filename:
                return False
            path = Path(filename)
        try:
            self.project.save(path)
        except Exception as error:
            QMessageBox.warning(self, "Save Project", str(error))
            return False
        self.path, self.saved = path, self.project.to_dict()
        self.clear_autosave()
        self.record_recent(path)
        self.update_title()
        return True

    def browse_examples(self):
        if self.mcp_mode:
            return
        from .example_browser import ExampleBrowser
        dialog = ExampleBrowser(self)
        accepted = dialog.exec() == QDialog.DialogCode.Accepted
        key = dialog.selected_key
        dialog.deleteLater()
        if accepted and key is not None:
            self.example(key)

    def example(self, key="simple_beam"):
        from .official_plate import PLATE_EXAMPLES, example_definition
        from .official_shell import SHELL_EXAMPLES, shell_example_definition
        if self.mcp_mode:
            return
        if key in PLATE_EXAMPLES:
            from .plate_workspace import PlateWorkspace
            dialog = PlateWorkspace(self, self.project.unit_system, example_definition(key, self.project.unit_system))
            dialog.setWindowTitle(PLATE_EXAMPLES[key] + " (Experimental)")
            dialog.exec()
            dialog.deleteLater()
            return
        if key in SHELL_EXAMPLES:
            self.show_shell_workspace(
                shell_example_definition(key, unit_system=self.project.unit_system),
                title=SHELL_EXAMPLES[key] + " (Experimental)",
            )
            return
        if not self.confirm_discard():
            return
        from .examples import EXAMPLES, example_project
        project = example_project(key, self.project.unit_system)
        self.load_project(project)
        self.saved = Project().to_dict()
        self.update_title()
        self.statusBar().showMessage(f"Example: {EXAMPLES[key]} | {project.units.summary}")
        from .steel_examples import NAMES as STEEL_EXAMPLES,example_settings
        if key in STEEL_EXAMPLES:
            from .pushover_jobs import controller
            steel=controller(self);steel.last_settings=example_settings(key)
            steel.show();steel.panel.set_inputs(steel.last_settings)
        if key == 'official_modal':
            from .modal_jobs import controller
            from .modal import ModalSettings
            modal=controller(self);modal.last_settings=ModalSettings('Mass',3,gravity=386.4)
            modal.show();modal.panel.set_inputs(modal.last_settings)

    def show_mesh_workspace(self, previous=None):
        from .mesh_workspace import MeshWorkspace
        from .mesh_model import MeshDefinition
        if self.mcp_mode:
            return
        spatial = getattr(self.project, "dimension", "2D") == "3D"
        definition = None
        validator = None
        if spatial:
            from .spatial_surfaces import put_surface
            definition = self.project.surfaces[previous] if previous is not None else MeshDefinition(
                name=self.project.next_name("S", {*self.project.surfaces, *self.project.nodes, *self.project.members, *self.project.loads, *self.project.joint_springs}), unit_system=self.project.unit_system)
            definition = MeshDefinition.from_dict(definition.to_dict())
            definition.unit_system = self.project.unit_system
            def validator(mesh):
                candidate = self.project.clone()
                put_surface(candidate, mesh, previous)
                candidate.validate()
        dialog = MeshWorkspace(self, self.project.unit_system, definition=definition, model_mode=spatial, model_validator=validator,
                               placement_project=self.project.clone() if spatial else None,
                               placement_selection=list(self.selections), auto_place=spatial and previous is None)
        if dialog.exec() == QDialog.DialogCode.Accepted and spatial:
            from .spatial_surfaces import put_surface
            self.edit("Edit surface" if previous else "Add surface", lambda p: put_surface(p, dialog.definition, previous))
            if dialog.definition.name in self.project.surfaces:
                self.select(("surfaces", dialog.definition.name))
                self.view.fit()
        dialog.deleteLater()

    def show_plate_workspace(self):
        from .plate_workspace import PlateWorkspace
        dialog = PlateWorkspace(self, self.project.unit_system)
        dialog.exec()
        dialog.deleteLater()

    def show_shell_workspace(self, definition=None, title=None):
        if self.mcp_mode:
            return
        if isinstance(definition, bool):
            definition = None
        from .shell_workspace import ShellWorkspace
        dialog = ShellWorkspace(self, self.project.unit_system, definition)
        if title:
            dialog.setWindowTitle(title)
        dialog.exec()
        dialog.deleteLater()

    def show_pushover_workspace(self):
        if not self.mcp_mode:
            from .pushover_jobs import controller
            controller(self).show()

    def show_modal_workspace(self):
        if not self.mcp_mode:
            from .modal_jobs import controller
            controller(self).show()

    def show_automation_server(self):
        from .automation_server import AutomationServer, AutomationPanel
        if self.automation_server is None:
            self.automation_server = AutomationServer(self)
            self.automation_panel = AutomationPanel(self, self.automation_server)
        self.automation_panel.show()
        self.automation_panel.raise_()
        self.automation_panel.activateWindow()

    def run_analysis(self, *, automatic=False, automation=False):
        if self.thread is not None:
            return
        from .spatial_surfaces import surface_analysis_issue
        from .analysis_method import analysis_method_issue
        surface_issue = analysis_method_issue(self.project) or surface_analysis_issue(self.project)
        if surface_issue:
            self.live_analysis.discard()
            self.statusBar().showMessage("Analysis unavailable: unsupported model configuration")
            if not automatic:
                QMessageBox.information(self, "Analysis Unavailable", surface_issue)
            return
        self.live_analysis.discard()
        self.analysis_kind = "static"
        self.analysis_automatic = automatic
        self.analysis_remote = automation
        self.analysis_error = ""
        self.analysis_job_id = uuid.uuid4().hex
        self.analysis_job_session = self.project_session
        if not automatic:
            self.view.cancel()
        self.analysis_revision = self.revision
        self.analysis_cancel_requested = False
        self.analyze_action.setEnabled(False)
        self.cancel_analysis_action.setEnabled(True)
        self.analysis_phase.setText("Starting analysis")
        self.results_panel.set_analysis_state("Analyzing", "Starting analysis")
        for widget in (self.analysis_phase, self.analysis_progress, self.analysis_cancel_button):
            widget.show()
        self.statusBar().showMessage("Analyzing | Previous results retained" if self.result is not None else "Analyzing...")
        self.thread = QThread(self)
        self.worker = AnalysisWorker(self.project.clone())
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.progress.connect(self.analysis_progressed)
        self.worker.finished.connect(self.analysis_finished)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.analysis_stopped)
        self.thread.start()

    def analysis_progressed(self, phase):
        if self.thread is not None and not self.analysis_cancel_requested:
            self.analysis_phase.setText(phase)
            self.analysis_phase.setToolTip(phase)
            if not self.live_analysis.pending:
                self.results_panel.set_analysis_state("Analyzing", phase)

    def cancel_analysis(self, *, user_requested=True):
        if getattr(self, 'analysis_kind', 'static') == 'modal' and self.thread is not None:
            from .modal_jobs import controller
            controller(self).cancel()
            return
        if getattr(self,'analysis_kind','static')=='steel_pushover' and self.thread is not None:
            from .pushover_jobs import controller
            controller(self).cancel()
            return
        pending = self.live_analysis.pending or self.live_analysis.deferred is not None
        if user_requested:
            self.live_analysis.discard()
        if self.thread is None or self.worker is None:
            if user_requested and pending:
                self.cancel_analysis_action.setEnabled(False)
                self.results_panel.set_analysis_state("Cancelled", "Pending live recalculation cancelled; edit again or use Analyze.")
                self.statusBar().showMessage("Pending live recalculation cancelled")
            return
        self.analysis_cancel_requested = True
        self.worker.cancel()
        self.cancel_analysis_action.setEnabled(False)
        self.analysis_phase.setText("Cancelling analysis")
        self.results_panel.set_analysis_state("Cancelling")
        self.statusBar().showMessage("Cancelling analysis...")

    def analysis_stopped(self):
        # finished can precede deferred worker destruction, which needs the GIL.
        # Never let QThread's destructor join that cleanup on the GUI thread.
        if not self.thread.wait(0):
            QTimer.singleShot(10, self.analysis_stopped)
            return
        self.thread.deleteLater()
        self.thread = None
        self.worker = None
        if hasattr(self, "_modal_controller"):
            self._modal_controller.changed.emit()
        if hasattr(self, "_pushover_controller"):
            self._pushover_controller.changed.emit()
        self.analyze_action.setEnabled(True)
        self.cancel_analysis_action.setEnabled(self.live_analysis.pending or self.live_analysis.deferred is not None)
        for widget in (self.analysis_phase, self.analysis_progress, self.analysis_cancel_button):
            widget.hide()
        if self.close_after_analysis:
            self.close_after_analysis = False
            QTimer.singleShot(0, self.close)
        else:
            self.live_analysis.try_start()

    def analysis_finished(self, result, error):
        self.analysis_error = error or ""
        if self.analysis_cancel_requested or error == CANCELLED:
            if self.live_analysis.pending:
                self.results_panel.set_analysis_state("Pending", "Waiting to analyze the latest model revision.")
                return
            self.results_panel.set_analysis_state("Cancelled")
            self.statusBar().showMessage("Analysis cancelled | Previous results retained" if self.result is not None else "Analysis cancelled")
            return
        if self.analysis_revision != self.revision or (self.analysis_job_session is not None and
                self.analysis_job_session != self.project_session):
            self.analysis_error = "Model changed during analysis; the result was discarded."
            if self.live_analysis.pending:
                self.results_panel.set_analysis_state("Pending", "Waiting to analyze the latest model revision.")
                return
            self.results_panel.set_analysis_state("Outdated", "Model changed during analysis; run analysis again.")
            self.statusBar().showMessage("Model changed during analysis. Run analysis again.")
            return
        if self.analysis_automatic and self.live_analysis.is_editing():
            self.live_analysis.defer(result, error)
            return
        if error:
            self.results_panel.set_analysis_state("Failed", error)
            self.show_model_findings(error.split("\n\n"), "Analysis failed")
            self.statusBar().showMessage("Analysis failed | Previous results retained" if self.result is not None else "Analysis failed")
            if not self.analysis_automatic and not self.analysis_remote and not self.mcp_mode:
                QMessageBox.warning(self, "Analysis", error)
            return
        self.result = result
        self.model_findings.show_findings(self.project, [], "Analysis complete")
        self.results_panel.set_analysis_state("Current")
        self.export_menu.setEnabled(True)
        self.result_combination.blockSignals(True)
        self.result_combination.clear()
        self.result_combination.addItems(list(result.solver.load_combos))
        self.result_combination.setCurrentText(result.combination)
        self.result_combination.blockSignals(False)
        self.result_combination.setEnabled(True)
        self.select_result_combination(result.combination)
        if self.workspaces.current == "results":
            self.results_dock.show()
        self.deformed_action.setEnabled(True)
        self.diagrams_action.setEnabled(True)
        self.animation_action.setEnabled(True)
        from .diagrams import DiagramDialog
        for dialog in self.findChildren(DiagramDialog):
            dialog.update_snapshot_status()
        from .spatial_diagrams import SpatialDiagramDialog
        for dialog in self.findChildren(SpatialDiagramDialog):
            dialog.update_snapshot_status()

    def update_support_reaction_label(self):
        if getattr(self.project, "dimension", "2D") == "3D":
            from .spatial_editor import update_inspector_results
            update_inspector_results(self)
        label = self.inspector.findChild(QLabel, "inclined_normal_reaction")
        if label is None:
            return
        row = (getattr(self.result.solver, "_pynitegui_support_reactions", {}).get(self.result.combination, {}).get(label.property("node_id"))
               if self.result is not None else None)
        if row:
            label.setText(f"{self.project.units.to_display(row['normal_reaction_kip'], 'force'):.6g} {self.project.units.force}")
            orientation = (f"tangent {row['tangent_angle_deg']:g} deg" if "tangent_angle_deg" in row else
                           f"normal az {row['normal_azimuth_deg']:g}, el {row['normal_elevation_deg']:g} deg")
            label.setToolTip(f"{self.result.combination} | Snapshot {self.result.snapshot_id} | Solved {orientation}")
        else:
            label.setText("Analyze to inspect")
            label.setToolTip("")

    def select_result_combination(self, name):
        if self.result is None or not name:
            return
        self.result = self.result.for_combination(name)
        result = self.result
        self.results_panel.update_results(self.project, result)
        self.results_dock.setWindowTitle(f"Results - {result.combination}")
        self.view.redraw()
        self.update_support_reaction_label()
        if self.results_panel.analysis_state == "Current":
            self.statusBar().showMessage(f"Analysis complete | {result.combination} | {self.project.units.summary}")
        else:
            self.statusBar().showMessage(f"{self.results_panel.analysis_state} | Showing previous {result.combination} results | {self.project.units.summary}")

    def open_result_member(self, name):
        self.select(("members", name))
        dialog = self.diagrams()
        if dialog is not None:
            for index in range(dialog.tabs.count()):
                if dialog.tabs.tabText(index) == "Member Detail":
                    dialog.tabs.setCurrentIndex(index)
                    break

    def animate_deformation(self):
        if self.result is None or self.mcp_mode:
            return
        from .deformation_animation import StaticDeformationDialog
        dialog = StaticDeformationDialog(self, self.project, self.result)
        dialog.show()
        return dialog

    def diagrams(self):
        if self.result is None:
            QMessageBox.information(self, "Diagrams", "Run analysis on the current model first.")
            return
        if getattr(self.project, "dimension", "2D") == "3D":
            from .spatial_diagrams import SpatialDiagramDialog
            selected = self.selected[1] if self.selected and self.selected[0] == "members" else None
            dialog = SpatialDiagramDialog(self, self.project, self.result, selected)
            dialog.show()
            return dialog
        from .diagrams import DiagramDialog
        selected = self.selected[1] if self.selected and self.selected[0] == "members" else None
        dialog = DiagramDialog(self, self.project, self.result, selected)
        dialog.show()
        return dialog

    def clear_autosave(self):
        self.last_autosave = None
        if self.recovery is not None:
            try:
                self.recovery.clear()
            except OSError as error:
                self.statusBar().showMessage(f"Could not clear recovery snapshot: {error}", 6000)

    def autosave_now(self):
        if self.recovery is None:
            return False
        data = self.project.to_dict()
        if data == self.saved:
            self.clear_autosave()
            return True
        signature = (data, self.saved, str(self.path))
        if signature == self.last_autosave and self.recovery.path.exists():
            return True
        try:
            self.recovery.write(self.project, self.saved, self.path)
            self.last_autosave = signature
            return True
        except (OSError, ValueError) as error:
            self.statusBar().showMessage(f"Autosave failed: {error}", 10000)
            return False

    def recover_snapshot(self, path):
        from .recovery import RecoveryStore
        project, original, saved = RecoveryStore.read(path)
        if not self.confirm_discard():
            return False
        self.load_project(project, original if original and original.exists() else None)
        self.saved = saved
        self.update_title()
        if self.autosave_now():
            if self.recovery is not None and Path(path) != self.recovery.path:
                Path(path).unlink(missing_ok=True)
        return True

    def offer_recovery(self):
        if self.recovery is None:
            return
        snapshots = self.recovery.snapshots()
        if self.recovery.errors:
            QMessageBox.warning(self, "Recovery", "Some recovery files could not be read and have been left untouched in:\n" + str(self.recovery.directory))
        if not snapshots:
            self.statusBar().showMessage("No interrupted-session recovery snapshots found", 6000)
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Recover Unsaved Projects")
        dialog.resize(700, 320)
        layout = QVBoxLayout(dialog)
        table = QTableWidget(len(snapshots), 3)
        table.setHorizontalHeaderLabels(["Project", "Snapshot (UTC)", "Original file"])
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        for row, (_, payload) in enumerate(snapshots):
            original = payload.get("original_path")
            for col, text in enumerate((Path(original).name if original else "Untitled", payload["updated_at"], original or "-")):
                item = QTableWidgetItem(text)
                item.setToolTip(text)
                table.setItem(row, col, item)
        table.resizeColumnsToContents()
        table.selectRow(0)
        layout.addWidget(table)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        recover = buttons.addButton("Recover", QDialogButtonBox.ButtonRole.ActionRole)
        discard = buttons.addButton("Discard Snapshot", QDialogButtonBox.ButtonRole.ActionRole)
        def recover_selected():
            if table.currentRow() < 0:
                return
            try:
                if self.recover_snapshot(snapshots[table.currentRow()][0]):
                    dialog.accept()
            except (OSError, ValueError, KeyError, TypeError) as error:
                QMessageBox.warning(dialog, "Recovery", str(error))
        def discard_selected():
            row = table.currentRow()
            if row < 0:
                return
            if QMessageBox.question(dialog, "Discard Recovery", "Permanently discard this unsaved snapshot?",
                                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                    QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
                try:
                    snapshots[row][0].unlink(missing_ok=True)
                    snapshots.pop(row)
                    table.removeRow(row)
                    if not snapshots:
                        dialog.reject()
                    else:
                        table.selectRow(min(row, len(snapshots) - 1))
                except OSError as error:
                    QMessageBox.warning(dialog, "Recovery", str(error))
        recover.clicked.connect(recover_selected)
        discard.clicked.connect(discard_selected)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.exec()

    def record_recent(self, path):
        if self.settings_store is None:
            return
        path = str(Path(path).resolve())
        from .recent_projects import recent_paths
        recent = [str(item) for item in recent_paths(self.settings_store)]
        self.settings_store.setValue("recent_projects", [path, *(item for item in recent if item != path)][:10])
        self.update_recent_menu()

    def update_recent_menu(self):
        from .recent_projects import update_menu
        update_menu(self)

    def open_recent(self, path):
        path = Path(path)
        from .recent_projects import available
        if not available(path):
            self.update_recent_menu()
            QMessageBox.warning(self, "Open Project", "This recent project is unavailable. Check that its drive or folder is accessible.\n\n" + str(path))
            return
        if not self.confirm_discard():
            return
        try:
            self.load_project(Project.open(path), path)
        except (OSError, ValueError, KeyError, TypeError) as error:
            QMessageBox.warning(self, "Open Project", str(error))

    def closeEvent(self, event):
        self.automation_mode.set_enabled(False)
        self.live_analysis.discard()
        if self.thread is not None:
            self.close_after_analysis = True
            self.cancel_analysis()
            event.ignore()
        elif self.confirm_discard():
            if self.automation_server is not None:
                self.automation_server.stop()
            self.clear_autosave()
            self.autosave_timer.stop()
            event.accept()
        else:
            event.ignore()


def configure_application_identity(application):
    # Keep recovery snapshots discoverable at their original cross-platform path.
    # Only the visible application name changes; no user files are moved.
    application.setApplicationName("PyniteGUI")
    recovery = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)) / "recovery"
    application.setApplicationName("Brecon")
    return recovery


def main():
    from multiprocessing import freeze_support
    freeze_support()
    from .graphics import configure_graphics, launch_options
    # Retain the preferences namespace used by existing installations.
    settings = QSettings("PyniteGUI", "PyniteGUI")
    mode, arguments = launch_options(sys.argv, settings.value("graphics", "auto"))
    try:
        configure_graphics(mode)
    except ValueError as error:
        raise SystemExit("Invalid QTWEBENGINE_CHROMIUM_FLAGS: " + str(error)) from error
    application = QApplication.instance() or QApplication(arguments)
    application.setProperty("pynitegui_graphics", mode)
    recovery_directory = configure_application_identity(application)
    from pynitegui import __version__
    application.setApplicationVersion(__version__)
    configure_theme(application)
    from .window_controls import install_window_controls
    install_window_controls(application)
    window = MainWindow(recovery_directory, settings)
    window.show()
    QTimer.singleShot(0, window.offer_recovery)
    from .shutdown import TerminalShutdown
    application.terminal_shutdown = TerminalShutdown(application)
    try:
        exit_code = application.exec()
    finally:
        application.terminal_shutdown.restore()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
