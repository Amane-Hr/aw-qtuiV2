"""NotFoundView — fallback for unknown routes."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QVBoxLayout, QLabel, QPushButton

from aw_pyqt_ui.views.base_view import BaseView


class NotFoundView(BaseView):
    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(16)

        heading = QLabel("View not found")
        heading.setProperty("heading", True)
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)

        btn = QPushButton("← Back to Home")
        btn.clicked.connect(lambda: ctx.nav.go("home"))

        layout.addWidget(heading)
        layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignCenter)
