"""StubView — placeholder for routes not yet implemented in v1."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtCore import QUrl
from PyQt6.QtWidgets import QVBoxLayout, QLabel, QPushButton

from aw_pyqt_ui.views.base_view import BaseView


class StubView(BaseView):
    """A centred 'Not yet implemented' card with a back button and issue link."""

    def __init__(self, ctx, label: str, view_name: str) -> None:
        super().__init__(ctx)
        self._label = label
        self._view_name = view_name
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(16)

        heading = QLabel(self._label)
        heading.setProperty("heading", True)
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle = QLabel("Not yet implemented in this build.")
        subtitle.setProperty("muted", True)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        issue_url = (
            f"https://github.com/ActivityWatch/aw-pyqt-ui/issues"
            f"?q=is%3Aissue+{self._view_name}"
        )
        link = QLabel(f'<a href="{issue_url}">Track progress on GitHub →</a>')
        link.setAlignment(Qt.AlignmentFlag.AlignCenter)
        link.setOpenExternalLinks(True)

        back_btn = QPushButton("← Back")
        back_btn.clicked.connect(lambda: self.ctx.nav.back())

        layout.addWidget(heading)
        layout.addWidget(subtitle)
        layout.addWidget(link)
        layout.addWidget(back_btn, alignment=Qt.AlignmentFlag.AlignCenter)
