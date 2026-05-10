"""Store — QObject base class for all reactive data stores."""

from __future__ import annotations

from PyQt6.QtCore import QObject, pyqtSignal


class Store(QObject):
    """Base for all stores.

    The ``error`` signal carries a human-readable message; views display it in
    a status bar or error label.  Stores must not import or depend on any
    widget or MainWindow.
    """

    error = pyqtSignal(str)

    def __init__(self, ctx) -> None:
        super().__init__()
        self.ctx = ctx
