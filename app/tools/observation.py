from langchain.tools import tool
from app.tools.browser import browser_manager

@tool
async def get_dom_snapshot():
    """Returns a simplified text representation of the DOM."""
    page = await browser_manager.get_page()
    # Simple extraction for now. Can be enhanced with accessibility tree.
    content = await page.evaluate("""() => {
        return document.body.innerText;
    }""")
    return content[:4000] # Limit token usage

@tool
async def take_screenshot(name: str = "debug"):
    """Takes a screenshot and returns the path."""
    path = await browser_manager.take_screenshot(name)
    return f"Screenshot saved to {path}"

@tool
async def capture_screen_base64():
    """Captures the current screen as a base64 string (for internal use)."""
    return await browser_manager.get_screenshot_base64()

@tool
async def get_interactive_elements():
    """Returns a list of interactive elements (buttons, links, inputs)."""
    page = await browser_manager.get_page()
    elements = await page.evaluate("""() => {
        const interactive = document.querySelectorAll('button, a, input, select');
        return Array.from(interactive).map(el => ({
            tag: el.tagName,
            text: el.innerText.slice(0, 50),
            id: el.id,
            class: el.className
        }));
    }""")
    return elements
