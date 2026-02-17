import pytest
from playwright.sync_api._generated import Page as GeneratedPage

from extractor.browser import BrowserManager


@pytest.fixture(autouse=True)
def _block_page_goto_in_tests(monkeypatch, request):
    """
    Determinism guard: tests must not perform navigation.

    Opt-out for specific tests only by adding:
        @pytest.mark.allow_goto
    """
    if request.node.get_closest_marker("allow_goto") is not None:
        return

    def _boom(self, *args, **kwargs):
        raise AssertionError(
            "page.goto() is blocked during tests (determinism guard). "
            "Add @pytest.mark.allow_goto to opt out."
        )

    monkeypatch.setattr(GeneratedPage, "goto", _boom, raising=True)


@pytest.fixture
def browser_manager():
    """
    Snapshot-safe BrowserManager fixture.

    Forces snapshot mode so start() never requires user_data_dir and tests remain
    deterministic and offline.
    """
    mgr = BrowserManager()

    # Critical: force snapshot mode for all tests.
    mgr.mode = "snapshot"

    try:
        yield mgr
    finally:
        for method_name in ("close", "shutdown", "stop", "cleanup"):
            method = getattr(mgr, method_name, None)
            if callable(method):
                method()
                break
