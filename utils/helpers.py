"""
Schema & utility helpers.
"""

from __future__ import annotations

import pandas as pd


def format_number(n: float) -> str:
    """Format large numbers for display (e.g., 1.2M, 45.3K)."""
    if abs(n) >= 1_000_000_000:
        return f"{n / 1_000_000_000:.1f}B"
    if abs(n) >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if abs(n) >= 1_000:
        return f"{n / 1_000:.1f}K"
    return f"{n:,.2f}"


def detect_date_columns(df: pd.DataFrame) -> list[str]:
    """Try to detect columns that look like dates."""
    date_cols = []
    for col in df.columns:
        if df[col].dtype == "object":
            sample = df[col].dropna().head(20)
            try:
                pd.to_datetime(sample)
                date_cols.append(col)
            except (ValueError, TypeError):
                pass
        elif pd.api.types.is_datetime64_any_dtype(df[col]):
            date_cols.append(col)
    return date_cols


def get_sample_questions(schema: dict) -> list[str]:
    """Generate sample questions based on the schema."""
    questions = []
    tables = list(schema.keys())

    if not tables:
        return ["Upload a file or connect to a database to get started"]

    first_table = tables[0]
    columns = schema[first_table]
    col_names = [c["column"] for c in columns]

    questions.append(f"Show the first 10 rows from {first_table}")
    questions.append(f"How many records are in {first_table}?")

    # Find numeric columns for aggregation questions
    numeric_types = {"int", "float", "double", "decimal", "bigint", "integer", "numeric", "int64", "float64"}
    numeric_cols = [c["column"] for c in columns if any(t in c["type"].lower() for t in numeric_types)]
    text_cols = [c["column"] for c in columns if c["column"] not in numeric_cols]

    if numeric_cols and text_cols:
        questions.append(f"Show total {numeric_cols[0]} by {text_cols[0]} as a bar chart")
        questions.append(f"What are the top 5 {text_cols[0]} by {numeric_cols[0]}?")

    if len(numeric_cols) >= 2:
        questions.append(f"Show the trend of {numeric_cols[0]} over time as a line chart")

    return questions[:5]
