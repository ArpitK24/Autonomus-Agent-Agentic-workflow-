from langgraph.graph import StateGraph, END
from app.agent.state import AgentState
from app.agent.nodes import planner_node, executor_node

# Define Graph
workflow = StateGraph(AgentState)

# Add Nodes
workflow.add_node("planner", planner_node)
workflow.add_node("executor", executor_node)

# Set Entry Point
workflow.set_entry_point("planner")

# Define Edges
def should_continue(state: AgentState):
    """Conditional logic to determine next step."""
    if state.get("status") == "done":
        return END
    return "executor"

def after_execution(state: AgentState):
    """Return to planner after execution to observe new state."""
    if state.get("status") == "error":
        # Could route to a specific error handler here
        return "planner"
    return "planner"

workflow.add_conditional_edges(
    "planner",
    should_continue,
    {
        "executor": "executor",
        END: END
    }
)

workflow.add_conditional_edges(
    "executor",
    after_execution,
    {"planner": "planner"}
)

# Compile
app_graph = workflow.compile()
