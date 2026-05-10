"""Tests for run_async — §15 spec requirements."""

from __future__ import annotations

import time
import pytest

from PyQt6.QtCore import QCoreApplication

from aw_pyqt_ui.api.async_runner import run_async


def _pump(ms: int = 500) -> None:
    """Process Qt events for up to ``ms`` milliseconds."""
    deadline = time.monotonic() + ms / 1000
    while time.monotonic() < deadline:
        QCoreApplication.processEvents()
        time.sleep(0.01)


def test_on_done_fires_with_return_value(qapp):
    received = []
    run_async(fn=lambda: 42, on_done=lambda v: received.append(v))
    _pump()
    assert received == [42]


def test_on_error_fires_with_exception(qapp):
    errors = []
    exc = ValueError("boom")

    def _raise():
        raise exc

    run_async(fn=_raise, on_error=lambda e: errors.append(e))
    _pump()
    assert len(errors) == 1
    assert isinstance(errors[0], ValueError)
    assert str(errors[0]) == "boom"


def test_only_done_fires_on_success(qapp):
    done_calls = []
    error_calls = []
    run_async(
        fn=lambda: "ok",
        on_done=lambda v: done_calls.append(v),
        on_error=lambda e: error_calls.append(e),
    )
    _pump()
    assert done_calls == ["ok"]
    assert error_calls == []


def test_only_error_fires_on_failure(qapp):
    done_calls = []
    error_calls = []

    def _fail():
        raise RuntimeError("fail")

    run_async(
        fn=_fail,
        on_done=lambda v: done_calls.append(v),
        on_error=lambda e: error_calls.append(e),
    )
    _pump()
    assert done_calls == []
    assert len(error_calls) == 1


def test_neither_fires_twice(qapp):
    done_calls = []

    run_async(
        fn=lambda: "x",
        on_done=lambda v: done_calls.append(v),
    )
    _pump()
    assert len(done_calls) == 1
