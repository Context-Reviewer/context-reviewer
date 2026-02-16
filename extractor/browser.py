import os
from playwright.sync_api import sync_playwright, Page, BrowserContext, Playwright
from typing import Optional
import logging
from utils.logger import setup_logger

logger = setup_logger("browser_manager")

class BrowserManager:
    """
    Manages the Playwright browser session.
    Supports 'live' (persistent context) and 'snapshot' (static HTML) modes.
    """
    def __init__(self, mode: str = "live", user_data_dir: Optional[str] = None, headless: bool = False):
        self.mode = mode
        self.user_data_dir = user_data_dir
        self.headless = headless
        self.playwright: Optional[Playwright] = None
        self.browser_context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self._started = False

    def start(self):
        """Starts the Playwright engine and context."""
        if self._started:
            return

        self.playwright = sync_playwright().start()
        
        if self.mode == "live":
            if not self.user_data_dir:
                raise ValueError("user_data_dir is required for live mode")
            
            logger.info(f"Launching persistent context from {self.user_data_dir}")
            self.browser_context = self.playwright.chromium.launch_persistent_context(
                user_data_dir=self.user_data_dir,
                headless=self.headless,
                viewport={"width": 1280, "height": 720},
                args=["--disable-notifications"] # Minimize distractions
            )
            self.page = self.browser_context.pages[0] if self.browser_context.pages else self.browser_context.new_page()

        elif self.mode == "snapshot":
            logger.info("Launching ephemeral context for snapshot mode")
            browser = self.playwright.chromium.launch(headless=True)
            self.browser_context = browser.new_context()
            self.page = self.browser_context.new_page()
            
        self._started = True

    def get_page(self) -> Page:
        if not self.page:
            self.start()
        return self.page

    def load_snapshot(self, html_content: str):
        """Loads HTML content directly into the page (for snapshot mode)."""
        if self.mode != "snapshot":
            logger.warning("load_snapshot called in non-snapshot mode")
        
        page = self.get_page()
        page.set_content(html_content)

    def close(self):
        if self.browser_context:
            self.browser_context.close()
        if self.playwright:
            self.playwright.stop()
        self._started = False
        logger.info("Browser session closed")