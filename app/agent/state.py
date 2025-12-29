from typing import TypedDict, Annotated, List, Union
from langchain_core.messages import BaseMessage
import operator

class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], operator.add]
    url: str
    goal: str
    current_step: str
    status: str
    run_id: int
    error: Union[str, None]
