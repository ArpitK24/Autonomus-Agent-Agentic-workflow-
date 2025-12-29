from typing import Optional, Literal
from langchain.tools import tool
from app.tools.browser import browser_manager

@tool
async def goto_page(url: str):
    """Navigates to the specified URL."""
    page = await browser_manager.get_page()
    await page.goto(url)
    return f"Navigated to {url}"

@tool
async def click_element(selector: str, force: bool = False):
    """Clicks an element specified by the CSS selector."""
    page = await browser_manager.get_page()
    try:
        # Self-correction: highlight before action
        locator = page.locator(selector).first
        await locator.highlight()
        await locator.click(force=force)
        return f"Clicked element: {selector}"
    except Exception as e:
        return f"Failed to click {selector}: {str(e)}"

@tool
async def fill_form(selector: str, value: str):
    """Fills a form element with the provided value."""
    page = await browser_manager.get_page()
    try:
        locator = page.locator(selector).first
        await locator.highlight()
        await locator.fill(value)
        return f"Filled {selector} with value"
    except Exception as e:
        return f"Failed to fill {selector}: {str(e)}"

@tool
async def scroll(direction: Literal["up", "down", "top", "bottom"] = "down"):
    """Scrolls the page."""
    page = await browser_manager.get_page()
    if direction == "top":
        await page.evaluate("window.scrollTo(0, 0)")
    elif direction == "bottom":
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    elif direction == "up":
        await page.evaluate("window.scrollBy(0, -500)")
    else:
        await page.evaluate("window.scrollBy(0, 500)")
    return f"Scrolled {direction}"
