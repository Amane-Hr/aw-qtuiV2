"""BusyOverlay — semi-transparent spinner overlay for long-running operations.

Not wired to anything in v1 but implemented so views can opt in.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QPainter, QColor
from PyQt6.QtWidgets import QWidget, QLabel, QVBoxLayout


class BusyOverlay(QWidget):
    """Full-parent-size semi-transparent overlay with a centred spinner label.

    Usage::

        self._busy = BusyOverlay(self)
        # ... show it:
        self._busy.show()
        self._busy.raise_()
        # ... hide it:
        self._busy.hide()
    """

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.hide()

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl = QLabel("Loading…")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet(
            "color: white; background: rgba(0,0,0,0.6);"
            "border-radius: 8px; padding: 12px 24px; font-size: 14px;"
        )
        layout.addWidget(lbl)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self.parent():
            self.resize(self.parent().size())  # type: ignore[union-attr]

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 100))
