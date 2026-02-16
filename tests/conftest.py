import pytest

from extractor.browser import BrowserManager


@pytest.fixture
def browser_manager():
    """
    Provides a BrowserManager in snapshot mode for tests.

    The manager is responsible for creating the ephemeral Playwright context.
    Tests call load_snapshot(html) before using get_page().
    """
    bm = BrowserManager(mode="snapshot", user_data_dir=None, headless=True)
    bm.start()
    try:
        yield bm
    finally:
        bm.close()
