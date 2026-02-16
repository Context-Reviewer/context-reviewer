import os

from extractor.browser import BrowserManager
from extractor.comments import extract_comments
from extractor.normalization import extract_post_data


def test_extract_comments(browser_manager):
    snapshot_path = os.path.join(os.path.dirname(__file__), "snapshots", "mock_post.html")
    with open(snapshot_path, "r", encoding="utf-8") as f:
        html = f.read()

    browser_manager.load_snapshot(html)
    page = browser_manager.get_page()

    comments = extract_comments(
        page,
        "http://mock.url/post/1",
        "Sean Roy",
        max_rounds=1,
        navigate=False,
    )

    assert len(comments) == 2
    texts = [c["comment_text"] for c in comments]

    # Be resilient to snapshot wording changes:
    assert any(t.startswith("This is a comment by Sean") for t in texts)
    assert any(t.startswith("This is a reply by Sean") for t in texts)


def test_extract_post_data(browser_manager):
    snapshot_path = os.path.join(os.path.dirname(__file__), "snapshots", "mock_post.html")
    with open(snapshot_path, "r", encoding="utf-8") as f:
        html = f.read()

    browser_manager.load_snapshot(html)
    page = browser_manager.get_page()

    post = extract_post_data(page, "http://mock.url/post/1", navigate=False)
    assert post["post_url"] == "http://mock.url/post/1"
    assert "body" in post
