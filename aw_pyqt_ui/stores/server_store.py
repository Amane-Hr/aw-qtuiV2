"""ServerStore — mirrors aw-webui/src/stores/server.ts."""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal

from aw_pyqt_ui.stores.base import Store
from aw_pyqt_ui.api.async_runner import run_async


class ServerStore(Store):
    """Fetches and caches /0/info from aw-server."""

    info_changed = pyqtSignal(dict)  # {hostname, device_id, version, testing}

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._info: dict | None = None

    @property
    def info(self) -> dict | None:
        return self._info

    def get_info(self) -> None:
        """Async fetch — emits ``info_changed`` on success, ``error`` on failure."""
        run_async(
            fn=self.ctx.client.get_info,
            on_done=self._on_info,
            on_error=lambda e: self.error.emit(f"Unable to connect: {e}"),
        )

    def _on_info(self, info: dict) -> None:
        self._info = info
        self.info_changed.emit(info)
