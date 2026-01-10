from langgraph.graph import StateGraph, END
from app.agent.state import AgentState
from app.agent.nodes import planner_node, executor_node, verifier_node

# Define Graph
workflow = StateGraph(AgentState)

# Add Nodes
workflow.add_node("planner", planner_node)
workflow.add_node("executor", executor_node)
workflow.add_node("verifier", verifier_node)

# Set Entry Point
workflow.set_entry_point("planner")

# Define Edges
def should_continue(state: AgentState):
    """Conditional logic to determine next step."""
    if state.get("status") == "done":
        return END
    return "executor"

def after_execution(state: AgentState):
    """Route to verifier after execution."""
    if state.get("status") == "error":
        return "planner"
    return "verifier"

def after_verification(state: AgentState):
    """Decide if we are done or need more planning."""
    if state.get("status") == "done":
        return END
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
    {
        "verifier": "verifier",
        "planner": "planner"
    }
)

workflow.add_conditional_edges(
    "verifier",
    after_verification,
    {
        "planner": "planner",
        END: END
    }
)

# Compile
app_graph = workflow.compile()
