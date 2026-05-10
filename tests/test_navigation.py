"""Tests for NavigationController — §15 spec requirements."""

from __future__ import annotations

import pytest
from PyQt6.QtWidgets import QStackedWidget

from aw_pyqt_ui.app import NavigationController
from aw_pyqt_ui.views.base_view import BaseView


class _TrackingView(BaseView):
    """View that records on_enter / on_leave calls."""

    def __init__(self):
        # Bypass ctx for unit tests
        from PyQt6.QtWidgets import QWidget
        QWidget.__init__(self)
        self.ctx = None
        self.entered: list[dict] = []
        self.left: int = 0

    def on_enter(self, **params):
        self.entered.append(dict(params))

    def on_leave(self):
        self.left += 1


@pytest.fixture
def nav_setup(qapp):
    stack = QStackedWidget()
    views: dict[str, BaseView] = {
        "home":      _TrackingView(),
        "buckets":   _TrackingView(),
        "settings":  _TrackingView(),
        "not_found": _TrackingView(),
    }
    for v in views.values():
        stack.addWidget(v)
    nav = NavigationController(stack, views)
    return nav, views, stack


def test_go_swaps_stack(nav_setup):
    nav, views, stack = nav_setup
    nav.go("home")
    assert stack.currentWidget() is views["home"]

    nav.go("buckets")
    assert stack.currentWidget() is views["buckets"]


def test_go_nonexistent_falls_back_to_not_found(nav_setup):
    nav, views, stack = nav_setup
    nav.go("nonexistent_view_xyz")
    assert stack.currentWidget() is views["not_found"]


def test_back_restores_previous_view(nav_setup):
    nav, views, stack = nav_setup
    nav.go("home")
    nav.go("buckets")
    nav.back()
    assert stack.currentWidget() is views["home"]


def test_forward_after_back(nav_setup):
    nav, views, stack = nav_setup
    nav.go("home")
    nav.go("buckets")
    nav.back()
    nav.forward()
    assert stack.currentWidget() is views["buckets"]


def test_back_noop_when_no_history(nav_setup):
    nav, views, stack = nav_setup
    nav.go("home")
    nav.back()  # nothing to go back to
    assert stack.currentWidget() is views["home"]


def test_view_changed_emits_correct_view(qapp, nav_setup):
    nav, views, _ = nav_setup
    received = []
    nav.view_changed.connect(lambda name, params: received.append((name, params)))

    nav.go("buckets")
    assert received[-1] == ("buckets", {})


def test_view_changed_emits_params(qapp, nav_setup):
    nav, views, _ = nav_setup
    # Add a view that accepts params
    nav._views["bucket_detail"] = _TrackingView()
    nav._stack.addWidget(nav._views["bucket_detail"])

    received = []
    nav.view_changed.connect(lambda name, params: received.append((name, params)))
    nav.go("bucket_detail", bucket_id="aw-test-bucket")
    assert received[-1] == ("bucket_detail", {"bucket_id": "aw-test-bucket"})


def test_on_enter_called_with_params(nav_setup):
    nav, views, _ = nav_setup
    nav.go("home")
    # Home view should have been entered once with no params
    assert views["home"].entered == [{}]


def test_on_leave_called_when_navigating_away(nav_setup):
    nav, views, _ = nav_setup
    nav.go("home")
    nav.go("buckets")
    assert views["home"].left == 1


def test_on_enter_on_leave_symmetry(nav_setup):
    nav, views, _ = nav_setup
    nav.go("home")
    nav.go("buckets")
    nav.back()
    # home: entered twice (direct + back), left once (when going to buckets)
    assert len(views["home"].entered) == 2
    assert views["home"].left == 1
    # buckets: entered once, left once (on back)
    assert len(views["buckets"].entered) == 1
    assert views["buckets"].left == 1
