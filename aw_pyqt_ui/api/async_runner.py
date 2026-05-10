"""async_runner — fire-and-forget worker dispatch via QThreadPool.

Usage::

    run_async(
        fn=lambda: client.get_buckets(),
        on_done=lambda buckets: self._refresh(buckets),
        on_error=lambda exc: self._show_error(str(exc)),
    )

``on_done`` and ``on_error`` are always delivered on the GUI thread via Qt's
cross-thread signal/slot mechanism (the signal emitter lives in the worker
thread; the slots are connected with default ``AutoConnection``).

Exactly one of ``on_done`` / ``on_error`` fires per ``run_async`` call.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PyQt6.QtCore import QObject, QRunnable, QThreadPool, pyqtSignal


class _WorkerSignals(QObject):
    done = pyqtSignal(object)
    error = pyqtSignal(Exception)


class _Worker(QRunnable):
    def __init__(self, fn: Callable[[], Any]) -> None:
        super().__init__()
        self.fn = fn
        self.signals = _WorkerSignals()
        # Keep alive until the thread pool is done with us
        self.setAutoDelete(True)

    def run(self) -> None:  # called in worker thread
        try:
            result = self.fn()
            self.signals.done.emit(result)
        except Exception as exc:  # noqa: BLE001
            self.signals.error.emit(exc)


def run_async(
    fn: Callable[[], Any],
    on_done: Callable[[Any], None] | None = None,
    on_error: Callable[[Exception], None] | None = None,
) -> _Worker:
    """Dispatch ``fn`` to the global QThreadPool.

    Returns the ``_Worker`` so callers can disconnect signals if needed,
    but in most cases the return value is ignored.
    """
    worker = _Worker(fn)
    if on_done is not None:
        worker.signals.done.connect(on_done)
    if on_error is not None:
        worker.signals.error.connect(on_error)
    QThreadPool.globalInstance().start(worker)
    return worker
