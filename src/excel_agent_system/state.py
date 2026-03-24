from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Annotated, Literal, TypedDict

from langchain_core.messages import AnyMessage

from langgraph.graph.message import add_messages


WorkflowStatus = Literal[
    "idle",
    "planning",
    "running",
    "reviewing",
    "completed",
    "failed",
]


@dataclass(slots=True)
class FileArtifact:
    artifact_id: str
    name: str
    path: Path
    mime_type: str = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    source: str = "upload"
    sheet_names: list[str] = field(default_factory=list)
    row_count: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class AgentTask:
    task_id: str
    agent_name: str
    instructions: str
    inputs: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class AgentResult:
    agent_name: str
    summary: str
    status: Literal["pending", "running", "completed", "failed"] = "completed"
    outputs: list[str] = field(default_factory=list)
    data: dict[str, Any] = field(default_factory=dict)
    artifacts: list[FileArtifact] = field(default_factory=list)


@dataclass(slots=True)
class SheetProfile:
    sheet_name: str
    row_count: int
    column_count: int
    headers: list[str] = field(default_factory=list)
    preview_rows: list[dict[str, Any]] = field(default_factory=list)


@dataclass(slots=True)
class WorkbookInsight:
    artifact_id: str
    file_name: str
    file_path: Path
    sheet_count: int
    total_rows: int
    total_columns: int
    sheet_profiles: list[SheetProfile] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass(slots=True)
class FollowUpResult:
    request: str
    workbook_name: str
    sheet_name: str
    generated_code: str
    result_kind: Literal["number", "text", "table", "none", "error"]
    result_value: Any = None
    summary: str = ""
    analysis_log: list[str] = field(default_factory=list)
    error: str | None = None


class ExcelWorkflowState(TypedDict, total=False):
    session_id: str
    user_request: str
    workflow_status: WorkflowStatus
    messages: Annotated[list[AnyMessage], add_messages]
    input_files: list[FileArtifact]
    output_files: list[FileArtifact]
    agent_queue: list[AgentTask]
    agent_results: dict[str, AgentResult]
    shared_data: dict[str, Any]
    workbook_insights: list[WorkbookInsight]
    follow_up_request: str
    follow_up_result: FollowUpResult | None
    analysis_log: list[str]
    notes: list[str]
    errors: list[str]
    active_agent: str
    final_summary: str


def new_workflow_state(session_id: str, user_request: str = "") -> ExcelWorkflowState:
    return {
        "session_id": session_id,
        "user_request": user_request,
        "workflow_status": "idle",
        "messages": [],
        "input_files": [],
        "output_files": [],
        "agent_queue": [],
        "agent_results": {},
        "shared_data": {},
        "workbook_insights": [],
        "follow_up_request": "",
        "follow_up_result": None,
        "analysis_log": [],
        "notes": [],
        "errors": [],
    }
