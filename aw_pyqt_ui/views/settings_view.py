"""SettingsView — mirrors aw-webui Settings.vue + General sub-view.

Sidebar (QListWidget) on the left, stacked content panel on the right.
v1 implements General only; other sidebar entries show stub content.
"""

from __future__ import annotations

import importlib.metadata

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QListWidget, QListWidgetItem,
    QStackedWidget, QLabel, QComboBox, QSpinBox, QCheckBox,
    QGroupBox, QFormLayout, QSizePolicy, QFrame, QScrollArea,
)

from aw_pyqt_ui.views.base_view import BaseView


def _section_label(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setProperty("heading", True)
    return lbl


def _muted(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setProperty("muted", True)
    lbl.setWordWrap(True)
    return lbl


def _stub_panel(name: str) -> QWidget:
    w = QWidget()
    lay = QVBoxLayout(w)
    lay.setAlignment(Qt.AlignmentFlag.AlignTop)
    lay.setContentsMargins(24, 24, 24, 24)
    lay.addWidget(_section_label(name))
    lay.addWidget(_muted("Not yet implemented in this build."))
    return w


_SIDEBAR_ENTRIES = [
    ("General",              "general"),
    ("Categorization",       "categorization"),
    ("Category Builder",     "category_builder"),
    ("Developer",            "developer"),
    ("Landing Page",         "landing_page_settings"),
    ("Release Notification", "release_notification"),
]

_VIEW_NAMES = [
    "home", "activity", "timeline", "buckets",
    "stopwatch", "settings",
]


class GeneralPanel(QWidget):
    """The General settings panel — theme, landing page, timeout, devmode."""

    def __init__(self, ctx) -> None:
        super().__init__()
        self.ctx = ctx
        self._build_ui()
        self._load_values()
        ctx.settings.setting_changed.connect(self._on_external_change)

    def _build_ui(self) -> None:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()
        outer = QVBoxLayout(content)
        outer.setAlignment(Qt.AlignmentFlag.AlignTop)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.setSpacing(20)

        outer.addWidget(_section_label("General"))

        # ── Appearance ──
        appear_box = QGroupBox("Appearance")
        appear_form = QFormLayout(appear_box)

        self._theme_combo = QComboBox()
        self._theme_combo.addItems(["Auto", "Light", "Dark"])
        self._theme_combo.currentTextChanged.connect(self._on_theme)
        appear_form.addRow("Theme:", self._theme_combo)

        outer.addWidget(appear_box)

        # ── Behaviour ──
        behaviour_box = QGroupBox("Behaviour")
        behaviour_form = QFormLayout(behaviour_box)

        self._landing_combo = QComboBox()
        for v in _VIEW_NAMES:
            self._landing_combo.addItem(v.replace("_", " ").title(), v)
        self._landing_combo.currentIndexChanged.connect(self._on_landing)
        behaviour_form.addRow("Landing page:", self._landing_combo)

        self._timeout_spin = QSpinBox()
        self._timeout_spin.setMinimum(1)
        self._timeout_spin.setMaximum(600)
        self._timeout_spin.setSuffix(" s")
        self._timeout_spin.editingFinished.connect(self._on_timeout)
        behaviour_form.addRow("Request timeout:", self._timeout_spin)

        self._devmode_check = QCheckBox("Enable developer mode")
        self._devmode_check.stateChanged.connect(self._on_devmode)
        behaviour_form.addRow("", self._devmode_check)

        outer.addWidget(behaviour_box)

        # ── About ──
        about_box = QGroupBox("About")
        about_form = QFormLayout(about_box)

        self._hostname_lbl = QLabel("—")
        self._version_lbl  = QLabel("—")
        self._app_ver_lbl  = QLabel(self._app_version())
        self._client_ver_lbl = QLabel(self._client_version())

        about_form.addRow("Hostname:",       self._hostname_lbl)
        about_form.addRow("Server version:", self._version_lbl)
        about_form.addRow("App version:",    self._app_ver_lbl)
        about_form.addRow("aw-client:",      self._client_ver_lbl)

        outer.addWidget(about_box)

        scroll.setWidget(content)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(scroll)

        # Wire server info
        self.ctx.server.info_changed.connect(self._on_server_info)

    def _load_values(self) -> None:
        """Load persisted values into widgets without triggering save signals."""
        theme = self.ctx.settings.get("theme").capitalize()
        idx = self._theme_combo.findText(theme)
        if idx >= 0:
            self._theme_combo.blockSignals(True)
            self._theme_combo.setCurrentIndex(idx)
            self._theme_combo.blockSignals(False)

        landing = self.ctx.settings.get("landingpage")
        idx = self._landing_combo.findData(landing)
        if idx >= 0:
            self._landing_combo.blockSignals(True)
            self._landing_combo.setCurrentIndex(idx)
            self._landing_combo.blockSignals(False)

        self._timeout_spin.blockSignals(True)
        self._timeout_spin.setValue(self.ctx.settings.get("requestTimeout"))
        self._timeout_spin.blockSignals(False)

        self._devmode_check.blockSignals(True)
        self._devmode_check.setChecked(self.ctx.settings.get("devmode"))
        self._devmode_check.blockSignals(False)

    def _on_theme(self, text: str) -> None:
        self.ctx.settings.set("theme", text.lower())

    def _on_landing(self, _) -> None:
        self.ctx.settings.set("landingpage", self._landing_combo.currentData())

    def _on_timeout(self) -> None:
        self.ctx.settings.set("requestTimeout", self._timeout_spin.value())

    def _on_devmode(self, state: int) -> None:
        self.ctx.settings.set("devmode", bool(state))

    def _on_external_change(self, key: str, value) -> None:
        """Keep widgets in sync if settings change elsewhere."""
        if key == "theme":
            text = str(value).capitalize()
            idx = self._theme_combo.findText(text)
            if idx >= 0:
                self._theme_combo.blockSignals(True)
                self._theme_combo.setCurrentIndex(idx)
                self._theme_combo.blockSignals(False)

    def _on_server_info(self, info: dict) -> None:
        self._hostname_lbl.setText(info.get("hostname", "—"))
        self._version_lbl.setText(info.get("version", "—"))

    @staticmethod
    def _app_version() -> str:
        try:
            return importlib.metadata.version("aw-pyqt-ui")
        except Exception:
            return "dev"

    @staticmethod
    def _client_version() -> str:
        try:
            return importlib.metadata.version("aw-client")
        except Exception:
            return "—"


class SettingsView(BaseView):
    """Two-pane settings UI: sidebar + content stack."""

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Sidebar ──
        self._sidebar = QListWidget()
        self._sidebar.setFixedWidth(200)
        self._sidebar.setFrameShape(QFrame.Shape.NoFrame)

        # ── Content stack ──
        self._stack = QStackedWidget()

        for label, key in _SIDEBAR_ENTRIES:
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, key)
            self._sidebar.addItem(item)

        # Build content panels
        self._panels: dict[str, QWidget] = {}
        self._panels["general"] = GeneralPanel(self.ctx)
        for _, key in _SIDEBAR_ENTRIES:
            if key not in self._panels:
                self._panels[key] = _stub_panel(
                    next(l for l, k in _SIDEBAR_ENTRIES if k == key)
                )
        for panel in self._panels.values():
            self._stack.addWidget(panel)

        self._sidebar.currentRowChanged.connect(self._on_row)
        self._sidebar.setCurrentRow(0)

        # Separator line
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setFrameShadow(QFrame.Shadow.Sunken)

        root.addWidget(self._sidebar)
        root.addWidget(sep)
        root.addWidget(self._stack, stretch=1)

    def _on_row(self, row: int) -> None:
        if row < 0:
            return
        item = self._sidebar.item(row)
        key = item.data(Qt.ItemDataRole.UserRole)
        panel = self._panels.get(key)
        if panel:
            self._stack.setCurrentWidget(panel)
