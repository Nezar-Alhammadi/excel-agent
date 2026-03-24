from __future__ import annotations

from ..state import ExcelWorkflowState


def review_outputs(state: ExcelWorkflowState) -> ExcelWorkflowState:
    results = state.get("agent_results", {})
    if not results:
        state["final_summary"] = "No agent work has been run yet."
        state["workflow_status"] = "idle"
        return state

    summaries = [result.summary for result in results.values()]
    state["final_summary"] = "\n".join(f"- {item}" for item in summaries)
    state["workflow_status"] = "completed"
    return state

