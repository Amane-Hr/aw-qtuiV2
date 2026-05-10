"""BucketsStore — mirrors aw-webui/src/stores/buckets.ts (v1 subset)."""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal

from aw_pyqt_ui.stores.base import Store
from aw_pyqt_ui.api.async_runner import run_async

# Bucket type → watcher kind mapping (mirrors aw-webui buckets.ts available())
_TYPE_WINDOW = {"currentwindow"}
_TYPE_BROWSER = {"web.tab.current", "browser.tab.current"}
_TYPE_EDITOR = {"app.editor.activity"}
_TYPE_ANDROID = {"android.app.activity"}
_TYPE_CATEGORY = {"hypothesis.activities"}  # not standard but present upstream
_TYPE_STOPWATCH = {"stopwatch"}


class BucketsStore(Store):
    """Owns the bucket list; notifies views when it changes."""

    buckets_changed = pyqtSignal(list)  # list[dict] sorted by id asc

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._buckets: list[dict] = []
        self._loaded = False

    @property
    def buckets(self) -> list[dict]:
        return self._buckets

    def ensure_loaded(self) -> None:
        """Load buckets if not already loaded."""
        if not self._loaded:
            self.load_buckets()

    def load_buckets(self) -> None:
        """Async refresh from server."""
        run_async(
            fn=self.ctx.client.get_buckets,
            on_done=self._on_loaded,
            on_error=lambda e: self.error.emit(f"Failed to load buckets: {e}"),
        )

    def _on_loaded(self, buckets_dict: dict) -> None:
        """Harmonize and cache the bucket list (handles aw-server-rust vs python)."""
        buckets = list(buckets_dict.values())
        for b in buckets:
            md = b.get("metadata") or {}
            if not b.get("last_updated") and md.get("end"):
                b["last_updated"] = md["end"]
            if not b.get("first_seen") and md.get("start"):
                b["first_seen"] = md["start"]
            if not b.get("first_seen") and b.get("created"):
                b["first_seen"] = b["created"]
        self._buckets = sorted(buckets, key=lambda b: b["id"])
        self._loaded = True
        self.buckets_changed.emit(self._buckets)

    def hosts(self) -> list[str]:
        """Unique hostnames sorted by most-recently-updated first."""
        seen: dict[str, str] = {}  # hostname -> last_updated
        for b in self._buckets:
            h = b.get("hostname", "")
            if not h:
                continue
            lu = b.get("last_updated") or ""
            if h not in seen or lu > seen[h]:
                seen[h] = lu
        return sorted(seen.keys(), key=lambda h: seen[h], reverse=True)

    def available(self, hostname: str) -> dict[str, bool]:
        """Return capability dict for the given hostname.

        Mirrors aw-webui buckets.ts available() getter.
        """
        types_for_host: set[str] = set()
        for b in self._buckets:
            if b.get("hostname") == hostname:
                t = b.get("type", "")
                types_for_host.add(t)

        def _has(*kinds: set) -> bool:
            return any(bool(types_for_host & k) for k in kinds)

        return {
            "window": _has(_TYPE_WINDOW),
            "browser": _has(_TYPE_BROWSER),
            "editor": _has(_TYPE_EDITOR),
            "android": _has(_TYPE_ANDROID),
            "category": _has(_TYPE_CATEGORY),
            "stopwatch": _has(_TYPE_STOPWATCH),
        }

    def delete_bucket(self, bucket_id: str, on_done=None) -> None:
        """Async delete, then reload the bucket list."""

        def task():
            self.ctx.client.delete_bucket(bucket_id)
            return self.ctx.client.get_buckets()

        def _done(buckets_dict):
            self._on_loaded(buckets_dict)
            if on_done:
                on_done()

        run_async(
            fn=task,
            on_done=_done,
            on_error=lambda e: self.error.emit(f"Delete failed: {e}"),
        )
