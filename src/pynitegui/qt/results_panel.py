"""Sortable, entity-linked tables for the current analysis snapshot."""
from PySide6.QtCore import QItemSelectionModel, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView, QLabel, QStyledItemDelegate, QTabWidget, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)


IDENTITY_ROLE = int(Qt.ItemDataRole.UserRole) + 1


class ResultItem(QTableWidgetItem):
    def __init__(self, value):
        super().__init__()
        if isinstance(value, (int, float)):
            value = float(value)
        self.setData(Qt.ItemDataRole.DisplayRole, value)
        self.setData(Qt.ItemDataRole.UserRole, value)
        if value == "n/a":
            self.setToolTip("Released member ends rotate independently; no shared nodal rotation is defined.")


class ResultDelegate(QStyledItemDelegate):
    def displayText(self, value, locale):
        return f"{value:.6g}" if isinstance(value, (int, float)) else str(value)


class ResultsPanel(QWidget):
    entities_selected = Signal(object)
    member_activated = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.owner = parent
        self.project = self.result = None
        self.selections = []
        self.syncing = False
        self.source_table = None
        self.members_loaded = False
        self.analysis_state = "Not analyzed"
        self.state_detail = ""
        self.equilibrium = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.snapshot = QLabel("Run analysis to show results.")
        self.snapshot.setWordWrap(True)
        self.snapshot.setTextFormat(Qt.TextFormat.PlainText)
        self.snapshot.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.snapshot)
        self.tabs = QTabWidget()
        self.tables = {}
        for key, title in (("nodes", "Nodes"), ("displacements", "Displacements"),
                           ("reactions", "Reactions"), ("members", "Member forces")):
            table = QTableWidget(0, 1)
            table.setObjectName("result_" + key)
            table.setItemDelegate(ResultDelegate(table))
            table.setMinimumHeight(120)
            table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
            table.setSortingEnabled(True)
            table.sortItems(0, Qt.SortOrder.AscendingOrder)
            table.itemSelectionChanged.connect(lambda key=key: self.table_selection(key))
            self.tables[key] = table
            self.tabs.addTab(table, title)
        self.tables["members"].itemDoubleClicked.connect(self.activate_member)
        self.tables["members"].setToolTip("Select rows to highlight members. Double-click for Member Detail. Minimum/Maximum columns are independent extrema, not one common station.")
        self.joint_table=QTableWidget(0,1)
        self.joint_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.joint_table.setObjectName('result_joint_springs')
        self.joint_tab=self.tabs.addTab(self.joint_table,'Joint springs')
        self.tabs.setTabVisible(self.joint_tab,False)
        self.active_states = QTableWidget(0,1)
        self.active_states.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.active_states.setObjectName('result_active_states')
        self.active_states.setToolTip('Trial axial force is tension-positive. Inactive bars carry zero force; trial force indicates whether they should reactivate. Neutral means within the switch tolerance. One-way spring trials are global displacement, not reaction.')
        self.active_tab = self.tabs.addTab(self.active_states, 'Active state')
        self.tabs.setTabVisible(self.active_tab, False)
        self.iterations = QTableWidget(0, 1)
        self.iterations.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.iterations.setObjectName('result_iterations')
        self.iteration_tab = self.tabs.addTab(self.iterations, 'Iterations')
        self.tabs.setTabVisible(self.iteration_tab, False)
        equilibrium_page = QWidget()
        equilibrium_layout = QVBoxLayout(equilibrium_page)
        equilibrium_layout.setContentsMargins(0, 0, 0, 0)
        self.equilibrium_summary = QLabel("Run analysis to check global equilibrium.")
        self.equilibrium_summary.setWordWrap(True)
        self.equilibrium_summary.setTextFormat(Qt.TextFormat.PlainText)
        equilibrium_layout.addWidget(self.equilibrium_summary)
        self.equilibrium_table = QTableWidget()
        self.equilibrium_table.setObjectName("result_equilibrium")
        self.equilibrium_table.setItemDelegate(ResultDelegate(self.equilibrium_table))
        self.equilibrium_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.equilibrium_table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        equilibrium_layout.addWidget(self.equilibrium_table)
        self.tabs.addTab(equilibrium_page, "Equilibrium")
        from .surface_results_panel import SurfaceResultsPanel
        self.surfaces = SurfaceResultsPanel(self)
        self.surface_tab = self.tabs.addTab(self.surfaces, "Slabs")
        self.tabs.setTabVisible(self.surface_tab, False)
        self.active_states.setRowCount(0)
        self.iterations.setRowCount(0)
        self.tabs.setTabVisible(self.iteration_tab, False)
        self.tabs.setTabVisible(self.active_tab, False)
        self.tabs.currentChanged.connect(self.tab_changed)
        self.tabs.setEnabled(False)
        layout.addWidget(self.tabs)

    def set_headers(self, project):
        units = project.units
        spatial = getattr(project, "dimension", "2D") == "3D"
        dofs = ("DX", "DY", "DZ", "RX", "RY", "RZ") if spatial else ("DX", "DY", "RZ")
        forces = ("FX", "FY", "FZ", "MX", "MY", "MZ") if spatial else ("FX", "FY", "MZ")
        motions = [f"{dof} ({units.length if dof.startswith('D') else 'rad'})" for dof in dofs]
        reactions = [f"{force} ({units.force if force.startswith('F') else units.moment})" for force in forces]
        members = ("N", "Vy", "Vz", "T", "My", "Mz", "dy", "dz") if spatial else ("N", "Fy", "Mz", "dy")
        quantities = ("force", "force", "force", "moment", "moment", "moment", "length", "length") if spatial else ("force", "force", "moment", "length")
        headers = {"nodes": ["Node", *motions, *reactions], "displacements": ["Node", *motions],
                   "reactions": ["Node", *reactions],
                   "members": ["Member", "Station", f"x ({units.length})",
                               *(f"{label} ({getattr(units, quantity)})" for label, quantity in zip(members, quantities))]}
        for key, labels in headers.items():
            table = self.tables[key]
            table.setColumnCount(len(labels))
            table.setHorizontalHeaderLabels(labels)

    def clear(self, project):
        self.project, self.result = project, None
        self.joint_table.setRowCount(0);self.tabs.setTabVisible(self.joint_tab,False)
        # Unilateral rows belong to the discarded snapshot, never to the new model.
        for table, tab in ((self.active_states, self.active_tab), (self.iterations, self.iteration_tab)):
            table.clearContents()
            table.setRowCount(0)
            self.tabs.setTabVisible(tab, False)
        self.equilibrium = None
        self.selections = []
        self.members_loaded = False
        for table in self.tables.values():
            table.blockSignals(True)
            table.setRowCount(0)
            table.blockSignals(False)
        self.set_headers(project)
        self.equilibrium_table.setRowCount(0)
        self.equilibrium_summary.setText("Run analysis to check global equilibrium.")
        self.set_analysis_state("Outdated", "Model changed; run analysis to show current results.")
        self.tabs.setEnabled(False)
        self.surfaces.set_snapshot(project, None)
        self.tabs.setTabVisible(self.surface_tab, False)

    def update_results(self, project, result):
        from .reports import result_table
        headers, rows = result_table(project, result, "nodes")
        if self.result is None or self.result.snapshot_id != result.snapshot_id:
            self.analysis_state, self.state_detail = "Current", ""
        self.project, self.result = project, result
        joint_headers,joint_rows=result_table(project,result,'joint_springs')
        self.joint_table.setColumnCount(len(joint_headers));self.joint_table.setHorizontalHeaderLabels(joint_headers)
        self.populate(self.joint_table,joint_headers,joint_rows)
        self.tabs.setTabVisible(self.joint_tab,bool(project.joint_springs))
        iterative = getattr(result.solver, '_brecon_iterations', {}).get(result.combination)
        self.tabs.setTabVisible(self.active_tab, iterative is not None)
        self.tabs.setTabVisible(self.iteration_tab, iterative is not None)
        if iterative is not None:
            from .unilateral import active_state_table
            active_headers, active_rows = active_state_table(project,result)
            self.active_states.setColumnCount(len(active_headers))
            self.active_states.setHorizontalHeaderLabels(active_headers)
            self.populate(self.active_states, active_headers, active_rows)
            iteration_headers, iteration_rows = result_table(project, result, 'iterations')
            self.iterations.setColumnCount(len(iteration_headers))
            self.iterations.setHorizontalHeaderLabels(iteration_headers)
            self.populate(self.iterations, iteration_headers, iteration_rows)
        has_surfaces = bool(getattr(result.solver, "_pynitegui_surfaces", {}))
        self.tabs.setTabVisible(self.surface_tab, has_surfaces)
        self.surfaces.set_snapshot(project, result if has_surfaces else None)
        self.members_loaded = False
        self.set_headers(project)
        self.fill("nodes", headers, rows, "nodes")
        count = (len(headers) - 1) // 2
        self.fill("displacements", headers[:count + 1], [row[:count + 1] for row in rows], "nodes")
        self.fill("reactions", [headers[0], *headers[count + 1:]], [[row[0], *row[count + 1:]] for row in rows], "nodes")
        table = self.tables["members"]
        table.blockSignals(True)
        table.setRowCount(0)
        table.blockSignals(False)
        self.tabs.setEnabled(True)
        self.set_analysis_state(self.analysis_state, self.state_detail)
        self.update_equilibrium()
        if self.tabs.currentWidget() is table:
            self.load_members()
        self.sync_selection(self.selections, reveal=False)

    def fill(self, key, headers, rows, kind):
        table = self.tables[key]
        self.populate(table, headers, rows, kind)

    @staticmethod
    def populate(table, headers, rows, kind=None):
        table.blockSignals(True)
        sorting = table.isSortingEnabled()
        table.setSortingEnabled(False)
        table.clearContents()
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setRowCount(len(rows))
        for row, values in enumerate(rows):
            for column, value in enumerate(values):
                item = ResultItem(value)
                if column == 0 and kind is not None:
                    item.setData(IDENTITY_ROLE, (kind, values[0]))
                table.setItem(row, column, item)
        table.setSortingEnabled(sorting)
        table.resizeColumnsToContents()
        table.blockSignals(False)

    def load_members(self):
        if self.result is None or self.members_loaded:
            return
        from .reports import result_table
        headers, rows = result_table(self.project, self.result, "members")
        self.fill("members", headers, rows, "members")
        self.members_loaded = True

    def table_selection(self, key):
        if self.syncing or self.result is None:
            return
        table = self.tables[key]
        identities = [table.item(index.row(), 0).data(IDENTITY_ROLE)
                      for index in table.selectionModel().selectedRows()]
        # Qt is still changing this table's selection while emitting its signal.
        # Synchronize other views without mutating the originating selection.
        self.source_table = table
        try:
            self.entities_selected.emit(list(dict.fromkeys(tuple(identity) for identity in identities)))
        finally:
            self.source_table = None

    def sync_selection(self, selections, reveal=True):
        self.selections = list(selections)
        if self.result is None or self.syncing:
            return
        self.syncing = True
        try:
            selected = set(tuple(selection) for selection in selections)
            kinds = {kind for kind, _ in selected}
            if reveal and kinds == {"members"}:
                self.tabs.setCurrentWidget(self.tables["members"])
                self.load_members()
            elif reveal and kinds == {"nodes"} and self.tabs.currentWidget() not in (
                    self.tables["nodes"], self.tables["displacements"], self.tables["reactions"]):
                self.tabs.setCurrentWidget(self.tables["nodes"])
            elif reveal and kinds == {"surfaces"} and self.tabs.isTabVisible(self.surface_tab):
                name = next(iter(selected))[1]
                self.surfaces.surface.blockSignals(True)
                self.surfaces.surface.setCurrentText(name)
                self.surfaces.surface.blockSignals(False)
                self.surfaces.dirty = True
                self.tabs.setCurrentWidget(self.surfaces)
                self.surfaces.ensure_loaded()
            for table in self.tables.values():
                if table is self.source_table:
                    continue
                table.blockSignals(True)
                current = table.currentItem()
                keep_current = current is not None and tuple(table.item(current.row(), 0).data(IDENTITY_ROLE)) in selected
                table.clearSelection()
                first = None
                for row in range(table.rowCount()):
                    item = table.item(row, 0)
                    if tuple(item.data(IDENTITY_ROLE)) in selected:
                        table.selectionModel().select(table.model().index(row, 0),
                            QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows)
                        first = first or item
                if first is not None:
                    table.setCurrentItem(current if keep_current else first, QItemSelectionModel.SelectionFlag.NoUpdate)
                    table.scrollToItem(current if keep_current else first)
                else:
                    table.setCurrentItem(None)
                table.blockSignals(False)
        finally:
            self.syncing = False

    def tab_changed(self, _):
        if hasattr(self.owner, "canvas_results"):
            self.owner.canvas_results.setVisible(self.tabs.currentWidget() is not self.surfaces)
        if self.tabs.currentWidget() is self.surfaces:
            self.surfaces.ensure_loaded()
        if self.tabs.currentWidget() is self.tables["members"]:
            self.load_members()
        self.sync_selection(self.selections, reveal=False)

    def activate_member(self, item):
        identity = self.tables["members"].item(item.row(), 0).data(IDENTITY_ROLE)
        if self.result is not None and identity:
            self.member_activated.emit(identity[1])

    def set_analysis_state(self, state, detail=""):
        self.analysis_state, self.state_detail = state, detail
        if self.result is None:
            self.snapshot.setText(state + (" | " + detail if detail else " | No result snapshot"))
            self.snapshot.setToolTip(detail)
            return
        result = self.result
        qualifier = "Analysis" if state == "Current" else "Showing previous analysis"
        self.snapshot.setText(f"{state} | {qualifier} {result.snapshot_id} | {result.combination} | {result.method_label} | {self.project.units.summary}")
        iteration = getattr(result.solver, '_brecon_iterations', {}).get(result.combination)
        if iteration is not None:
            self.snapshot.setText(self.snapshot.text()+f" | Converged: {iteration['iterations']} iterations / {iteration['load_steps']} load steps")
        self.snapshot.setToolTip(f"{detail}\nAnalyzed (UTC): {result.analyzed_at}\nModel signature: {result.model_signature}".strip())

    def update_equilibrium(self):
        from .equilibrium import check_equilibrium, RELATIVE_TOLERANCE, FORCE_TOLERANCE, MOMENT_TOLERANCE
        check = self.equilibrium = check_equilibrium(self.project, self.result)
        units = self.project.units
        origin = ", ".join(f"{units.to_display(value, 'length'):.6g}" for value in
                           (check.origin if self.result.spatial else check.origin[:2]))
        outcome = "Within numerical tolerance" if check.passed else "Outside numerical tolerance"
        basis = ("Global force components" if check.note else
                 f"Global components; moments about {check.origin_node} ({origin}) {units.length}")
        self.equilibrium_summary.setText(
            f"{outcome} | {basis}.\n"
            "Includes factored manual loads, self-weight and all support reactions. Balance alone does not verify structural design."
            + ("\n" + check.note if check.note else ""))
        self.equilibrium_summary.setToolTip(
            f"Tolerance = absolute floor + {RELATIVE_TOLERANCE:g} × sum of absolute load/reaction contributions.\n"
            f"Canonical absolute floors: {FORCE_TOLERANCE:g} kip; {MOMENT_TOLERANCE:g} kip-in.\n"
            "Distributed loads are integrated over their actual loaded spans, including sign-changing distributions.")
        rows = [[f"{row.component} ({getattr(units, row.quantity)})",
                 *(units.to_display(value, row.quantity) for value in
                   (row.applied, row.reaction, row.residual, row.tolerance)),
                 "Within" if row.passed else "Outside"] for row in check.rows]
        self.populate(self.equilibrium_table, ["Component", "Applied", "Reactions", "Residual", "Tolerance", "Check"], rows)
