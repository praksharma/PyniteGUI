"""Per-window manual input lock with an always-available native release button."""
from PySide6.QtCore import QObject, QEvent, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication, QDialog, QDockWidget, QMenuBar, QToolBar, QWidget
from shiboken6 import isValid


class AutomationMode(QObject):
    changed = Signal()
    INPUT_EVENTS = {QEvent.Type.KeyPress, QEvent.Type.KeyRelease, QEvent.Type.Shortcut,
                    QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease,
                    QEvent.Type.MouseButtonDblClick, QEvent.Type.MouseMove, QEvent.Type.Wheel,
                    QEvent.Type.ContextMenu, QEvent.Type.InputMethod, QEvent.Type.TouchBegin,
                    QEvent.Type.TouchUpdate, QEvent.Type.TouchEnd, QEvent.Type.DragEnter,
                    QEvent.Type.DragMove, QEvent.Type.Drop, QEvent.Type.TabletPress,
                    QEvent.Type.TabletMove, QEvent.Type.TabletRelease}

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.locked = []
        self.filtered = []
        self.action = QAction("MCP mode", self)
        self.action.setCheckable(True)
        self.action.setEnabled(False)
        self.action.setToolTip("Only while the automation server runs: lock manual controls. Entering cancels drawing and discards unapplied inspector inputs. Click again to unlock.")
        self.action.toggled.connect(self.set_enabled)

    def sync_server(self):
        server = self.window.automation_server
        running = server is not None and server.state == "Running" and server.bridge.active
        if not running and self.window.mcp_mode:
            self.set_enabled(False)
        self.action.setEnabled(running)

    def _menu_bar(self):
        # Never call QMainWindow.menuBar() when client controls use setMenuWidget(container),
        # because Qt replaces the custom menu widget with a new empty QMenuBar.
        widget = self.window.menuWidget()
        if isinstance(widget, QMenuBar):
            return widget
        return widget.findChild(QMenuBar) if widget is not None else None

    def set_enabled(self, enabled):
        window = self.window
        server = window.automation_server
        if enabled and (server is None or server.state != "Running" or not server.bridge.active):
            enabled = False
        if enabled == window.mcp_mode:
            self.action.setChecked(enabled)
            return
        if enabled:
            modal = QApplication.activeModalWidget()
            if self.owns(modal):
                self.action.setChecked(False)
                window.statusBar().showMessage("Finish the open dialog before entering MCP mode.")
                return
            if hasattr(window, "geometry_panel"):
                window.geometry_panel.clear_preview()
            window.set_mode("select")
            window.mcp_mode = True
            window.refresh()  # Explicit handover discards unapplied inspector drafts and syncs mode-aware windows.
            # Application-wide Python filters also wrap private Chromium
            # objects during destruction, which can crash Shiboken on macOS.
            # Keep filters on this editor's known widgets/actions instead.
            self.sync_filters()
            menu_bar = self._menu_bar()
            controls = [*([menu_bar] if menu_bar is not None else []), window.centralWidget(), window.unit_selector,
                        window.analysis_cancel_button, *window.findChildren(QToolBar),
                        *window.findChildren(QDockWidget), *window.findChildren(QDialog)]
            self.locked = [(control, control.isEnabled()) for control in dict.fromkeys(controls)
                           if control is not window.automation_panel]
            for control, _ in self.locked:
                control.setEnabled(False)
            self.action.setText("Leave MCP mode")
            window.statusBar().showMessage("MCP mode | Manual controls locked; automation server controls this project")
        else:
            window.mcp_mode = False
            for control in self.filtered:
                if isValid(control):
                    control.removeEventFilter(self)
            self.filtered.clear()
            for control, previously_enabled in self.locked:
                try:
                    if control is window.analysis_cancel_button and control.defaultAction() is not None:
                        control.setEnabled(control.defaultAction().isEnabled())
                    else:
                        control.setEnabled(previously_enabled)
                except RuntimeError:  # A nonmodal results window may have been destroyed.
                    pass
            self.locked.clear()
            self.action.setText("MCP mode")
            window.statusBar().showMessage("Manual controls unlocked")
        self.action.setChecked(enabled)
        self.changed.emit()
        if hasattr(window, "_modal_controller"):
            window._modal_controller.changed.emit()
        if hasattr(window, "_pushover_controller"):
            window._pushover_controller.changed.emit()

    def sync_filters(self):
        if not self.window.mcp_mode:
            return
        current = [self.window, *self.window.findChildren(QWidget), *self.window.findChildren(QAction)]
        previous = {id(control) for control in self.filtered if isValid(control)}
        current_ids = {id(control) for control in current}
        for control in self.filtered:
            if isValid(control) and id(control) not in current_ids:
                control.removeEventFilter(self)
        for control in current:
            if id(control) not in previous:
                control.installEventFilter(self)
        self.filtered = current

    def owns(self, target):
        while target is not None:
            if target is self.window:
                return True
            target = target.parent()
        return False

    def eventFilter(self, target, event):
        if self.window.mcp_mode and event.type() in self.INPUT_EVENTS and self.owns(target):
            current = target
            while current is not None and current is not self.window:
                if current.property("pynitegui_non_model_controls") or current is getattr(self.window, "client_controls", None):
                    return False
                current = current.parent()
            return True
        return False
