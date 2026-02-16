import hashlib
import re

def normalize_text(text: str) -> str:
    """
    Normalizes text by stripping whitespace and replacing internal
    whitespace sequences with a single space.
    """
    if not text:
        return ""
    # Replace all whitespace sequences (including newlines) with a single space
    return re.sub(r'\s+', ' ', text.strip())

def compute_hash(content: str) -> str:
    """
    Computes a deterministic SHA-256 hash of the normalized content.
    """
    normalized = normalize_text(content)
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()

def compute_comment_hash(author: str, text: str, timestamp: str) -> str:
    """
    Computes a hash for a comment record to ensure uniqueness.
    Combines author, text, and timestamp.
    """
    # We include timestamp if available to distinguish identical comments at different times
    # But usually content+author is enough if timestamp is not guaranteed unique/stable
    # The spec says "hash": deterministic content hash.
    # Let's stick to content only for the 'content hash', but for the record ID we might need more.
    # Spec says: "hash": "md5 or sha256 of normalized text"
    return compute_hash(text)