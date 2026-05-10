"""app.py — MainWindow and NavigationController.

NavigationController maps view names → QStackedWidget pages, maintains
back/forward history, and calls ``on_enter``/``on_leave`` lifecycle hooks.

MainWindow assembles the header, stacked view area, and footer, wires
keyboard shortcuts, applies the initial theme, and triggers startup loads.
"""

from __future__ import annotations

from PyQt6.QtCore import (
    Qt, QObject, QSettings, QThreadPool, pyqtSignal,
)
from PyQt6.QtGui import QKeySequence, QShortcut, QIcon
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QStackedWidget, QApplication,
)

from aw_pyqt_ui.theme import load_qss
from aw_pyqt_ui.widgets.header import Header
from aw_pyqt_ui.widgets.footer import Footer
from aw_pyqt_ui.views.base_view import BaseView
from aw_pyqt_ui.views.home_view import HomeView
from aw_pyqt_ui.views.buckets_view import BucketsView
from aw_pyqt_ui.views.bucket_detail_view import BucketDetailView
from aw_pyqt_ui.views.settings_view import SettingsView
from aw_pyqt_ui.views.not_found_view import NotFoundView
from aw_pyqt_ui.views.stub_view import StubView


# ── Stub routes ────────────────────────────────────────────────────────────────

_STUB_ROUTES: list[tuple[str, str]] = [
    ("activity",    "Activity"),
    ("timeline",    "Timeline"),
    ("query",       "Query Explorer"),
    ("trends",      "Trends"),
    ("report",      "Report"),
    ("alerts",      "Alerts"),
    ("timespiral",  "Timespiral"),
    ("stopwatch",   "Stopwatch"),
    ("work_report", "Work Report"),
    ("search",      "Search"),
    ("graph",       "Graph"),
    ("dev",         "Dev"),
]


# ── NavigationController ───────────────────────────────────────────────────────

class NavigationController(QObject):
    """Vue Router analogue — view-name keyed navigation with history.

    ``view_changed(name, params)`` is emitted after every successful
    navigation; the Header uses it to update the active button highlight.
    """

    view_changed = pyqtSignal(str, dict)

    VIEW_NAMES: list[str] = [
        "home", "activity", "timeline", "buckets", "bucket_detail",
        "query", "trends", "report", "alerts", "timespiral",
        "stopwatch", "work_report", "search", "graph", "dev",
        "settings", "not_found",
    ]

    def __init__(
        self,
        stack: QStackedWidget,
        views: dict[str, BaseView],
    ) -> None:
        super().__init__()
        self._stack = stack
        self._views = views
        self._history: list[tuple[str, dict]] = []
        self._forward: list[tuple[str, dict]] = []
        self._current: tuple[str, dict] | None = None

    def go(self, name: str, **params) -> None:
        """Navigate to ``name`` (with optional ``params``)."""
        if name not in self._views:
            name = "not_found"

        # Leave current view
        if self._current:
            try:
                self._views[self._current[0]].on_leave()
            except Exception:
                pass
            self._history.append(self._current)
            self._forward.clear()

        target = (name, params)
        view = self._views[name]
        self._stack.setCurrentWidget(view)
        try:
            view.on_enter(**params)
        except Exception:
            pass
        self._current = target
        self.view_changed.emit(name, params)

    def back(self) -> None:
        """Navigate back one step in history."""
        if not self._history:
            return
        if self._current:
            try:
                self._views[self._current[0]].on_leave()
            except Exception:
                pass
            self._forward.append(self._current)

        target = self._history.pop()
        view = self._views[target[0]]
        self._stack.setCurrentWidget(view)
        try:
            view.on_enter(**target[1])
        except Exception:
            pass
        self._current = target
        self.view_changed.emit(target[0], target[1])

    def forward(self) -> None:
        """Navigate forward one step (after a back())."""
        if not self._forward:
            return
        if self._current:
            try:
                self._views[self._current[0]].on_leave()
            except Exception:
                pass
            self._history.append(self._current)

        target = self._forward.pop()
        view = self._views[target[0]]
        self._stack.setCurrentWidget(view)
        try:
            view.on_enter(**target[1])
        except Exception:
            pass
        self._current = target
        self.view_changed.emit(target[0], target[1])


# ── MainWindow ─────────────────────────────────────────────────────────────────

class MainWindow(QMainWindow):
    """Top-level window: header toolbar + stacked views + status bar footer."""

    def __init__(self, ctx) -> None:
        super().__init__()
        self.ctx = ctx

        self.setWindowTitle("ActivityWatch")
        self.resize(1280, 800)
        self._restore_geometry()

        # Build the view stack first (NavigationController needs it)
        self._stack = QStackedWidget()
        self._views = self._build_views()
        for v in self._views.values():
            self._stack.addWidget(v)

        # Wire navigation
        ctx.nav = NavigationController(self._stack, self._views)

        # Header + footer
        self._header = Header(ctx)
        self._footer = Footer(ctx)
        self.addToolBar(self._header)
        self.setStatusBar(self._footer)

        # Central layout: just the stack (header/footer are managed by QMainWindow)
        central = QWidget()
        central.setObjectName("central")
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._stack)
        self.setCentralWidget(central)

        # Keyboard shortcuts
        self._wire_shortcuts()

        # Theme
        self._apply_theme()
        ctx.settings.setting_changed.connect(self._on_setting_changed)

        # Initial async loads
        ctx.server.get_info()
        ctx.buckets.ensure_loaded()

        # Navigate to landing view
        landing = getattr(ctx._cli_args, "start_view", None) or ctx.settings.get("landingpage")
        ctx.nav.go(landing or "home")

    # ── View factory ──────────────────────────────────────────────────────────

    def _build_views(self) -> dict[str, BaseView]:
        views: dict[str, BaseView] = {
            "home":          HomeView(self.ctx),
            "buckets":       BucketsView(self.ctx),
            "bucket_detail": BucketDetailView(self.ctx),
            "settings":      SettingsView(self.ctx),
            "not_found":     NotFoundView(self.ctx),
        }
        for name, label in _STUB_ROUTES:
            views[name] = StubView(self.ctx, label=label, view_name=name)
        return views

    # ── Theme ──────────────────────────────────────────────────────────────────

    def _apply_theme(self) -> None:
        theme = self.ctx.settings.get("theme")
        if theme == "auto":
            scheme = QApplication.styleHints().colorScheme()
            theme = "dark" if scheme == Qt.ColorScheme.Dark else "light"
        qss = load_qss(theme)
        QApplication.instance().setStyleSheet(qss)

    # ── Settings listener ──────────────────────────────────────────────────────

    def _on_setting_changed(self, key: str, value) -> None:
        if key == "theme":
            self._apply_theme()
        elif key == "requestTimeout":
            self.ctx.client.set_request_timeout(value)

    # ── Keyboard shortcuts ─────────────────────────────────────────────────────

    def _wire_shortcuts(self) -> None:
        back_sc = QShortcut(QKeySequence("Alt+Left"), self)
        back_sc.activated.connect(self.ctx.nav.back)

        fwd_sc = QShortcut(QKeySequence("Alt+Right"), self)
        fwd_sc.activated.connect(self.ctx.nav.forward)

    # ── Window geometry persistence ────────────────────────────────────────────

    def _restore_geometry(self) -> None:
        qs = QSettings("ActivityWatch", "aw-pyqt-ui")
        geom = qs.value("window/geometry")
        if geom:
            self.restoreGeometry(geom)

    def _save_geometry(self) -> None:
        QSettings("ActivityWatch", "aw-pyqt-ui").setValue(
            "window/geometry", self.saveGeometry()
        )

    # ── Clean shutdown ─────────────────────────────────────────────────────────

    def closeEvent(self, event) -> None:
        self._save_geometry()
        QThreadPool.globalInstance().clear()
        QThreadPool.globalInstance().waitForDone(2000)
        super().closeEvent(event)
