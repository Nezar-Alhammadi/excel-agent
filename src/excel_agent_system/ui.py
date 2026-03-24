from __future__ import annotations

import pandas as pd
import streamlit as st

from .config import AppConfig, ensure_directories
from .agents.follow_up import run_follow_up_request
from .file_store import persist_upload
from .graph import build_graph
from .state import FollowUpResult, WorkbookInsight, new_workflow_state


def _uploaded_fingerprint(uploaded_files) -> tuple[tuple[str, int], ...]:
    return tuple((uploaded.name, int(uploaded.size or 0)) for uploaded in uploaded_files)


def _full_sheet_frame(workbook_path, sheet_name: str):
    import pandas as pd

    return pd.read_excel(workbook_path, sheet_name=sheet_name)


def _format_headers(headers: list[str]) -> str:
    if not headers:
        return "No headers detected."
    return ", ".join(headers)


def _render_insight(insight: WorkbookInsight) -> None:
    primary_sheet = insight.sheet_profiles[0] if insight.sheet_profiles else None

    st.markdown(
        f"""
        <div class="card">
            <div class="section-label">Data Exploration Agent</div>
            <h3 style="margin: 0.25rem 0 0.4rem;">{insight.file_name}</h3>
            <p class="muted" style="margin: 0;">The workbook was recognized and profiled automatically on upload.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    metric_cols = st.columns(3)
    metric_cols[0].metric("Sheets", insight.sheet_count)
    metric_cols[1].metric("Rows", primary_sheet.row_count if primary_sheet else insight.total_rows)
    metric_cols[2].metric("Columns", primary_sheet.column_count if primary_sheet else insight.total_columns)

    if insight.sheet_profiles:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.subheader("Sheet Details")
        for profile in insight.sheet_profiles:
            with st.expander(f"{profile.sheet_name}  |  {profile.row_count} rows  |  {profile.column_count} columns", expanded=profile == primary_sheet):
                st.write(_format_headers(profile.headers))
                frame = _full_sheet_frame(insight.file_path, profile.sheet_name)
                if not frame.empty:
                    st.dataframe(frame, use_container_width=True, hide_index=True)
                else:
                    st.info("No data rows were available for this sheet.")
        st.markdown("</div>", unsafe_allow_html=True)


def _render_follow_up_result(result: FollowUpResult) -> None:
    st.markdown(
        f"""
        <div class="card">
            <div class="section-label">Follow-up Result</div>
            <h3 style="margin: 0.25rem 0 0.4rem;">{result.workbook_name} / {result.sheet_name}</h3>
            <p class="muted" style="margin: 0;">{result.summary}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if result.result_kind == "table" and isinstance(result.result_value, pd.DataFrame):
        st.dataframe(result.result_value, use_container_width=True, hide_index=True)
    elif result.result_kind == "number":
        st.metric("Result", result.result_value)
    elif result.result_kind == "text":
        st.write(result.result_value)
    elif result.result_kind == "none":
        st.info(result.summary)
    else:
        st.write(result.result_value)

    with st.expander("Generated Pandas Code", expanded=False):
        st.code(result.generated_code, language="python")

    if result.analysis_log:
        with st.expander("Analysis Log", expanded=False):
            for step in result.analysis_log:
                st.write(f"- {step}")


def run_dashboard() -> None:
    config = AppConfig.from_env()
    ensure_directories(config)
    graph = build_graph()

    st.set_page_config(page_title=config.project_name, layout="wide")
    st.markdown(
        """
        <style>
        .block-container { padding-top: 1.75rem; padding-bottom: 2rem; }
        .hero {
            padding: 1.5rem 1.75rem;
            border-radius: 1.25rem;
            background: linear-gradient(135deg, #0f172a 0%, #1d4ed8 54%, #38bdf8 100%);
            color: white;
            margin-bottom: 1.25rem;
            box-shadow: 0 18px 50px rgba(15, 23, 42, 0.18);
        }
        .card {
            padding: 1rem 1.1rem;
            border-radius: 1rem;
            border: 1px solid rgba(148,163,184,0.25);
            background: rgba(15, 23, 42, 0.03);
            margin-bottom: 1rem;
        }
        .section-label {
            color: #2563eb;
            font-size: 0.8rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            font-weight: 700;
        }
        .muted {
            color: #475569;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="hero">
            <h1 style="margin: 0;">{config.project_name}</h1>
            <p style="margin: 0.5rem 0 0; max-width: 62ch;">
                Upload a workbook and the Data Exploration Agent will immediately profile it,
                surface the structure, and show the full Excel table in a clean layout.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    session_id = st.session_state.get("session_id", "session-001")
    st.session_state.setdefault("session_id", session_id)
    st.session_state.setdefault("workflow_state", new_workflow_state(session_id))
    st.session_state.setdefault("latest_insights", [])
    st.session_state.setdefault("last_uploaded_fingerprint", None)
    st.session_state.setdefault("latest_workflow_result", None)
    st.session_state.setdefault("latest_follow_up_result", None)
    st.session_state.setdefault("selected_workbook", 0)

    left, right = st.columns([1.05, 0.95], gap="large")

    with left:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="section-label">Upload</div>', unsafe_allow_html=True)
        st.subheader("Excel File Intake")
        uploaded_files = st.file_uploader(
            "Upload one or more Excel files",
            type=["xlsx", "xlsm", "xls"],
            accept_multiple_files=True,
            help="The file is analyzed as soon as it is uploaded.",
        )
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="section-label">Live Status</div>', unsafe_allow_html=True)
        st.subheader("Current Session")
        st.write("The dashboard is ready to inspect workbook structure immediately after upload.")
        st.caption("The exploration step runs automatically; follow-up instructions are analyzed and executed on demand.")
        if st.session_state.get("latest_follow_up_result"):
            follow_up_result = st.session_state.latest_follow_up_result
            st.markdown("**Latest follow-up**")
            st.write(follow_up_result.summary)
            if follow_up_result.analysis_log:
                for step in follow_up_result.analysis_log:
                    st.write(f"- {step}")
        st.markdown("</div>", unsafe_allow_html=True)

    if uploaded_files:
        fingerprint = _uploaded_fingerprint(uploaded_files)
        if fingerprint != st.session_state.last_uploaded_fingerprint:
            state = new_workflow_state(session_id)
            for uploaded in uploaded_files:
                artifact = persist_upload(uploaded, config.uploads_dir)
                state["input_files"].append(artifact)

            result = graph.invoke(state)
            st.session_state.latest_workflow_result = result
            st.session_state.latest_insights = result.get("workbook_insights", [])
            st.session_state.last_uploaded_fingerprint = fingerprint

        if st.session_state.latest_insights:
            for insight in st.session_state.latest_insights:
                _render_insight(insight)
        else:
            st.info("Upload a workbook to generate an automatic data exploration summary.")
    else:
        st.info("Upload an Excel file to begin. The Data Exploration Agent will profile it immediately.")

    if st.session_state.latest_insights:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="section-label">Follow-up Instruction</div>', unsafe_allow_html=True)
        st.subheader("Run a Pandas Request")
        workbook_options = [insight.file_name for insight in st.session_state.latest_insights]
        selected_label = st.selectbox(
            "Active workbook",
            options=list(range(len(workbook_options))),
            format_func=lambda index: workbook_options[index],
            index=min(st.session_state.selected_workbook, len(workbook_options) - 1),
        )
        st.session_state.selected_workbook = selected_label
        follow_up_request = st.text_area(
            "Follow-up instruction",
            placeholder="Example: filter rows where Amount > 100 and show only Name and Amount.",
            height=120,
        )
        run_follow_up = st.button("Run follow-up instruction", type="primary", use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

        if run_follow_up:
            if not follow_up_request.strip():
                st.warning("Please enter a follow-up instruction first.")
            else:
                selected_insight = st.session_state.latest_insights[selected_label]
                status = st.status("Analyzing follow-up instruction...", expanded=True)

                def report(step: str) -> None:
                    status.write(step)

                try:
                    follow_up_result = run_follow_up_request(
                        selected_insight,
                        follow_up_request.strip(),
                        on_step=report,
                    )
                    st.session_state.latest_follow_up_result = follow_up_result
                    status.update(label="Follow-up completed", state="complete")
                except Exception as exc:  # pragma: no cover - surfaced in UI
                    st.session_state.latest_follow_up_result = None
                    status.write(f"Execution failed: {exc}")
                    status.update(label="Follow-up failed", state="error")
                    st.error(f"Could not complete the follow-up instruction: {exc}")

        latest_follow_up_result = st.session_state.get("latest_follow_up_result")
        if latest_follow_up_result:
            _render_follow_up_result(latest_follow_up_result)

    latest_result = st.session_state.get("latest_workflow_result")
    if latest_result and latest_result.get("final_summary"):
        with st.expander("Workflow Output", expanded=False):
            st.write(latest_result["final_summary"])


if __name__ == "__main__":
    run_dashboard()
