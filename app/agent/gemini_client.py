import google.generativeai as genai
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, AIMessage
from langchain_core.tools import BaseTool
import json
import os
from typing import List, Any

class GeminiAdapter:
    def __init__(self, model_name: str, api_key: str, temperature: float = 0):
        genai.configure(api_key=api_key)
        self.model_name = model_name
        self.temperature = temperature
        self.tools = []
        self._genai_tools = []

    def bind_tools(self, tools: List[BaseTool]):
        """Binds tools to the model."""
        self.tools = tools
        # Convert tools to Gemini function declarations
        # This is complex, but for now we will implement a simplified schema converter
        # or simplified tool binding.
        # Actually, Gemini SDK supports passing functions directly!
        self._genai_tools = [self._convert_tool_to_genai(t) for t in tools]
        return self

    def _convert_tool_to_genai(self, tool: BaseTool):
        """Converts a LangChain tool to a Gemini tool declaration."""
        # google.generativeai supports passing the function object directly
        # if it has type hints and docstrings.
        
        # LangChain @tool decorator creates a StructuredTool.
        # The original function is often in .func or .coroutine
        if hasattr(tool, "coroutine") and tool.coroutine:
            return tool.coroutine
        if hasattr(tool, "func") and tool.func:
            return tool.func
            
        # Fallback: return the tool itself if callable, but this might fail if signature is hidden
        return tool

    async def ainvoke(self, messages: List[BaseMessage]) -> BaseMessage:
        """Invokes the model asynchronously."""
        
        system_instruction = None
        history = []
        last_user_msg = ""
        
        # Simple message parsing
        for m in messages:
            if isinstance(m, SystemMessage):
                system_instruction = m.content
            elif isinstance(m, HumanMessage):
                # Check for image content
                if isinstance(m.content, list):
                    parts = []
                    for part in m.content:
                        if part.get("type") == "text":
                            parts.append(part["text"])
                        elif part.get("type") == "image_url":
                            # Gemini handles base64? 
                            # Need to convert data:image/png;base64,XYZ -> dict
                            url = part["image_url"]["url"]
                            if "base64," in url:
                                b64_data = url.split("base64,")[1]
                                parts.append({"mime_type": "image/png", "data": b64_data})
                    history.append({"role": "user", "parts": parts})
                    last_user_msg = parts # pass list to send_message
                else:
                    history.append({"role": "user", "parts": [m.content]})
                    last_user_msg = m.content
            elif isinstance(m, AIMessage):
                # Handle function calls in history if needed
                if "function_call" in m.additional_kwargs:
                     # Reconstruct function call for history... complex.
                     # For now, skip or assume linear flow.
                     pass 
                else:
                    history.append({"role": "model", "parts": [m.content]})
        
        # Remove the last message from history if it's the one we are answering
        if history and history[-1]["role"] == "user":
            history.pop()

        model = genai.GenerativeModel(
            model_name=self.model_name,
            system_instruction=system_instruction,
            tools=self._genai_tools if self._genai_tools else None
        )

        chat = model.start_chat(history=history)
        
        # send_message_async accepts list of parts
        response = await chat.send_message_async(last_user_msg)
        
        # Check for function call
        if response.parts:
            part = response.parts[0]
            if hasattr(part, "function_call") and part.function_call:
                fc = part.function_call
                args = {}
                for k, v in fc.args.items():
                    args[k] = v
                
                return AIMessage(
                    content="",
                    additional_kwargs={
                        "function_call": {
                            "name": fc.name,
                            "arguments": json.dumps(args)
                        }
                    }
                )
            if hasattr(part, "text") and part.text:
                return AIMessage(content=part.text)
        
        return AIMessage(content="")
