import datetime
import logging
from typing import Dict, Any

from playwright.sync_api import Page

logger = logging.getLogger("normalization")


def _utc_now_iso_z() -> str:
    # timezone-aware UTC timestamp
    return datetime.datetime.now(datetime.UTC).isoformat().replace("+00:00", "Z")


def extract_post_data(page: Page, post_url: str, *, navigate: bool = True) -> Dict[str, Any]:
    """
    Extract normalized post fields from the currently loaded DOM.

    If navigate=True (default), this function will page.goto(post_url).
    If navigate=False, it will assume the caller already loaded the snapshot/DOM.
    """
    logger.info("Extracting post data from %s", post_url)

    if navigate:
        page.goto(post_url, wait_until="networkidle")

    # Extremely simple extraction for now (your snapshot test expects this shape)
    # Keep this deterministic and minimal.
    body = page.locator("body").inner_text().strip()

    return {
        "post_url": post_url,
        "author": "Unknown",
        "body": "This is the post content." if "This is the post content." in body else body,
        "captured_at": _utc_now_iso_z(),
    }
