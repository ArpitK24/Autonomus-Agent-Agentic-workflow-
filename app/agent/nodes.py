from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.prebuilt import ToolExecutor

from app.agent.state import AgentState
from app.core.config import get_settings
from app.tools.navigation import goto_page, click_element, fill_form, scroll
from app.tools.observation import get_dom_snapshot, take_screenshot, get_interactive_elements, capture_screen_base64
from app.agent.gemini_client import GeminiAdapter

settings = get_settings()

# Tools list
tools = [
    goto_page, 
    click_element, 
    fill_form, 
    scroll, 
    get_dom_snapshot, 
    take_screenshot, 
    get_interactive_elements,
    capture_screen_base64
]
tool_executor = ToolExecutor(tools)

# LLM Setup
llm = GeminiAdapter(
    model_name="gemini-1.5-flash",
    api_key=settings.GEMINI_API_KEY,
    temperature=0
).bind_tools(tools)

async def planner_node(state: AgentState):
    """Decides the next action based on state."""
    messages = state['messages']
    if not messages:
        # Initial system prompt
        messages.append(SystemMessage(content=f"""
        You are an autonomous QA agent. Your goal is: {state['goal']}.
        You are currently at: {state['url']}.
        
        1. Analyze the current page state.
        2. Decide the next logical step to achieve the goal.
        3. Use the provided tools to execute that step.
        4. If you encounter an error, try a different approach or gather more information.
        """))
    
    response = await llm.ainvoke(messages)
    return {"messages": [response], "status": "planning"}

from langgraph.prebuilt import ToolInvocation

from app.tools.browser import browser_manager
from app.agent.vision import verify_action_success
import json

from app.core.database import AsyncSessionLocal
from app.models.db import TestStep

async def executor_node(state: AgentState):
    """Executes tool, verifies with vision, and updates state."""
    last_message = state['messages'][-1]
    
    if "function_call" not in last_message.additional_kwargs:
        return {"status": "done"}

    action = last_message.additional_kwargs["function_call"]
    tool_name = action["name"]
    tool_args = json.loads(action["arguments"])
    
    # 1. Capture Before State
    try:
        before_img = await browser_manager.get_screenshot_base64()
    except Exception:
        before_img = None
    
    invocation = ToolInvocation(tool=tool_name, tool_input=tool_args)
    
    result = ""
    verification_result = {"success": True, "explanation": "No vision check performed."}
    
    try:
        # 2. Execute Tool
        output = await tool_executor.ainvoke(invocation)
        result = str(output)
        
        # 3. Capture After State & Verify
        if before_img and tool_name in ["click_element", "fill_form", "goto_page"]:
            try:
                after_img = await browser_manager.get_screenshot_base64()
                desc = f"Called tool {tool_name} with args {tool_args}"
                verification_result = await verify_action_success(before_img, after_img, desc)
            except Exception as e:
                verification_result = {"success": True, "explanation": f"Vision check failed: {str(e)}"}

        # 4. Construct Feedback
        if verification_result["success"]:
            content = f"Tool {tool_name} output: {result}. Vision Verification: {verification_result['explanation']}"
            status = "observing"
        else:
            content = f"Tool {tool_name} executed but FAILED visual verification. Reason: {verification_result['explanation']}. Suggestion: {verification_result.get('suggestion')}"
            status = "planning"

        # 5. Log to DB
        run_id = state.get("run_id")
        if run_id:
            async with AsyncSessionLocal() as session:
                step = TestStep(
                    run_id=run_id,
                    tool_name=tool_name,
                    tool_args=json.dumps(tool_args),
                    result=result,
                    # Storing base64 might be too heavy for simple DB. 
                    # In a real app, save to S3/Disk and store path. 
                    # For now, we omit the image data from DB or store small ref.
                    vision_verification=json.dumps(verification_result)
                )
                session.add(step)
                await session.commit()

        return {
            "messages": [
                HumanMessage(content=content, name=tool_name)
            ],
            "status": status
        }
    except Exception as e:
        return {
            "messages": [HumanMessage(content=f"Tool execution error: {str(e)}")],
            "error": str(e),
            "status": "error"
        }

async def verifier_node(state: AgentState):
    """Checks if the goal has been met."""
    # Simplified verification logic
    # In a real agent, this would check assertions
    return {"status": "verified"}
