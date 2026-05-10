"""AppContext — dependency injection container passed to all views and widgets."""

from __future__ import annotations

from typing import TYPE_CHECKING

from aw_pyqt_ui.api.client import Client
from aw_pyqt_ui.stores.server_store import ServerStore
from aw_pyqt_ui.stores.buckets_store import BucketsStore
from aw_pyqt_ui.stores.settings_store import SettingsStore

if TYPE_CHECKING:
    import argparse
    from aw_pyqt_ui.app import NavigationController


class AppContext:
    """Single object threaded through every view and widget.

    ``nav`` is set by ``MainWindow.__init__`` after the context is built, because
    ``NavigationController`` depends on the widget stack which isn't ready at
    ``create()`` time.
    """

    def __init__(
        self,
        client: Client,
        server: ServerStore,
        buckets: BucketsStore,
        settings: SettingsStore,
        cli_args,
    ) -> None:
        self.client = client
        self.server = server
        self.buckets = buckets
        self.settings = settings
        self._cli_args = cli_args
        # Filled in by MainWindow after widget construction
        self.nav: NavigationController = None  # type: ignore[assignment]

    @classmethod
    def create(cls, args) -> "AppContext":
        """Build a fully wired AppContext from parsed CLI args."""
        client = Client(
            base_url=args.server_url,
            token=args.token,
            testing=args.testing,
        )

        # Stores are plain Python objects at this point — they hold no widgets.
        # We pass a minimal stub for ctx so they can call run_async; the real
        # ctx is assembled below and the stores' .ctx reference is updated.
        ctx = cls.__new__(cls)
        ctx._cli_args = args
        ctx.nav = None  # type: ignore[assignment]
        ctx.client = client

        ctx.settings = SettingsStore(ctx)
        ctx.server = ServerStore(ctx)
        ctx.buckets = BucketsStore(ctx)

        # Propagate initial timeout from settings → client
        timeout = ctx.settings.get("requestTimeout")
        client.set_request_timeout(timeout)

        return ctx
