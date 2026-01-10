from langchain.tools import tool
from app.tools.browser import browser_manager

@tool
async def wait_for_selector(selector: str, timeout: int = 30000):
    """Waits for an element to be present on the page."""
    page = await browser_manager.get_page()
    try:
        await page.wait_for_selector(selector, timeout=timeout)
        return f"Element {selector} is now present."
    except Exception as e:
        return f"Timeout waiting for {selector}: {str(e)}"

@tool
async def wait_for_load_state(state: str = "networkidle"):
    """Waits for the page to reach a specific load state."""
    page = await browser_manager.get_page()
    try:
        await page.wait_for_load_state(state)
        return f"Page reached {state} state."
    except Exception as e:
        return f"Error waiting for load state: {str(e)}"
