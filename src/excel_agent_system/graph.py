from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from .agents.data_explorer import run_data_exploration
from .agents.planner import plan_tasks
from .agents.reviewer import review_outputs
from .agents.worker import run_next_task
from .state import ExcelWorkflowState


def after_exploration(state: ExcelWorkflowState) -> str:
    if state.get("user_request", "").strip():
        return "planner"
    return "reviewer"


def should_continue(state: ExcelWorkflowState) -> str:
    if state.get("agent_queue"):
        return "worker"
    return "reviewer"


def build_graph():
    graph = StateGraph(ExcelWorkflowState)

    graph.add_node("data_explorer", run_data_exploration)
    graph.add_node("planner", plan_tasks)
    graph.add_node("worker", run_next_task)
    graph.add_node("reviewer", review_outputs)

    graph.add_edge(START, "data_explorer")
    graph.add_conditional_edges("data_explorer", after_exploration, {"planner": "planner", "reviewer": "reviewer"})
    graph.add_conditional_edges("planner", should_continue, {"worker": "worker", "reviewer": "reviewer"})
    graph.add_conditional_edges("worker", should_continue, {"worker": "worker", "reviewer": "reviewer"})
    graph.add_edge("reviewer", END)

    return graph.compile()
