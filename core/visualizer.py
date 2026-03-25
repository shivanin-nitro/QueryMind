"""
Visualization engine — creates Plotly charts from query results.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

import config


def create_chart(
    df: pd.DataFrame,
    chart_spec: dict[str, Any],
) -> go.Figure | None:
    """
    Build a Plotly figure from a DataFrame and the LLM's chart specification.
    Returns None if chart_spec type is "none" or data is empty.
    """
    chart_type = chart_spec.get("type", "none").lower()
    if chart_type == "none" or df is None or df.empty:
        return None

    x = chart_spec.get("x")
    y = chart_spec.get("y")
    title = chart_spec.get("title", "")
    color = chart_spec.get("color")

    # Validate columns exist
    if x and x not in df.columns:
        x = df.columns[0] if len(df.columns) > 0 else None
    if y and y not in df.columns:
        y = df.columns[1] if len(df.columns) > 1 else df.columns[0]
    if color and color not in df.columns:
        color = None

    # Auto-detect x/y if not specified
    if not x and len(df.columns) >= 1:
        x = df.columns[0]
    if not y and len(df.columns) >= 2:
        y = df.columns[1]

    if not x or not y:
        return None

    palette = config.CHART_COLORS

    builders = {
        "bar": _build_bar,
        "line": _build_line,
        "pie": _build_pie,
        "scatter": _build_scatter,
        "area": _build_area,
        "heatmap": _build_heatmap,
    }

    builder = builders.get(chart_type, _build_bar)
    fig = builder(df, x, y, color, title, palette)

    # Apply clean theme
    fig.update_layout(
        template="plotly_white",
        title=dict(text=title, font=dict(size=18, color="#1e293b")),
        font=dict(family="Inter, system-ui, sans-serif", size=13, color="#475569"),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=40, r=40, t=60, b=40),
        legend=dict(
            orientation="h", yanchor="bottom", y=-0.2,
            xanchor="center", x=0.5,
        ),
        hoverlabel=dict(
            bgcolor="white", font_size=13,
            font_family="Inter, system-ui, sans-serif",
        ),
    )

    return fig


# ─── Chart builders ──────────────────────────────────────────────

def _build_bar(df, x, y, color, title, palette):
    return px.bar(
        df, x=x, y=y, color=color, title=title,
        color_discrete_sequence=palette,
        text_auto=".2s",
    )


def _build_line(df, x, y, color, title, palette):
    fig = px.line(
        df, x=x, y=y, color=color, title=title,
        color_discrete_sequence=palette,
        markers=True,
    )
    fig.update_traces(line=dict(width=2.5))
    return fig


def _build_pie(df, x, y, color, title, palette):
    return px.pie(
        df, names=x, values=y, title=title,
        color_discrete_sequence=palette,
        hole=0.4,
    )


def _build_scatter(df, x, y, color, title, palette):
    return px.scatter(
        df, x=x, y=y, color=color, title=title,
        color_discrete_sequence=palette,
        opacity=0.7,
    )


def _build_area(df, x, y, color, title, palette):
    return px.area(
        df, x=x, y=y, color=color, title=title,
        color_discrete_sequence=palette,
    )


def _build_heatmap(df, x, y, color, title, palette):
    pivot = df.pivot_table(index=y, columns=x, aggfunc="size", fill_value=0)
    fig = px.imshow(pivot, title=title, color_continuous_scale="Viridis", aspect="auto")
    return fig


# ─── Quick stats for the sidebar ────────────────────────────────

def compute_quick_stats(df: pd.DataFrame) -> dict[str, Any]:
    """Return summary statistics for display."""
    if df is None or df.empty:
        return {}
    stats = {
        "rows": len(df),
        "columns": len(df.columns),
    }
    # Add numeric summaries
    numeric_cols = df.select_dtypes(include="number").columns
    if len(numeric_cols) > 0:
        stats["numeric_summary"] = {}
        for col in numeric_cols[:5]:  # Limit to 5
            stats["numeric_summary"][col] = {
                "min": float(df[col].min()),
                "max": float(df[col].max()),
                "mean": round(float(df[col].mean()), 2),
            }
    return stats
