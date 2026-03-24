from __future__ import annotations

from ..state import AgentResult, ExcelWorkflowState


def run_next_task(state: ExcelWorkflowState) -> ExcelWorkflowState:
    queue = state.get("agent_queue", [])
    results = state.get("agent_results", {})

    if not queue:
        state["workflow_status"] = "reviewing"
        return state

    task = queue.pop(0)
    summary = (
        f"{task.agent_name} completed a scaffold run for task {task.task_id}. "
        "This node will later call real model/tool logic."
    )
    results[task.task_id] = AgentResult(
        agent_name=task.agent_name,
        summary=summary,
        data={"instructions": task.instructions, "inputs": task.inputs},
    )

    state["agent_queue"] = queue
    state["agent_results"] = results
    state["active_agent"] = task.agent_name
    state["workflow_status"] = "running"
    return state

