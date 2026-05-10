"""Footer — status bar shown at the bottom of MainWindow."""

from __future__ import annotations

from PyQt6.QtWidgets import QStatusBar, QLabel


class Footer(QStatusBar):
    """Thin status bar that shows store error messages.

    Both ServerStore and BucketsStore emit an ``error`` signal; we show the
    most recent one here and clear it after 8 seconds.
    """

    def __init__(self, ctx) -> None:
        super().__init__()
        self.setSizeGripEnabled(True)

        self._status_lbl = QLabel("")
        self.addPermanentWidget(self._status_lbl)

        ctx.server.error.connect(self._show_error)
        ctx.buckets.error.connect(self._show_error)

    def _show_error(self, msg: str) -> None:
        self.showMessage(msg, 8000)
