import json
from typing import List, Dict, Any
from utils.logger import setup_logger

logger = setup_logger("fusion")

def load_jsonl(filepath: str) -> List[Dict[str, Any]]:
    data = []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    data.append(json.loads(line))
    except FileNotFoundError:
        logger.warning(f"File not found: {filepath}")
    return data

def fuse_data(posts_file: str, comments_file: str) -> List[Dict[str, Any]]:
    """
    Combines normalized posts and extracted comments into a single structure.
    """
    logger.info("Starting fusion process...")
    
    posts = load_jsonl(posts_file)
    comments = load_jsonl(comments_file)
    
    logger.info(f"Loaded {len(posts)} posts and {len(comments)} comments.")
    
    # Index posts by URL
    posts_by_url = {p["post_url"]: p for p in posts}
    
    # Group comments by URL
    comments_by_url: Dict[str, List[Dict[str, Any]]] = {}
    for c in comments:
        url = c["post_url"]
        if url not in comments_by_url:
            comments_by_url[url] = []
        comments_by_url[url].append(c)
        
    fusion_records = []
    
    # Iterate over posts to create fusion records
    # We prioritize posts that exist in our normalized set
    for url, post in posts_by_url.items():
        post_comments = comments_by_url.get(url, [])
        
        # Sort comments deterministically by hash (or timestamp if available)
        # Spec says: Sort deterministically.
        # We used hash in comments extractor.
        post_comments.sort(key=lambda x: x.get("hash", ""))
        
        record = {
            "post": post,
            "comments": post_comments,
            "meta": {
                "comment_count": len(post_comments)
            }
        }
        fusion_records.append(record)
        
    # Handle orphan comments (comments where we missed the post normalization?)
    # Usually shouldn't happen if pipeline is linear, but good to check.
    for url, comms in comments_by_url.items():
        if url not in posts_by_url:
            logger.warning(f"Found {len(comms)} orphan comments for {url}")
            # Create a stub post? Or skip?
            # Spec says "No missing post_url linkage".
            # If we don't have the post body, we can still report the comments.
            record = {
                "post": {"post_url": url, "body": "", "author": "Unknown", "status": "missing_normalization"},
                "comments": sorted(comms, key=lambda x: x.get("hash", "")),
                "meta": {
                    "comment_count": len(comms),
                    "orphan": True
                }
            }
            fusion_records.append(record)
            
    # Sort fusion records by post URL
    fusion_records.sort(key=lambda x: x["post"]["post_url"])
    
    logger.info(f"Generated {len(fusion_records)} fusion records.")
    return fusion_records

def save_fusion(records: List[Dict[str, Any]], output_file: str):
    with open(output_file, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")
    logger.info(f"Saved fusion data to {output_file}")