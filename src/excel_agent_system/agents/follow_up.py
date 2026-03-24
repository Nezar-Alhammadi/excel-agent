from __future__ import annotations

import ast
import os
from typing import Any, Callable

import pandas as pd
import numpy as np
from langchain_openai import ChatOpenAI

from ..state import FollowUpResult, WorkbookInsight


SAFE_BUILTINS = {
    "abs": abs,
    "all": all,
    "any": any,
    "bool": bool,
    "dict": dict,
    "enumerate": enumerate,
    "float": float,
    "int": int,
    "len": len,
    "list": list,
    "max": max,
    "min": min,
    "range": range,
    "round": round,
    "set": set,
    "sorted": sorted,
    "str": str,
    "sum": sum,
    "tuple": tuple,
    "zip": zip,
}

MEASURE_SYNONYMS = {
    "profit": ["profit"],
    "revenue": ["revenue", "sales"],
    "sales": ["sales", "revenue"],
    "cost": ["cost", "expense", "expenses"],
    "quantity": ["quantity", "units", "unit"],
    "amount": ["amount", "value"],
}


def _strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("python"):
            cleaned = cleaned[len("python") :].lstrip()
    return cleaned.strip()


def _select_sheet_name(insight: WorkbookInsight, request: str) -> str:
    request_lower = request.lower()
    for profile in insight.sheet_profiles:
        if profile.sheet_name.lower() in request_lower:
            return profile.sheet_name
    return insight.sheet_profiles[0].sheet_name if insight.sheet_profiles else ""


def _pick_measure_column(request: str, df: pd.DataFrame) -> str | None:
    request_lower = request.lower()

    for column in df.columns:
        column_lower = str(column).lower()
        if any(term in column_lower for term in ("profit", "revenue", "sales", "cost", "expense", "amount", "value")):
            if any(term in request_lower for term in column_lower.split()):
                return str(column)

    for canonical, synonyms in MEASURE_SYNONYMS.items():
        if canonical in request_lower or any(term in request_lower for term in synonyms):
            for column in df.columns:
                column_lower = str(column).lower()
                if any(term in column_lower for term in synonyms):
                    return str(column)

    numeric_columns = [
        str(column)
        for column in df.columns
        if pd.api.types.is_numeric_dtype(df[column])
    ]
    if len(numeric_columns) == 1 and any(term in request_lower for term in ("total", "sum", "average", "mean", "how much", "what is")):
        return numeric_columns[0]

    return None


def _build_filter_clauses(request: str, df: pd.DataFrame) -> list[str]:
    request_lower = request.lower()
    clauses: list[str] = []

    for column in df.columns:
        series = df[column]
        if not (pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series)):
            continue

        values = (
            series.dropna()
            .astype(str)
            .map(str.strip)
            .unique()
        )
        for value in values[:200]:
            value_lower = value.lower()
            if len(value_lower) < 3:
                continue
            if value_lower in request_lower:
                clauses.append(f"(df[{column!r}].astype(str).str.contains({value!r}, case=False, na=False))")
                break

    return clauses


def _fallback_generate_code(request: str, df: pd.DataFrame) -> str:
    text = request.lower()

    if "count" in text and "row" in text:
        return "result = len(df)"

    if ("column" in text or "headers" in text) and ("list" in text or "show" in text or "display" in text):
        return "result = list(df.columns)"

    measure_column = _pick_measure_column(request, df)
    filter_clauses = _build_filter_clauses(request, df)

    if measure_column and any(term in text for term in ("total", "sum", "how much", "what is", "amount", "profit", "revenue", "sales")):
        if filter_clauses:
            condition = " & ".join(filter_clauses)
            return f"result = df.loc[{condition}, {measure_column!r}].sum()"
        return f"result = df[{measure_column!r}].sum()"

    if measure_column and any(term in text for term in ("average", "mean", "avg")):
        if filter_clauses:
            condition = " & ".join(filter_clauses)
            return f"result = df.loc[{condition}, {measure_column!r}].mean()"
        return f"result = df[{measure_column!r}].mean()"

    if "sort" in text and measure_column:
        ascending = "descending" not in text and "desc" not in text
        if filter_clauses:
            condition = " & ".join(filter_clauses)
            return f"result = df.loc[{condition}].sort_values(by={measure_column!r}, ascending={str(ascending)})"
        return f"result = df.sort_values(by={measure_column!r}, ascending={str(ascending)})"

    if filter_clauses:
        condition = " & ".join(filter_clauses)
        return f"result = df.loc[{condition}]"

    return "result = df"


def _generate_code(request: str, df: pd.DataFrame, workbook_name: str, sheet_name: str) -> tuple[str, str]:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return _fallback_generate_code(request, df), "fallback rules"

    model_name = os.getenv("FOLLOW_UP_MODEL", "gpt-4.1-mini")
    model = ChatOpenAI(model=model_name, temperature=0)
    prompt = f"""
You are generating Python code for pandas.

Rules:
- Return only executable Python code, no markdown.
- Use the DataFrame variable named `df`.
- Assign the final answer to a variable named `result`.
- Do not import modules.
- Keep the code as short and direct as possible.

Workbook: {workbook_name}
Sheet: {sheet_name}
Columns: {list(df.columns)}
Rows: {len(df)}
User request: {request}
"""
    response = model.invoke(prompt)
    return _strip_code_fences(response.content), model_name


def _validate_code(code: str) -> None:
    tree = ast.parse(code)
    forbidden = (
        ast.Import,
        ast.ImportFrom,
        ast.Global,
        ast.Nonlocal,
        ast.Lambda,
        ast.FunctionDef,
        ast.AsyncFunctionDef,
        ast.ClassDef,
        ast.Try,
        ast.With,
        ast.AsyncWith,
    )
    for node in ast.walk(tree):
        if isinstance(node, forbidden):
            raise ValueError(f"Generated code contains a forbidden construct: {type(node).__name__}")


def _execute_code(code: str, df: pd.DataFrame) -> Any:
    _validate_code(code)
    safe_globals = {"__builtins__": SAFE_BUILTINS, "pd": pd}
    safe_locals = {"df": df.copy(), "result": None}
    exec(compile(code, "<follow_up_agent>", "exec"), safe_globals, safe_locals)
    if "result" not in safe_locals:
        raise ValueError("Generated code did not assign a `result` value.")
    return safe_locals["result"]


def _normalize_result(value: Any) -> tuple[str, Any, str]:
    if isinstance(value, pd.DataFrame):
        return "table", value.reset_index(drop=True), f"Returned a table with {len(value)} rows and {len(value.columns)} columns."
    if isinstance(value, pd.Series):
        frame = value.to_frame(name=value.name or "value").reset_index(drop=True)
        return "table", frame, f"Returned a series with {len(value)} values."
    if value is None:
        return "none", None, "The request completed but did not produce a return value."
    if isinstance(value, np.generic):
        return "number", value.item(), f"Returned the scalar value {value.item()!r}."
    if isinstance(value, (int, float, bool)):
        return "number", value, f"Returned the scalar value {value!r}."
    return "text", str(value), f"Returned text output: {value!r}."


def run_follow_up_request(
    insight: WorkbookInsight,
    request: str,
    *,
    on_step: Callable[[str], None] | None = None,
) -> FollowUpResult:
    steps: list[str] = []

    def log(message: str) -> None:
        steps.append(message)
        if on_step is not None:
            on_step(message)

    log("Analyzing the instruction and selecting the target sheet.")
    sheet_name = _select_sheet_name(insight, request)
    if not sheet_name:
        raise ValueError("The workbook does not contain any readable sheets.")

    log(f"Loading sheet '{sheet_name}' into pandas.")
    dataframe = pd.read_excel(insight.file_path, sheet_name=sheet_name)

    log("Generating pandas code from the request.")
    generated_code, code_source = _generate_code(request, dataframe, insight.file_name, sheet_name)

    log(f"Validating generated code from {code_source}.")
    executed_value = _execute_code(generated_code, dataframe)

    log("Formatting the execution result for display.")
    result_kind, normalized_value, summary = _normalize_result(executed_value)

    return FollowUpResult(
        request=request,
        workbook_name=insight.file_name,
        sheet_name=sheet_name,
        generated_code=generated_code,
        result_kind=result_kind,
        result_value=normalized_value,
        summary=summary,
        analysis_log=steps,
    )
