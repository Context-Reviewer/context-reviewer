from pathlib import Path

from playwright.sync_api import sync_playwright

from extractor.normalization import extract_post_data


def test_snapshot_mode_never_calls_goto(monkeypatch):
    snapshot_path = Path(__file__).parent / "snapshots" / "mock_post.html"
    html = snapshot_path.read_text(encoding="utf-8")

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()

        # Load snapshot DOM without navigation
        page.set_content(html)

        # Hard guard: any navigation attempt fails the test
        def _boom(*args, **kwargs):
            raise AssertionError("page.goto() was called in snapshot mode (navigate=False)")

        monkeypatch.setattr(page, "goto", _boom, raising=True)

        # Must not call goto when navigate=False
        extract_post_data(page=page, post_url="http://mock.url/test", navigate=False)

        browser.close()
