"""Client — synchronous wrapper around aw-client's ActivityWatchClient.

All methods are blocking and intended to be called from QRunnable worker threads,
never from the GUI thread directly.
"""

from __future__ import annotations

import json
from typing import Any
from urllib.parse import urlparse

from aw_client import ActivityWatchClient  # type: ignore[import]


class Client:
    """Stable interface over ActivityWatchClient used by stores and views."""

    def __init__(
        self,
        base_url: str | None,
        token: str | None,
        testing: bool,
    ) -> None:
        host, port = self._parse_url(base_url, testing)

        self._aw = ActivityWatchClient(
            client_name="aw-pyqt-ui",
            host=host,
            port=port,
            testing=testing,
        )
        if token:
            self._aw.session.headers["Authorization"] = f"Bearer {token}"

    # ------------------------------------------------------------------
    # Public API — all synchronous
    # ------------------------------------------------------------------

    def get_info(self) -> dict:
        """GET /0/info — returns {hostname, device_id, version, testing}."""
        return self._aw.get_info()

    def get_buckets(self) -> dict:
        """GET /0/buckets — returns {bucket_id: bucket_dict}."""
        return self._aw.get_buckets()

    def get_events(
        self,
        bucket_id: str,
        *,
        start=None,
        end=None,
        limit: int = -1,
    ) -> list[dict]:
        """GET /0/buckets/{bucket_id}/events"""
        return self._aw.get_events(
            bucket_id,
            start=start,
            end=end,
            limit=limit,
        )

    def query(self, timeperiods: list[str], query: list[str]) -> list:
        """POST /0/query"""
        return self._aw.query(timeperiods, query)

    def delete_bucket(self, bucket_id: str) -> None:
        """DELETE /0/buckets/{bucket_id}"""
        self._aw.delete_bucket(bucket_id, force=True)

    def export_bucket(self, bucket_id: str) -> dict:
        """GET /0/buckets/{bucket_id}/export — returns bucket export dict."""
        resp = self._aw.get_bucket(bucket_id)
        # aw-client doesn't expose export directly; fall back to raw request
        r = self._aw.session.get(
            f"{self._aw.server_address}/0/buckets/{bucket_id}/export"
        )
        r.raise_for_status()
        return r.json()

    def export_all(self) -> dict:
        """GET /0/export — returns full export dict."""
        r = self._aw.session.get(f"{self._aw.server_address}/0/export")
        r.raise_for_status()
        return r.json()

    def import_buckets(self, file_path: str) -> None:
        """POST /0/import — uploads a JSON export file."""
        with open(file_path, "rb") as fh:
            data = json.load(fh)
        r = self._aw.session.post(
            f"{self._aw.server_address}/0/import",
            json=data,
        )
        r.raise_for_status()

    def set_request_timeout(self, seconds: float) -> None:
        """Adjust the underlying requests.Session timeout."""
        self._aw.session.timeout = float(seconds)

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_url(base_url: str | None, testing: bool) -> tuple[str, int]:
        """Return (host, port) from a base_url string or sensible defaults."""
        if base_url:
            parsed = urlparse(base_url)
            host = parsed.hostname or "127.0.0.1"
            port = parsed.port or (5666 if testing else 5600)
            return host, port
        return "127.0.0.1", 5666 if testing else 5600
