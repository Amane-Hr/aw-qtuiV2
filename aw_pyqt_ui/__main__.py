"""Entry point: python -m aw_pyqt_ui"""

from __future__ import annotations

import argparse
import os
import sys

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QSettings

from aw_pyqt_ui.context import AppContext
from aw_pyqt_ui.app import MainWindow


def _resolve_token(cli_token: str | None) -> str | None:
    """Token resolution: --token > AW_API_TOKEN env > QSettings."""
    if cli_token:
        return cli_token
    env = os.environ.get("AW_API_TOKEN")
    if env:
        return env
    qs = QSettings("ActivityWatch", "aw-pyqt-ui")
    stored = qs.value("api_token")
    return stored or None


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="aw-pyqt-ui",
        description="Native PyQt6 desktop UI for ActivityWatch",
    )
    parser.add_argument(
        "--server-url",
        default=None,
        metavar="URL",
        help="aw-server base URL (default: http://127.0.0.1:5600, or :5666 if --testing)",
    )
    parser.add_argument(
        "--testing",
        action="store_true",
        help="Connect to testing server (port 5666)",
    )
    parser.add_argument(
        "--token",
        default=None,
        metavar="TOKEN",
        help="API token (overrides AW_API_TOKEN env var and stored token)",
    )
    parser.add_argument(
        "--start-view",
        default=None,
        metavar="VIEW",
        help="View to open on launch (overrides settings.landingpage)",
    )
    args = parser.parse_args()

    QApplication.setOrganizationName("ActivityWatch")
    QApplication.setApplicationName("aw-pyqt-ui")

    app = QApplication(sys.argv)
    app.setApplicationDisplayName("ActivityWatch")

    # Resolve token before building QSettings-backed stores
    args.token = _resolve_token(args.token)

    ctx = AppContext.create(args)
    window = MainWindow(ctx)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
