from langchain_core.messages import SystemMessage, HumanMessage
# from langgraph.prebuilt import ToolExecutor
class ToolExecutor:
    def __init__(self, tools):
        self.tools = {tool.name: tool for tool in tools}
    async def ainvoke(self, invocation):
        tool = self.tools.get(invocation.tool)
        if not tool:
            raise ValueError(f"Tool {invocation.tool} not found")
        return await tool.ainvoke(invocation.tool_input)

from app.agent.state import AgentState
from app.core.config import get_settings
from app.tools.navigation import goto_page, click_element, fill_form, scroll
from app.tools.observation import get_dom_snapshot, take_screenshot, get_interactive_elements, capture_screen_base64
from app.tools.wait import wait_for_selector, wait_for_load_state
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
    capture_screen_base64,
    wait_for_selector,
    wait_for_load_state
]
tool_executor = ToolExecutor(tools)

# LLM Setup
llm = GeminiAdapter(
    model_name="models/gemini-2.0-flash",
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

# from langgraph.prebuilt import ToolInvocation
class ToolInvocation:
    def __init__(self, tool, tool_input):
        self.tool = tool
        self.tool_input = tool_input

from app.tools.browser import browser_manager
from app.agent.vision import verify_action_success
import json

from app.core.database import AsyncSessionLocal
from app.models.db import TestStep

import os
import uuid
import datetime

async def executor_node(state: AgentState):
    """Executes tool, verifies with vision, and updates state."""
    last_message = state['messages'][-1]
    
    if not hasattr(last_message, "additional_kwargs") or "function_call" not in last_message.additional_kwargs:
        return {"status": "planning"}

    action = last_message.additional_kwargs["function_call"]
    tool_name = action["name"]
    tool_args = json.loads(action["arguments"])
    
    # 1. Capture Before State
    before_img_path = None
    try:
        before_img_b64 = await browser_manager.get_screenshot_base64()
        # Save to disk
        filename = f"before_{uuid.uuid4().hex}.png"
        path = os.path.join("screenshots", filename)
        with open(path, "wb") as f:
            import base64
            f.write(base64.b64decode(before_img_b64))
        before_img_path = path
    except Exception:
        before_img_b64 = None
    
    invocation = ToolInvocation(tool=tool_name, tool_input=tool_args)
    
    result = ""
    verification_result = {"success": True, "explanation": "No vision check performed."}
    after_img_path = None
    
    try:
        # 2. Execute Tool
        output = await tool_executor.ainvoke(invocation)
        result = str(output)
        
        # 3. Capture After State & Verify
        if before_img_b64 and tool_name in ["click_element", "fill_form", "goto_page"]:
            try:
                after_img_b64 = await browser_manager.get_screenshot_base64()
                # Save to disk
                filename = f"after_{uuid.uuid4().hex}.png"
                path = os.path.join("screenshots", filename)
                with open(path, "wb") as f:
                    f.write(base64.b64decode(after_img_b64))
                after_img_path = path

                desc = f"Called tool {tool_name} with args {tool_args}"
                verification_result = await verify_action_success(before_img_b64, after_img_b64, desc)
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
                    screenshot_before=before_img_path,
                    screenshot_after=after_img_path,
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
    """Checks if the goal has been met using LLM and current page state."""
    messages = state['messages']
    goal = state['goal']
    
    # Get current page snapshot for verification context
    from app.tools.observation import capture_screen_base64
    try:
        current_img_b64 = await browser_manager.get_screenshot_base64()
    except Exception:
        current_img_b64 = None

    prompt = f"""
    You are a QA verifier. The goal was: "{goal}".
    Review the history of actions and the current page state to decide if the goal is completed.
    
    Return a JSON object with:
    - "completed": boolean
    - "explanation": string
    """

    verification_msg = HumanMessage(content=[
        {"type": "text", "text": prompt}
    ])
    if current_img_b64:
        verification_msg.content.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/png;base64,{current_img_b64}"}
        })

    # We use a separate direct call to Gemini for verification to keep it clean
    from app.agent.vision import vision_model
    try:
        # Use simpler content generation for verification
        parts = [prompt]
        if current_img_b64:
            parts.append({"mime_type": "image/png", "data": current_img_b64})
            
        response = await vision_model.generate_content_async(parts)
        text = response.text.strip()
        
        if text.startswith("```json"):
            text = text.replace("```json", "").replace("```", "")
        elif text.startswith("```"):
            text = text.replace("```", "")
        
        res = json.loads(text)
        if res.get("completed"):
            return {
                "messages": [AIMessage(content=f"Goal Achieved: {res.get('explanation')}")],
                "status": "done"
            }
        else:
            return {
                "messages": [HumanMessage(content=f"Goal not yet met: {res.get('explanation')}")],
                "status": "planning"
            }
    except Exception as e:
        return {
            "messages": [HumanMessage(content=f"Verification failed: {str(e)}")],
            "status": "planning"
        }
