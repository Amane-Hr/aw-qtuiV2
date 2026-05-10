"""HomeView — mirrors aw-webui/src/views/Home.vue."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGroupBox, QScrollArea, QWidget, QFrame,
)

from aw_pyqt_ui.views.base_view import BaseView


_RESOURCES = [
    ("Website",       "https://activitywatch.net/"),
    ("Documentation", "https://activitywatch.readthedocs.org/"),
    ("Forum",         "https://forum.activitywatch.net/"),
    ("Discord",       "https://discord.gg/vDskV9q"),
    ("GitHub",        "https://github.com/ActivityWatch/activitywatch"),
]


class HomeView(BaseView):
    """Landing page with server info card and resource links."""

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._build_ui()
        ctx.server.info_changed.connect(self._on_info)
        ctx.server.error.connect(self._on_error)

    def _build_ui(self) -> None:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()
        outer = QVBoxLayout(content)
        outer.setAlignment(Qt.AlignmentFlag.AlignTop)
        outer.setContentsMargins(40, 32, 40, 32)
        outer.setSpacing(24)

        # ── Title ──
        title = QLabel("ActivityWatch")
        title.setProperty("heading", True)
        welcome = QLabel("Self-hosted, privacy-first automated time-tracker.")
        welcome.setProperty("muted", True)
        outer.addWidget(title)
        outer.addWidget(welcome)

        # ── Server info card ──
        self._info_box = QGroupBox("Server")
        info_layout = QVBoxLayout(self._info_box)
        info_layout.setSpacing(6)
        self._hostname_lbl  = QLabel("Hostname: —")
        self._version_lbl   = QLabel("Version: —")
        self._device_lbl    = QLabel("Device ID: —")
        self._testing_lbl   = QLabel()
        self._error_lbl     = QLabel()
        self._error_lbl.setStyleSheet("color: #dc3545;")
        self._error_lbl.hide()
        for lbl in (self._hostname_lbl, self._version_lbl,
                    self._device_lbl, self._testing_lbl, self._error_lbl):
            info_layout.addWidget(lbl)
        outer.addWidget(self._info_box)

        # ── Resources ──
        res_box = QGroupBox("Resources")
        res_layout = QVBoxLayout(res_box)
        res_layout.setSpacing(4)
        for name, url in _RESOURCES:
            lbl = QLabel(f'<a href="{url}">{name}</a>')
            lbl.setOpenExternalLinks(True)
            res_layout.addWidget(lbl)
        outer.addWidget(res_box)

        # ── Footer note ──
        footer_note = QLabel(
            'You can change which page opens at launch in '
            '<a href="#settings">Settings →</a>'
        )
        footer_note.setProperty("muted", True)
        footer_note.linkActivated.connect(lambda _: self.ctx.nav.go("settings"))
        outer.addWidget(footer_note)

        scroll.setWidget(content)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(scroll)

    def on_enter(self, **params) -> None:
        # Re-fetch info every time the view is entered so it stays fresh
        self.ctx.server.get_info()
        self._error_lbl.hide()

    def _on_info(self, info: dict) -> None:
        self._hostname_lbl.setText(f"Hostname: {info.get('hostname', '—')}")
        self._version_lbl.setText(f"Version: {info.get('version', '—')}")
        self._device_lbl.setText(f"Device ID: {info.get('device_id', '—')}")
        testing = info.get("testing", False)
        self._testing_lbl.setText(f"Testing mode: {'Yes' if testing else 'No'}")
        self._testing_lbl.setVisible(True)
        self._error_lbl.hide()

    def _on_error(self, msg: str) -> None:
        self._hostname_lbl.setText("Hostname: —")
        self._version_lbl.setText("Version: —")
        self._device_lbl.setText("Device ID: —")
        self._testing_lbl.hide()
        self._error_lbl.setText(msg)
        self._error_lbl.show()
