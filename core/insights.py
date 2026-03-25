"""
AI Insights — uses Groq/LLM to generate smart insights from query results.
Also handles data enrichment (adding categories, bands, segments).
"""

from __future__ import annotations

import json
import re
from typing import Any

import pandas as pd
import requests

import config


# ─── Insight Generation ──────────────────────────────────────────

INSIGHT_PROMPT = """You are a senior data analyst. Analyze this query result and provide actionable insights.

QUERY: {question}
SQL: {sql}

DATA SUMMARY:
- Rows: {rows}, Columns: {cols}
- Columns: {columns}

TOP ROWS (sample):
{sample_data}

NUMERIC STATS:
{numeric_stats}

Respond in this JSON format (no markdown fences):
{{
  "headline": "One-line key finding",
  "insights": [
    "Insight 1 — specific, data-backed observation",
    "Insight 2 — trend or pattern noticed",
    "Insight 3 — actionable recommendation"
  ],
  "suggested_questions": [
    "Follow-up question 1",
    "Follow-up question 2"
  ]
}}
"""


def generate_insights(
    df: pd.DataFrame,
    question: str,
    sql: str,
    api_key: str,
    model: str = config.GROQ_MODEL,
) -> dict[str, Any]:
    """Generate AI insights from query results."""
    if df is None or df.empty:
        return {}

    # Build context
    numeric_stats = ""
    num_cols = df.select_dtypes(include="number")
    if not num_cols.empty:
        numeric_stats = num_cols.describe().round(2).to_string()

    sample = df.head(10).to_string(index=False, max_colwidth=40)

    prompt = INSIGHT_PROMPT.format(
        question=question,
        sql=sql or "N/A",
        rows=len(df),
        cols=len(df.columns),
        columns=", ".join(df.columns.tolist()),
        sample_data=sample,
        numeric_stats=numeric_stats or "No numeric columns",
    )

    try:
        resp = requests.post(
            f"{config.GROQ_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
                "response_format": {"type": "json_object"},
            },
            timeout=30,
        )
        resp.raise_for_status()
        raw = resp.json()["choices"][0]["message"]["content"]
        return _parse_json(raw)
    except Exception as e:
        return {"headline": f"Could not generate insights: {e}", "insights": [], "suggested_questions": []}


# ─── Data Enrichment ─────────────────────────────────────────────

ENRICH_PROMPT = """You are a data engineer. The user wants to modify/enrich their dataset.

USER REQUEST: {request}

CURRENT SCHEMA:
{schema}

SAMPLE DATA (first 5 rows):
{sample}

Generate a Python pandas transformation to apply. Return ONLY valid JSON:
{{
  "description": "What this transformation does",
  "code": "Python code using the variable `df` (the DataFrame). Must assign result back to `df`. Use only pandas/numpy. No imports needed - they are already available.",
  "new_columns": ["list of new column names added"]
}}

RULES:
- The code must be a single block that transforms `df` in place or reassigns it.
- Use vectorized pandas operations, avoid loops when possible.
- For category assignment, use keyword-based mapping on product names.
- For pack bands, create 3 bands per category based on unit distribution (Small/Medium/Large).
- For price bands, create 3 bands per category based on price distribution (Economy/Mid-Range/Premium).
- For price segments, create 3 segments per category based on price (Value/Standard/Super Premium).
- Distribute revenue proportionally across bands/segments.
- Be precise and use real column names from the schema.
"""


def enrich_data(
    df: pd.DataFrame,
    user_request: str,
    api_key: str,
    model: str = config.GROQ_MODEL,
) -> tuple[pd.DataFrame, str, str | None]:
    """
    Use AI to generate and apply a transformation to the DataFrame.
    Returns: (transformed_df, description, error_or_None)
    """
    schema_lines = []
    for col in df.columns:
        dtype = str(df[col].dtype)
        sample_vals = df[col].dropna().head(3).tolist()
        schema_lines.append(f"  {col} ({dtype}): e.g. {sample_vals}")
    schema = "\n".join(schema_lines)

    sample = df.head(5).to_string(index=False, max_colwidth=50)

    prompt = ENRICH_PROMPT.format(
        request=user_request, schema=schema, sample=sample,
    )

    try:
        resp = requests.post(
            f"{config.GROQ_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1,
                "response_format": {"type": "json_object"},
            },
            timeout=60,
        )
        resp.raise_for_status()
        raw = resp.json()["choices"][0]["message"]["content"]
        parsed = _parse_json(raw)

        code = parsed.get("code", "")
        description = parsed.get("description", "Transformation applied")

        if not code:
            return df, "No transformation generated", "Empty code returned"

        # Execute the transformation safely
        import numpy as np
        local_vars = {"df": df.copy(), "pd": pd, "np": np}
        exec(code, {"__builtins__": {}}, local_vars)
        result_df = local_vars["df"]

        return result_df, description, None

    except Exception as e:
        return df, "", str(e)


# ─── Helpers ─────────────────────────────────────────────────────

def _parse_json(raw: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?\s*", "", raw.strip())
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", cleaned)
        if match:
            return json.loads(match.group())
        return {}
