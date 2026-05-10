"""Header — top navigation bar, mirrors aw-webui/src/components/Header.vue."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QToolBar, QToolButton, QLabel, QMenu, QWidget, QSizePolicy,
    QHBoxLayout,
)

from aw_pyqt_ui.util.icons import icon


class Header(QToolBar):
    """Non-movable top navigation bar.

    Active view indicator: the button whose name matches the current view gets
    the Qt property ``active=true`` so QSS can apply the accent underline.
    """

    def __init__(self, ctx) -> None:
        super().__init__()
        self.ctx = ctx
        self.setMovable(False)
        self.setFloatable(False)
        self.setObjectName("MainHeader")

        self._nav_buttons: dict[str, QToolButton] = {}
        self._devmode_actions: list = []

        self._build()

        ctx.nav.view_changed.connect(self._on_view_changed)
        ctx.buckets.buckets_changed.connect(self._rebuild_activity_menu)
        ctx.settings.setting_changed.connect(self._on_setting_changed)

    def _build(self) -> None:
        # ── Brand ──
        brand_btn = QToolButton()
        brand_btn.setText("ActivityWatch")
        brand_btn.setFont(QFont(brand_btn.font().family(), 13, QFont.Weight.Bold))
        brand_btn.setIcon(icon("clock"))
        brand_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        brand_btn.clicked.connect(lambda: self.ctx.nav.go("home"))
        self.addWidget(brand_btn)
        self.addSeparator()

        # ── Activity ──
        self._activity_btn = self._nav_btn("Activity", "calendar-day", "activity")
        self._activity_btn.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        self._activity_menu = QMenu(self._activity_btn)
        self._activity_btn.setMenu(self._activity_menu)
        self.addWidget(self._activity_btn)

        # ── Fixed nav entries ──
        self._add_nav("Timeline",  "stream",    "timeline")
        self._add_nav("Stopwatch", "stopwatch", "stopwatch")

        # ── Stretch spacer ──
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.addWidget(spacer)

        # ── Tools dropdown ──
        tools_btn = QToolButton()
        tools_btn.setText("Tools")
        tools_btn.setIcon(icon("tools"))
        tools_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        tools_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)

        tools_menu = QMenu(tools_btn)
        tools_menu.addAction(icon("search"), "Search",
                             lambda: self.ctx.nav.go("search"))
        tools_menu.addAction(icon("briefcase"), "Work Report",
                             lambda: self.ctx.nav.go("work_report"))
        tools_menu.addSeparator()

        # Dev-only entries (hidden unless devmode)
        self._devmode_actions = [
            tools_menu.addAction(icon("chart-line"), "Trends",
                                 lambda: self.ctx.nav.go("trends")),
            tools_menu.addAction(icon("chart-pie"), "Report",
                                 lambda: self.ctx.nav.go("report")),
            tools_menu.addAction(icon("flag-checkered"), "Alerts",
                                 lambda: self.ctx.nav.go("alerts")),
            tools_menu.addAction(icon("history"), "Timespiral",
                                 lambda: self.ctx.nav.go("timespiral")),
            tools_menu.addAction(icon("code"), "Query Explorer",
                                 lambda: self.ctx.nav.go("query")),
            tools_menu.addAction(icon("project-diagram"), "Graph",
                                 lambda: self.ctx.nav.go("graph")),
        ]
        devmode = self.ctx.settings.get("devmode")
        for act in self._devmode_actions:
            act.setVisible(devmode)

        tools_btn.setMenu(tools_menu)
        self.addWidget(tools_btn)

        # ── Raw Data ──
        self._add_nav("Raw Data", "database", "buckets")

        # ── Settings ──
        self._add_nav("Settings", "cog", "settings")

        # Initial activity menu population
        self._rebuild_activity_menu(self.ctx.buckets.buckets)

    def _nav_btn(self, label: str, fa_name: str, view: str) -> QToolButton:
        btn = QToolButton()
        btn.setText(label)
        btn.setIcon(icon(fa_name))
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        btn.setProperty("active", False)
        btn.setProperty("view", view)
        btn.clicked.connect(lambda: self.ctx.nav.go(view))
        self._nav_buttons[view] = btn
        return btn

    def _add_nav(self, label: str, fa_name: str, view: str) -> QToolButton:
        btn = self._nav_btn(label, fa_name, view)
        self.addWidget(btn)
        return btn

    def _on_view_changed(self, view_name: str, params: dict) -> None:
        for name, btn in self._nav_buttons.items():
            active = name == view_name
            btn.setProperty("active", active)
            # Re-polish to pick up QSS property change
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _rebuild_activity_menu(self, buckets: list[dict]) -> None:
        """Rebuild Activity menu when bucket data arrives."""
        self._activity_menu.clear()
        hosts = self.ctx.buckets.hosts()
        if not hosts:
            action = self._activity_menu.addAction("No hosts found")
            action.setEnabled(False)
            return
        if len(hosts) == 1:
            host = hosts[0]
            self._activity_btn.clicked.disconnect()
            self._activity_btn.clicked.connect(
                lambda: self.ctx.nav.go("activity", host=host)
            )
        for host in hosts:
            self._activity_menu.addAction(
                icon("desktop"), host,
                lambda h=host: self.ctx.nav.go("activity", host=h)
            )

    def _on_setting_changed(self, key: str, value) -> None:
        if key == "devmode":
            for act in self._devmode_actions:
                act.setVisible(bool(value))
