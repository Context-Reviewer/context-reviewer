import time
from typing import List, Set
from playwright.sync_api import Page
from utils.logger import setup_logger

logger = setup_logger("discovery")

def extract_post_links(page: Page, group_url: str, max_posts: int = 50) -> List[str]:
    """
    Navigates to the group feed and extracts post permalinks.
    Handles infinite scroll.
    """
    logger.info(f"Navigating to {group_url}")
    try:
        page.goto(group_url, timeout=60000)
    except Exception as e:
        logger.error(f"Failed to load group URL: {e}")
        return []

    # Wait for initial load
    try:
        page.wait_for_selector('div[role="feed"]', timeout=10000)
    except:
        logger.warning("Feed role not found, attempting generic wait")
        page.wait_for_load_state("networkidle")

    discovered_links: Set[str] = set()
    scroll_attempts = 0
    max_scrolls = 20  # Bounded loop
    last_height = 0

    while len(discovered_links) < max_posts and scroll_attempts < max_scrolls:
        # Extract links
        # We look for anchor tags that contain /posts/ or /permalink/
        # And usually are inside a feed article
        links = page.locator('a[href*="/posts/"], a[href*="/permalink/"]').all()
        
        new_count = 0
        for link in links:
            href = link.get_attribute("href")
            if href:
                # Clean URL (remove query params for deduplication)
                clean_url = href.split('?')[0]
                if clean_url not in discovered_links:
                    discovered_links.add(clean_url)
                    new_count += 1
        
        logger.info(f"Found {new_count} new links. Total: {len(discovered_links)}")

        if len(discovered_links) >= max_posts:
            break

        # Scroll down
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(2) # Wait for content to load
        
        new_height = page.evaluate("document.body.scrollHeight")
        if new_height == last_height:
            scroll_attempts += 1
        else:
            scroll_attempts = 0 # Reset if we moved
        last_height = new_height

    return sorted(list(discovered_links))