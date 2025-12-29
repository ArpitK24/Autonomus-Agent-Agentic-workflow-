import asyncio
from typing import Optional
from playwright.async_api import async_playwright, Browser, BrowserContext, Page, Playwright
from app.core.config import get_settings

settings = get_settings()

class BrowserManager:
    _instance = None
    _playwright: Optional[Playwright] = None
    _browser: Optional[Browser] = None
    _context: Optional[BrowserContext] = None
    _page: Optional[Page] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(BrowserManager, cls).__new__(cls)
        return cls._instance

    async def start(self):
        """Initializes the browser session."""
        if not self._playwright:
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(
                headless=settings.HEADLESS,
                args=["--no-sandbox", "--disable-setuid-sandbox"]
            )
            self._context = await self._browser.new_context(
                viewport={"width": 1280, "height": 720},
                record_video_dir="videos/"
            )
            self._page = await self._context.new_page()

    async def get_page(self) -> Page:
        """Returns the current page, initializing if necessary."""
        if not self._page or self._page.is_closed():
            await self.start()
        return self._page

    async def take_screenshot(self, name: str = "screenshot") -> str:
        """Takes a screenshot and returns the path."""
        page = await self.get_page()
        path = f"screenshots/{name}.png"
        await page.screenshot(path=path)
        return path

    async def get_screenshot_base64(self) -> str:
        """Returns the current page as a base64 encoded string."""
        import base64
        page = await self.get_page()
        screenshot_bytes = await page.screenshot()
        return base64.b64encode(screenshot_bytes).decode("utf-8")

    async def stop(self):
        """Closes the browser session."""
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        
        self._context = None
        self._browser = None
        self._playwright = None
        self._page = None

browser_manager = BrowserManager()
