"""BaseView — QWidget with navigation lifecycle hooks."""

from __future__ import annotations

from PyQt6.QtWidgets import QWidget


class BaseView(QWidget):
    """All route views inherit from this.

    ``on_enter`` is called each time the view becomes active (including the
    first time).  ``on_leave`` is called when navigating away.  Both are no-ops
    by default; override in subclasses.
    """

    def __init__(self, ctx) -> None:
        super().__init__()
        self.ctx = ctx

    def on_enter(self, **params) -> None:
        """Called every time this view becomes active.  Refresh data here."""

    def on_leave(self) -> None:
        """Called when navigating away.  Cancel pending work, save state."""
