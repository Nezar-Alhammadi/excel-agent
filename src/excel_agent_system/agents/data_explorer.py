from __future__ import annotations

import pandas as pd

from ..state import AgentResult, ExcelWorkflowState, FileArtifact, SheetProfile, WorkbookInsight


def _safe_preview(frame: pd.DataFrame, max_rows: int = 5) -> list[dict[str, object]]:
    return frame.head(max_rows).fillna("").to_dict(orient="records")


def explore_workbook(artifact: FileArtifact) -> WorkbookInsight:
    workbook = pd.ExcelFile(artifact.path)
    sheet_profiles: list[SheetProfile] = []

    total_rows = 0

    for sheet_name in workbook.sheet_names:
        frame = pd.read_excel(artifact.path, sheet_name=sheet_name)
        row_count = int(frame.shape[0])
        column_count = int(frame.shape[1])
        total_rows += row_count

        sheet_profiles.append(
            SheetProfile(
                sheet_name=sheet_name,
                row_count=row_count,
                column_count=column_count,
                headers=[str(column) for column in frame.columns.tolist()],
                preview_rows=_safe_preview(frame),
            )
        )

    notes: list[str] = []
    if not sheet_profiles:
        notes.append("The workbook does not contain any readable sheets.")
    else:
        notes.append(f"Detected {len(sheet_profiles)} sheet(s) in the workbook.")

    return WorkbookInsight(
        artifact_id=artifact.artifact_id,
        file_name=artifact.name,
        file_path=artifact.path,
        sheet_count=len(sheet_profiles),
        total_rows=total_rows,
        total_columns=sheet_profiles[0].column_count if sheet_profiles else 0,
        sheet_profiles=sheet_profiles,
        notes=notes,
    )


def run_data_exploration(state: ExcelWorkflowState) -> ExcelWorkflowState:
    input_files = state.get("input_files", [])
    insights: list[WorkbookInsight] = []
    results = state.get("agent_results", {})

    if not input_files:
        state["notes"] = state.get("notes", []) + ["No Excel file was uploaded yet."]
        state["workflow_status"] = "idle"
        return state

    for artifact in input_files:
        insight = explore_workbook(artifact)
        insights.append(insight)

        primary_profile = insight.sheet_profiles[0] if insight.sheet_profiles else None
        results[artifact.artifact_id] = AgentResult(
            agent_name="data_explorer",
            summary=f"Explored {artifact.name} and prepared workbook intelligence.",
            data={
                "file_name": artifact.name,
                "sheet_count": insight.sheet_count,
                "total_rows": insight.total_rows,
                "total_columns": insight.total_columns,
                "primary_sheet": primary_profile.sheet_name if primary_profile else None,
                "headers": primary_profile.headers if primary_profile else [],
                "preview_rows": primary_profile.preview_rows if primary_profile else [],
                "sheet_profiles": [
                    {
                        "sheet_name": profile.sheet_name,
                        "row_count": profile.row_count,
                        "column_count": profile.column_count,
                        "headers": profile.headers,
                        "preview_rows": profile.preview_rows,
                    }
                    for profile in insight.sheet_profiles
                ],
                "notes": insight.notes,
            },
        )

    state["workbook_insights"] = insights
    state["agent_results"] = results
    state["shared_data"] = {
        **state.get("shared_data", {}),
        "workbook_insights": [
            {
                "artifact_id": item.artifact_id,
                "file_name": item.file_name,
                "file_path": str(item.file_path),
                "sheet_count": item.sheet_count,
                "total_rows": item.total_rows,
                "total_columns": item.total_columns,
                "sheet_profiles": [
                    {
                        "sheet_name": profile.sheet_name,
                        "row_count": profile.row_count,
                        "column_count": profile.column_count,
                        "headers": profile.headers,
                        "preview_rows": profile.preview_rows,
                    }
                    for profile in item.sheet_profiles
                ],
                "notes": item.notes,
            }
            for item in insights
        ],
    }
    state["workflow_status"] = "running"
    state["active_agent"] = "data_explorer"
    return state
