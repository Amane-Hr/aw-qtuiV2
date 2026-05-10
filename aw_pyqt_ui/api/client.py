"""Client — synchronous wrapper around aw-client's ActivityWatchClient.

All methods are blocking and intended to be called from QRunnable worker threads,
never from the GUI thread directly.

Design note on sessions:
  ActivityWatchClient does not expose a public `.session`; it uses the `requests`
  module directly with per-call timeouts.  We maintain our own `requests.Session`
  for the three raw endpoints (export / import) that aw-client doesn't wrap, and
  keep a separate `_timeout` float that we pass on every raw call.  Token auth is
  set on the session and injected via aw-client's `_do_request` monkey-patch where
  needed (token use is rare — most deployments run without one).
"""

from __future__ import annotations

import json
from urllib.parse import urlparse

import requests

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
        self._timeout: float = 30.0
        self._base_url = f"http://{host}:{port}"

        self._aw = ActivityWatchClient(
            client_name="aw-pyqt-ui",
            host=host,
            port=port,
            testing=testing,
        )

        # Own session for raw REST calls (export / import) not covered by aw-client
        self._session = requests.Session()
        if token:
            self._session.headers["Authorization"] = f"Bearer {token}"
            # Inject token into aw-client requests by patching its _do_request
            self._patch_aw_token(token)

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
        """GET /0/buckets/{bucket_id}/export"""
        r = self._session.get(
            f"{self._base_url}/0/buckets/{bucket_id}/export",
            timeout=self._timeout,
        )
        r.raise_for_status()
        return r.json()

    def export_all(self) -> dict:
        """GET /0/export"""
        r = self._session.get(
            f"{self._base_url}/0/export",
            timeout=self._timeout,
        )
        r.raise_for_status()
        return r.json()

    def import_buckets(self, file_path: str) -> None:
        """POST /0/import"""
        with open(file_path, encoding="utf-8") as fh:
            data = json.load(fh)
        r = self._session.post(
            f"{self._base_url}/0/import",
            json=data,
            timeout=self._timeout,
        )
        r.raise_for_status()

    def set_request_timeout(self, seconds: float) -> None:
        """Update the timeout used for all subsequent raw HTTP calls."""
        self._timeout = float(seconds)
        # aw-client uses a module-level requests import; we can't set a timeout
        # on it directly, but our raw-call session picks it up immediately.

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _patch_aw_token(self, token: str) -> None:
        """Wrap ActivityWatchClient._do_request to inject the Bearer token.

        aw-client has no public token API; this is the least-invasive hook.
        Only applied when a token is actually provided.
        """
        original = self._aw._do_request  # type: ignore[attr-defined]

        def _patched(method, endpoint, **kwargs):
            headers = kwargs.pop("headers", {}) or {}
            headers["Authorization"] = f"Bearer {token}"
            return original(method, endpoint, headers=headers, **kwargs)

        try:
            self._aw._do_request = _patched  # type: ignore[attr-defined]
        except AttributeError:
            # Older versions may not have _do_request; token will only apply
            # to the raw session calls, not to aw-client managed calls.
            pass

    @staticmethod
    def _parse_url(base_url: str | None, testing: bool) -> tuple[str, int]:
        """Return (host, port) from a base_url string or sensible defaults."""
        if base_url:
            parsed = urlparse(base_url)
            host = parsed.hostname or "127.0.0.1"
            port = parsed.port or (5666 if testing else 5600)
            return host, port
        # Parentheses matter: without them Python parses as ("127.0.0.1", 5666) if testing else 5600
        return ("127.0.0.1", 5666 if testing else 5600)
