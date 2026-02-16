import time
import datetime
from typing import List, Dict, Any, Set
from playwright.sync_api import Page, Locator
from utils.logger import setup_logger
from utils.hashing import compute_hash

logger = setup_logger("comment_extraction")

def _utc_now_z() -> str:
    return datetime.datetime.now(datetime.UTC).isoformat().replace("+00:00", "Z")
def extract_comments(page: Page, post_url: str, target_author: str, max_rounds: int = 20, navigate: bool = True) -> List[Dict[str, Any]]:
    """
    Extracts comments for a specific target author from a Facebook post.
    Handles modals, infinite scroll expansion, and reply threads.
    """
    logger.info(f"Extracting comments by '{target_author}' from {post_url}")
    
    if navigate:
        try:
            page.goto(post_url, timeout=60000)
        except Exception as e:
            logger.error(f"Failed to navigate: {e}")
            return []

    # 1. Determine Scope (Modal vs Body)
    try:
        modal = page.locator('div[role="dialog"]')
        modal.wait_for(state="visible", timeout=5000)
        scope = modal
        logger.info("Detected modal dialog, scoping extraction to dialog.")
    except:
        scope = page.locator("body")
        logger.info("No modal detected, scoping to body.")

    # 2. Expansion Loop
    # We want to expand "View more comments", "View previous comments", "View replies"
    # We limit this to max_rounds to avoid infinite loops
    
    # Common text patterns for expansion buttons (Regex for robustness)
    import re
    expansion_patterns = [
        re.compile(r"View.*more.*comments", re.IGNORECASE),
        re.compile(r"View.*previous.*comments", re.IGNORECASE),
        re.compile(r"View.*replies", re.IGNORECASE),
        re.compile(r"See.*more", re.IGNORECASE),
        re.compile(r"\d+\s+repl(y|ies)", re.IGNORECASE),  # "3 replies"
        re.compile(r"more\s+comments", re.IGNORECASE)
    ]
    
    start_time = time.time()
    
    for round_idx in range(max_rounds):
        expanded_count = 0
        found_buttons = []
        
        # Iterate through regex patterns
        for pattern in expansion_patterns:
            try:
                # Use Playwright's built-in text matching with regex
                buttons = scope.get_by_text(pattern).all()
                found_buttons.extend(buttons)
            except Exception as e:
                logger.warning(f"Error finding buttons for pattern '{pattern}': {e}")
        
        # Deduplicate buttons by robust handle? Hard with Playwright objects.
        # We'll just try to click them.
        
        if not found_buttons:
            logger.info("No more expansion buttons found.")
            break
            
        # Click unique visible buttons
        clicked_in_round = 0
        for btn in found_buttons:
            try:
                if btn.is_visible():
                    btn.click(timeout=2000)
                    clicked_in_round += 1
                    time.sleep(1) # Wait for DOM update
            except:
                # Element might be detached or covered
                continue
                
        logger.info(f"Round {round_idx+1}: Clicked {clicked_in_round} expansion buttons.")
        
        if clicked_in_round == 0:
            logger.info("Stabilized (no clickable buttons found).")
            break
            
        # Scroll to bottom to trigger lazy loading if needed
        if round_idx % 3 == 0:
             page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
             time.sleep(2)

    # 3. Extraction Phase
    # Now that DOM is expanded, find all comment containers
    # Prefer role="article"
    
    comment_articles = scope.locator('div[role="article"]').all()
    logger.info(f"Scanning {len(comment_articles)} comment candidates...")
    
    extracted_comments = []
    seen_hashes = set()
    
    for article in comment_articles:
        try:
            # Check for author
            # Does this article contain the target author name?
            # We search for text inside the article
            if target_author.lower() not in article.inner_text().lower():
                continue
            
            # Found potential match, verify author name is in a header/link position
            # This is heuristic but "Clean Room" constraint means we can't use class names
            # We look for the author name in an anchor tag or strong tag
            
            author_element = article.get_by_text(target_author, exact=True).first
            if not author_element.is_visible():
                continue
            
            # Verify authorship scope:
            # The found author name must belong to THIS article, not a nested one.
            # We check if the closest role="article" ancestor of the author element is the current article.
            try:
                is_direct_author = author_element.evaluate(
                    "(node, root) => node.closest('div[role=\"article\"]') === root", 
                    article.element_handle()
                )
                if not is_direct_author:
                    # The author name belongs to a nested article (e.g. a reply inside this comment)
                    # We will catch it when we process that nested article.
                    continue
            except Exception as e:
                logger.warning(f"Error checking author scope: {e}")
                continue

            # Extract Text
            # Largest div[dir="auto"] usually
            text_blocks = article.locator('div[dir="auto"]').all()
            if not text_blocks:
                # Fallback to span with dir="auto"
                text_blocks = article.locator('span[dir="auto"]').all()
                
            comment_text = ""
            # Sort by length (descending) - comment body is usually the longest text block
            sorted_blocks = sorted(text_blocks, key=lambda b: len(b.inner_text() or ""), reverse=True)
            if sorted_blocks:
                comment_text = sorted_blocks[0].inner_text()
            
            if not comment_text:
                continue
                
            # Create Record
            from datetime import datetime, UTC
            timestamp = datetime.now(UTC).isoformat().replace("+00:00", "Z")

            # Try to find a real timestamp if possible (e.g. abbr element or 'time' role), but keeping it simple
            
            content_hash = compute_hash(comment_text)
            
            # De-duplication
            # Unique key: post_url + content_hash (assuming author is fixed target)
            unique_key = f"{post_url}:{content_hash}"
            
            if unique_key in seen_hashes:
                continue
                
            seen_hashes.add(unique_key)
            
            extracted_comments.append({
                "post_url": post_url,
                "author": target_author, # We matched this
                "comment_text": comment_text,
                "captured_at": timestamp,
                "hash": content_hash
            })
            
        except Exception as e:
            logger.warning(f"Error processing comment candidate: {e}")
            continue

    logger.info(f"Extracted {len(extracted_comments)} comments for '{target_author}'.")
    return extracted_comments