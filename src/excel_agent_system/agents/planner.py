from __future__ import annotations

from uuid import uuid4

from ..state import AgentTask, ExcelWorkflowState


def plan_tasks(state: ExcelWorkflowState) -> ExcelWorkflowState:
    request = state.get("user_request", "").strip()
    input_files = state.get("input_files", [])

    tasks: list[AgentTask] = []
    if input_files:
        tasks.append(
            AgentTask(
                task_id=str(uuid4()),
                agent_name="file_inspector",
                instructions="Inspect workbook structure, sheets, and data quality.",
                inputs={"file_count": len(input_files)},
            )
        )

    if request:
        tasks.append(
            AgentTask(
                task_id=str(uuid4()),
                agent_name="task_planner",
                instructions=f"Break down the request into safe Excel actions: {request}",
                inputs={"user_request": request},
            )
        )

    if not tasks:
        state["notes"] = state.get("notes", []) + ["No files or user request supplied yet."]

    state["agent_queue"] = tasks
    state["workflow_status"] = "planning" if tasks else "idle"
    return state

