"""Tests for SettingsStore — §15 spec requirements."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import QSettings

from aw_pyqt_ui.stores.settings_store import SettingsStore


@pytest.fixture(autouse=True)
def clean_qsettings():
    """Wipe the test org/app settings before each test."""
    qs = QSettings("ActivityWatch", "aw-pyqt-ui")
    qs.clear()
    qs.sync()
    yield
    qs.clear()
    qs.sync()


@pytest.fixture
def store(qapp):
    from types import SimpleNamespace
    ctx = SimpleNamespace(client=None, nav=None)
    s = SettingsStore(ctx)
    return s


def test_defaults_returned_when_absent(store):
    assert store.get("theme") == "auto"
    assert store.get("landingpage") == "home"
    assert store.get("requestTimeout") == 30
    assert store.get("devmode") is False
    assert store.get("showYearly") is False
    assert store.get("useMultidevice") is False


def test_round_trip_str(store):
    store.set("theme", "dark")
    assert store.get("theme") == "dark"


def test_round_trip_int(store):
    store.set("requestTimeout", 60)
    assert store.get("requestTimeout") == 60


def test_round_trip_bool_true(store):
    store.set("devmode", True)
    assert store.get("devmode") is True


def test_round_trip_bool_false(store):
    store.set("devmode", False)
    assert store.get("devmode") is False


def test_signal_fires_with_correct_args(qapp, store):
    received: list = []
    store.setting_changed.connect(lambda k, v: received.append((k, v)))

    store.set("theme", "light")

    assert len(received) == 1
    key, val = received[0]
    assert key == "theme"
    assert val == "light"


def test_qsettings_backend(qapp, store):
    """Verify the QSettings org/app identity matches the spec."""
    store.set("theme", "dark")

    # Read back via raw QSettings with the same identity
    qs = QSettings("ActivityWatch", "aw-pyqt-ui")
    assert qs.value("theme") == "dark"


def test_unknown_key_raises(store):
    with pytest.raises(KeyError):
        store.get("nonexistent_key")

    with pytest.raises(KeyError):
        store.set("nonexistent_key", "value")
