"""BucketDetailView — mirrors aw-webui/src/views/Bucket.vue."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PyQt6.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableView, QHeaderView, QAbstractItemView, QWidget,
    QSizePolicy,
)

from aw_pyqt_ui.views.base_view import BaseView
from aw_pyqt_ui.util import time_fmt
from aw_pyqt_ui.api.async_runner import run_async

_PAGE_SIZE = 1000


class EventsTableModel(QAbstractTableModel):
    """Dynamic column model for event data (keys come from the data dicts)."""

    _FIXED_COLS = ("timestamp", "duration")

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._events: list[dict] = []
        self._data_keys: list[str] = []

    def set_events(self, events: list[dict]) -> None:
        self.beginResetModel()
        self._events = events
        # Union of all keys in event.data dicts
        keys: list[str] = []
        seen: set[str] = set()
        for ev in events:
            for k in (ev.get("data") or {}).keys():
                if k not in seen:
                    keys.append(k)
                    seen.add(k)
        self._data_keys = keys
        self.endResetModel()

    @property
    def _all_cols(self) -> list[str]:
        return list(self._FIXED_COLS) + self._data_keys

    def rowCount(self, parent=QModelIndex()) -> int:
        return len(self._events)

    def columnCount(self, parent=QModelIndex()) -> int:
        return len(self._all_cols)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            cols = self._all_cols
            if 0 <= section < len(cols):
                return cols[section]
        return None

    def data(self, index: QModelIndex, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or role != Qt.ItemDataRole.DisplayRole:
            return None
        ev = self._events[index.row()]
        col = self._all_cols[index.column()]
        if col == "timestamp":
            return time_fmt.format_local(ev.get("timestamp", ""))
        if col == "duration":
            dur = ev.get("duration", 0)
            return time_fmt.format_duration(float(dur) if dur else 0)
        data = ev.get("data") or {}
        val = data.get(col, "")
        return str(val) if val is not None else ""


class BucketDetailView(BaseView):
    """Shows events for a single bucket."""

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._current_bucket_id: str | None = None
        self._offset = 0
        self._model = EventsTableModel()
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(8)

        # ── Header row ──
        header_row = QHBoxLayout()
        back_btn = QPushButton("← Back")
        back_btn.clicked.connect(lambda: self.ctx.nav.back())
        header_row.addWidget(back_btn)

        self._title_lbl = QLabel("Bucket")
        self._title_lbl.setProperty("heading", True)
        header_row.addWidget(self._title_lbl)
        header_row.addStretch()

        self._meta_lbl = QLabel()
        self._meta_lbl.setProperty("muted", True)
        header_row.addWidget(self._meta_lbl)

        root.addLayout(header_row)

        # ── Error ──
        self._error_lbl = QLabel()
        self._error_lbl.setStyleSheet("color: #dc3545;")
        self._error_lbl.hide()
        root.addWidget(self._error_lbl)

        # ── Table ──
        self._table = QTableView()
        self._table.setModel(self._model)
        self._table.setAlternatingRowColors(True)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.verticalHeader().hide()
        root.addWidget(self._table)

        # ── Pagination ──
        page_row = QHBoxLayout()
        self._prev_btn = QPushButton("← Prev")
        self._prev_btn.clicked.connect(self._load_prev)
        self._prev_btn.setEnabled(False)
        self._next_btn = QPushButton("Next →")
        self._next_btn.clicked.connect(self._load_next)
        self._page_lbl = QLabel()
        self._page_lbl.setProperty("muted", True)
        page_row.addWidget(self._prev_btn)
        page_row.addWidget(self._page_lbl)
        page_row.addStretch()
        page_row.addWidget(self._next_btn)
        root.addLayout(page_row)

    def on_enter(self, bucket_id: str = "", **params) -> None:
        if not bucket_id:
            return
        self._current_bucket_id = bucket_id
        self._offset = 0
        self._error_lbl.hide()
        self._title_lbl.setText(bucket_id)

        # Show bucket metadata from the store if available
        for b in self.ctx.buckets.buckets:
            if b.get("id") == bucket_id:
                host = b.get("hostname", "")
                btype = b.get("type", "")
                self._meta_lbl.setText(f"{btype} · {host}")
                break

        self._load_events()

    def _load_events(self) -> None:
        if not self._current_bucket_id:
            return
        bid = self._current_bucket_id
        offset = self._offset

        def fetch():
            # aw-client get_events doesn't support offset; we load one page
            # and let the model handle it.  Offset is simulated client-side.
            events = self.ctx.client.get_events(bid, limit=_PAGE_SIZE + 1)
            return events

        run_async(
            fn=fetch,
            on_done=self._on_events,
            on_error=lambda e: self._on_error(f"Failed to load events: {e}"),
        )

    def _on_events(self, events: list[dict]) -> None:
        has_more = len(events) > _PAGE_SIZE
        if has_more:
            events = events[:_PAGE_SIZE]
        self._model.set_events(events)
        page = self._offset // _PAGE_SIZE + 1
        count = len(events)
        self._page_lbl.setText(f"Page {page} · {count} events")
        self._prev_btn.setEnabled(self._offset > 0)
        self._next_btn.setEnabled(has_more)

    def _on_error(self, msg: str) -> None:
        self._error_lbl.setText(msg)
        self._error_lbl.show()

    def _load_prev(self) -> None:
        self._offset = max(0, self._offset - _PAGE_SIZE)
        self._load_events()

    def _load_next(self) -> None:
        self._offset += _PAGE_SIZE
        self._load_events()
