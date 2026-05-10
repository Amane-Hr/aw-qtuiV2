"""Tests for BucketsStore — §15 spec requirements."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest
from PyQt6.QtCore import QCoreApplication

from aw_pyqt_ui.stores.buckets_store import BucketsStore


# ── Fixture data ────────────────────────────────────────────────────────────────

_FIXTURE_DIR = Path(__file__).parent / "fixtures"


def _fixture_buckets() -> dict:
    """Load the committed fixture or synthesise a minimal one."""
    fixture_file = _FIXTURE_DIR / "buckets.json"
    if fixture_file.exists():
        return json.loads(fixture_file.read_text())
    # Minimal synthetic fixture — two buckets on two hosts
    return {
        "aw-watcher-window_laptop": {
            "id":        "aw-watcher-window_laptop",
            "type":      "currentwindow",
            "client":    "aw-watcher-window",
            "hostname":  "laptop",
            "last_updated": "2026-05-10T12:00:00+00:00",
        },
        "aw-watcher-window_desktop": {
            "id":        "aw-watcher-window_desktop",
            "type":      "currentwindow",
            "client":    "aw-watcher-window",
            "hostname":  "desktop",
            "last_updated": "2026-05-09T08:00:00+00:00",
        },
        "aw-watcher-afk_laptop": {
            "id":        "aw-watcher-afk_laptop",
            "type":      "afkstatus",
            "client":    "aw-watcher-afk",
            "hostname":  "laptop",
            "last_updated": "2026-05-10T11:59:00+00:00",
        },
    }


def _pump(ms: int = 500) -> None:
    deadline = time.monotonic() + ms / 1000
    while time.monotonic() < deadline:
        QCoreApplication.processEvents()
        time.sleep(0.01)


@pytest.fixture
def store_with_mock_client(qapp, mocker):
    from types import SimpleNamespace

    ctx = SimpleNamespace()
    ctx.client = mocker.MagicMock()
    ctx.client.get_buckets.return_value = _fixture_buckets()

    ctx.nav = None

    from aw_pyqt_ui.stores.settings_store import SettingsStore
    ctx.settings = SettingsStore(ctx)

    store = BucketsStore(ctx)
    return store, ctx


def test_load_buckets_populates_and_emits(qapp, store_with_mock_client):
    store, ctx = store_with_mock_client

    changed: list[list] = []
    store.buckets_changed.connect(lambda b: changed.append(b))

    store.load_buckets()
    _pump()

    assert len(changed) == 1
    buckets = changed[0]
    assert len(buckets) == 3
    # Should be sorted by id
    ids = [b["id"] for b in buckets]
    assert ids == sorted(ids)


def test_buckets_sorted_by_id(qapp, store_with_mock_client):
    store, ctx = store_with_mock_client
    store.load_buckets()
    _pump()

    ids = [b["id"] for b in store.buckets]
    assert ids == sorted(ids)


def test_hosts_returns_unique_hostnames(qapp, store_with_mock_client):
    store, ctx = store_with_mock_client
    store.load_buckets()
    _pump()

    hosts = store.hosts()
    assert set(hosts) == {"laptop", "desktop"}
    # Most recently updated first — laptop has 2026-05-10, desktop 2026-05-09
    assert hosts[0] == "laptop"


def test_available_detects_window_watcher(qapp, store_with_mock_client):
    store, ctx = store_with_mock_client
    store.load_buckets()
    _pump()

    avail = store.available("laptop")
    assert avail["window"] is True
    assert avail["browser"] is False
    assert avail["editor"] is False
    assert avail["stopwatch"] is False


def test_available_for_unknown_host(qapp, store_with_mock_client):
    store, ctx = store_with_mock_client
    store.load_buckets()
    _pump()

    avail = store.available("nonexistent-host")
    assert all(v is False for v in avail.values())


def test_metadata_fallback_harmonization(qapp, mocker):
    """Buckets from aw-server-rust use metadata.end / metadata.start."""
    from types import SimpleNamespace

    rust_buckets = {
        "aw-rust-bucket": {
            "id":      "aw-rust-bucket",
            "type":    "currentwindow",
            "client":  "aw-watcher-window",
            "hostname": "rusthost",
            "metadata": {"start": "2026-01-01T00:00:00+00:00",
                         "end":   "2026-05-01T00:00:00+00:00"},
        }
    }

    ctx = SimpleNamespace()
    ctx.client = mocker.MagicMock()
    ctx.client.get_buckets.return_value = rust_buckets

    from aw_pyqt_ui.stores.settings_store import SettingsStore
    ctx.settings = SettingsStore(ctx)
    ctx.nav = None

    store = BucketsStore(ctx)
    store.load_buckets()
    _pump()

    b = store.buckets[0]
    assert b["last_updated"] == "2026-05-01T00:00:00+00:00"
    assert b["first_seen"]   == "2026-01-01T00:00:00+00:00"
