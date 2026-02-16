"""
Public API for the extractor package.

Keep imports here stable so main.py and tests can do:
  from extractor import BrowserManager, extract_post_links, extract_post_data, extract_comments
"""

from .browser import BrowserManager
from .discovery import extract_post_links
from .normalization import extract_post_data
from .comments import extract_comments

__all__ = [
    "BrowserManager",
    "extract_post_links",
    "extract_post_data",
    "extract_comments",
]
