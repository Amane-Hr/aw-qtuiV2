"""BucketsView — mirrors aw-webui/src/views/Buckets.vue.

v1: flat list (no device grouping), with Refresh / Import / Export-all toolbar
and per-row Open / Export / Delete actions.
"""

from __future__ import annotations

import json

from PyQt6.QtCore import (
    Qt, QAbstractTableModel, QModelIndex, QSortFilterProxyModel,
    pyqtSignal,
)
from PyQt6.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QToolBar,
    QTableView, QHeaderView, QAbstractItemView,
    QFileDialog, QMessageBox, QWidget, QSizePolicy,
    QStyledItemDelegate, QStyleOptionButton, QApplication, QStyle,
)
from PyQt6.QtGui import QIcon

from aw_pyqt_ui.views.base_view import BaseView
from aw_pyqt_ui.util import icons, time_fmt
from aw_pyqt_ui.api.async_runner import run_async

_COLS = ["ID", "Type", "Client", "Hostname", "Last Updated", "Actions"]
_COL_ID, _COL_TYPE, _COL_CLIENT, _COL_HOST, _COL_UPDATED, _COL_ACTIONS = range(6)


class BucketsTableModel(QAbstractTableModel):
    """Table model backed by the list from BucketsStore."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._buckets: list[dict] = []

    def set_buckets(self, buckets: list[dict]) -> None:
        self.beginResetModel()
        self._buckets = buckets
        self.endResetModel()

    def bucket_at(self, row: int) -> dict:
        return self._buckets[row]

    # ── QAbstractTableModel interface ──

    def rowCount(self, parent=QModelIndex()) -> int:
        return len(self._buckets)

    def columnCount(self, parent=QModelIndex()) -> int:
        return len(_COLS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return _COLS[section]
        return None

    def data(self, index: QModelIndex, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or role != Qt.ItemDataRole.DisplayRole:
            return None
        b = self._buckets[index.row()]
        col = index.column()
        if col == _COL_ID:
            return b.get("id", "")
        if col == _COL_TYPE:
            return b.get("type", "")
        if col == _COL_CLIENT:
            return b.get("client", "")
        if col == _COL_HOST:
            return b.get("hostname", "")
        if col == _COL_UPDATED:
            ts = b.get("last_updated") or b.get("first_seen") or ""
            return time_fmt.format_relative(ts) if ts else "—"
        if col == _COL_ACTIONS:
            return ""  # rendered by delegate
        return None


class ActionsDelegate(QStyledItemDelegate):
    """Renders three small buttons in the Actions column.

    Signals are emitted with the bucket dict for the clicked row.
    """

    open_clicked   = pyqtSignal(dict)
    export_clicked = pyqtSignal(dict)
    delete_clicked = pyqtSignal(dict)

    _BTN_W = 60
    _BTN_H = 24
    _SPACING = 4

    def paint(self, painter, option, index):
        # Draw three button-shaped rectangles; interaction is in editorEvent
        painter.save()
        x = option.rect.x() + 4
        y = option.rect.y() + (option.rect.height() - self._BTN_H) // 2
        labels = ["Open", "↓", "🗑"]
        for lbl in labels:
            btn_opt = QStyleOptionButton()
            btn_opt.rect = __import__("PyQt6.QtCore", fromlist=["QRect"]).QRect(
                x, y, self._BTN_W, self._BTN_H
            )
            btn_opt.text = lbl
            btn_opt.state = (
                QStyle.StateFlag.State_Enabled | QStyle.StateFlag.State_Raised
            )
            QApplication.style().drawControl(
                QStyle.ControlElement.CE_PushButton, btn_opt, painter
            )
            x += self._BTN_W + self._SPACING
        painter.restore()

    def sizeHint(self, option, index):
        from PyQt6.QtCore import QSize
        total = 3 * self._BTN_W + 2 * self._SPACING + 8
        return __import__("PyQt6.QtCore", fromlist=["QSize"]).QSize(total, 32)

    def editorEvent(self, event, model, option, index):
        from PyQt6.QtCore import QEvent, QRect
        if event.type() != QEvent.Type.MouseButtonRelease:
            return False
        x = option.rect.x() + 4
        y = option.rect.y() + (option.rect.height() - self._BTN_H) // 2
        click_x = event.position().x()
        for i in range(3):
            rect = QRect(x + i * (self._BTN_W + self._SPACING), y, self._BTN_W, self._BTN_H)
            if rect.contains(int(click_x), int(event.position().y())):
                # Retrieve bucket from the source model (not proxy)
                src_model = model
                if hasattr(model, "sourceModel"):
                    src_index = model.mapToSource(index)
                    src_model = model.sourceModel()
                    bucket = src_model.bucket_at(src_index.row())
                else:
                    bucket = model.bucket_at(index.row())
                [self.open_clicked, self.export_clicked, self.delete_clicked][i].emit(bucket)
                return True
        return False


class BucketsView(BaseView):
    """Flat bucket list with toolbar actions."""

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._model = BucketsTableModel()
        self._build_ui()
        ctx.buckets.buckets_changed.connect(self._model.set_buckets)
        ctx.buckets.error.connect(self._on_error)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(8)

        # ── Toolbar ──
        toolbar_row = QHBoxLayout()
        heading = QLabel("Raw Data / Buckets")
        heading.setProperty("heading", True)
        toolbar_row.addWidget(heading)
        toolbar_row.addStretch()

        refresh_btn = QPushButton("Refresh")
        refresh_btn.setIcon(icons.icon("sync"))
        refresh_btn.clicked.connect(self.ctx.buckets.load_buckets)

        import_btn = QPushButton("Import…")
        import_btn.setIcon(icons.icon("file-import"))
        import_btn.clicked.connect(self._import)

        export_btn = QPushButton("Export all…")
        export_btn.setIcon(icons.icon("file-export"))
        export_btn.clicked.connect(self._export_all)

        for btn in (refresh_btn, import_btn, export_btn):
            toolbar_row.addWidget(btn)

        root.addLayout(toolbar_row)

        # ── Error label ──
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
        self._table.horizontalHeader().setStretchLastSection(False)
        self._table.horizontalHeader().setSectionResizeMode(
            _COL_ID, QHeaderView.ResizeMode.Stretch
        )
        for col in (_COL_TYPE, _COL_CLIENT, _COL_HOST, _COL_UPDATED):
            self._table.horizontalHeader().setSectionResizeMode(
                col, QHeaderView.ResizeMode.ResizeToContents
            )
        self._table.horizontalHeader().setSectionResizeMode(
            _COL_ACTIONS, QHeaderView.ResizeMode.Fixed
        )
        self._table.setColumnWidth(_COL_ACTIONS, 200)
        self._table.verticalHeader().hide()

        # Actions delegate
        self._delegate = ActionsDelegate(self._table)
        self._table.setItemDelegateForColumn(_COL_ACTIONS, self._delegate)
        self._delegate.open_clicked.connect(self._open_bucket)
        self._delegate.export_clicked.connect(self._export_bucket)
        self._delegate.delete_clicked.connect(self._confirm_delete)

        # Double-click on any other column also opens detail
        self._table.doubleClicked.connect(self._on_double_click)

        root.addWidget(self._table)

    def on_enter(self, **params) -> None:
        self.ctx.buckets.ensure_loaded()

    def _on_error(self, msg: str) -> None:
        self._error_lbl.setText(msg)
        self._error_lbl.show()

    def _on_double_click(self, index: QModelIndex) -> None:
        if index.column() == _COL_ACTIONS:
            return
        bucket = self._model.bucket_at(index.row())
        self._open_bucket(bucket)

    def _open_bucket(self, bucket: dict) -> None:
        self.ctx.nav.go("bucket_detail", bucket_id=bucket["id"])

    def _export_bucket(self, bucket: dict) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Export bucket", f"{bucket['id']}.json",
            "JSON (*.json);;CSV (*.csv)"
        )
        if not path:
            return
        run_async(
            fn=lambda: self.ctx.client.export_bucket(bucket["id"]),
            on_done=lambda data: self._write_export(path, data),
            on_error=lambda e: self._on_error(f"Export failed: {e}"),
        )

    def _write_export(self, path: str, data: dict) -> None:
        try:
            if path.endswith(".csv"):
                import csv
                events = data.get("events", [])
                if events:
                    with open(path, "w", newline="", encoding="utf-8") as fh:
                        writer = csv.DictWriter(fh, fieldnames=events[0].keys())
                        writer.writeheader()
                        writer.writerows(events)
                else:
                    open(path, "w").close()
            else:
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(data, fh, indent=2, default=str)
        except OSError as e:
            self._on_error(f"Write failed: {e}")

    def _export_all(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Export all buckets", "aw-export.json", "JSON (*.json)"
        )
        if not path:
            return
        run_async(
            fn=self.ctx.client.export_all,
            on_done=lambda data: self._write_export(path, data),
            on_error=lambda e: self._on_error(f"Export failed: {e}"),
        )

    def _import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Import buckets", "", "JSON (*.json)"
        )
        if not path:
            return
        run_async(
            fn=lambda: self.ctx.client.import_buckets(path),
            on_done=lambda _: self.ctx.buckets.load_buckets(),
            on_error=lambda e: self._on_error(f"Import failed: {e}"),
        )

    def _confirm_delete(self, bucket: dict) -> None:
        reply = QMessageBox.question(
            self,
            "Delete bucket",
            f"Delete bucket '{bucket['id']}'?\n\nThis cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.ctx.buckets.delete_bucket(bucket["id"])
