from pathlib import Path

import pandas as pd

from excel_agent_system.agents.follow_up import run_follow_up_request
from excel_agent_system.agents.data_explorer import run_data_exploration
from excel_agent_system.graph import build_graph
from excel_agent_system.state import FileArtifact, SheetProfile, WorkbookInsight, new_workflow_state


def test_workflow_state_defaults():
    state = new_workflow_state("session-123")
    assert state["session_id"] == "session-123"
    assert state["workflow_status"] == "idle"
    assert state["agent_queue"] == []
    assert state["input_files"] == []


def test_graph_compiles():
    graph = build_graph()
    assert graph is not None


def test_data_exploration_profiles_workbook(tmp_path: Path):
    workbook_path = tmp_path / "sample.xlsx"
    frame = pd.DataFrame(
        {
            "Name": ["Amina", "Omar", "Sara"],
            "Amount": [10, 20, 30],
        }
    )
    frame.to_excel(workbook_path, index=False)

    state = new_workflow_state("session-456")
    state["input_files"] = [
        FileArtifact(
            artifact_id="file-1",
            name="sample.xlsx",
            path=workbook_path,
        )
    ]

    result = run_data_exploration(state)
    insights = result["workbook_insights"]

    assert len(insights) == 1
    assert insights[0].sheet_count == 1
    assert insights[0].sheet_profiles[0].row_count == 3
    assert insights[0].sheet_profiles[0].column_count == 2
    assert insights[0].sheet_profiles[0].headers == ["Name", "Amount"]


def test_follow_up_request_can_count_rows(tmp_path: Path):
    workbook_path = tmp_path / "follow_up.xlsx"
    frame = pd.DataFrame(
        {
            "Name": ["Amina", "Omar", "Sara"],
            "Amount": [10, 20, 30],
        }
    )
    frame.to_excel(workbook_path, index=False)

    insight = WorkbookInsight(
        artifact_id="file-2",
        file_name="follow_up.xlsx",
        file_path=workbook_path,
        sheet_count=1,
        total_rows=3,
        total_columns=2,
        sheet_profiles=[
            SheetProfile(
                sheet_name="Sheet1",
                row_count=3,
                column_count=2,
                headers=["Name", "Amount"],
                preview_rows=frame.head().to_dict(orient="records"),
            )
        ],
        notes=[],
    )

    result = run_follow_up_request(insight, "count rows in the workbook")

    assert result.result_kind == "number"
    assert result.result_value == 3


def test_follow_up_request_can_sum_filtered_profit(tmp_path: Path):
    workbook_path = tmp_path / "finance.xlsx"
    frame = pd.DataFrame(
        {
            "Country": ["Canada", "Canada", "USA"],
            "Segment": ["Government", "Government", "Government"],
            "Profit": [12, 8, 99],
        }
    )
    frame.to_excel(workbook_path, index=False)

    insight = WorkbookInsight(
        artifact_id="file-3",
        file_name="finance.xlsx",
        file_path=workbook_path,
        sheet_count=1,
        total_rows=3,
        total_columns=3,
        sheet_profiles=[
            SheetProfile(
                sheet_name="Sheet1",
                row_count=3,
                column_count=3,
                headers=["Country", "Segment", "Profit"],
                preview_rows=frame.head().to_dict(orient="records"),
            )
        ],
        notes=[],
    )

    result = run_follow_up_request(insight, "What is the total profit for the government sector in Canada?")

    assert result.result_kind == "number"
    assert result.result_value == 20
