"""pytest configuration — run Qt headless via offscreen platform."""

import os
import pytest

# Force offscreen rendering before any Qt import
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="session")
def qapp_args():
    return ["test-runner"]


@pytest.fixture
def mock_ctx(mocker):
    """Minimal AppContext stub for unit tests that don't need a live server."""
    from types import SimpleNamespace

    ctx = SimpleNamespace()
    ctx.client = mocker.MagicMock()

    from aw_pyqt_ui.stores.server_store import ServerStore
    from aw_pyqt_ui.stores.buckets_store import BucketsStore
    from aw_pyqt_ui.stores.settings_store import SettingsStore

    ctx.server = ServerStore(ctx)
    ctx.buckets = BucketsStore(ctx)
    ctx.settings = SettingsStore(ctx)
    ctx.nav = None
    ctx._cli_args = SimpleNamespace(start_view=None, testing=False, token=None, server_url=None)
    return ctx
