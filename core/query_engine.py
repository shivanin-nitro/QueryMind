"""
Query Engine — orchestrates the flow:
  user question → LLM → SQL → connector → DataFrame → visualization
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from core.connectors.base import BaseConnector
from core.llm import LLMClient


@dataclass
class QueryResult:
    """Holds everything produced by a single question."""
    question: str = ""
    thinking: str = ""
    sql: str | None = None
    chart_spec: dict[str, Any] = field(default_factory=lambda: {"type": "none"})
    answer_hint: str = ""
    dataframe: pd.DataFrame | None = None
    error: str | None = None
    execution_time_ms: float = 0.0


class QueryEngine:
    """Ties together the LLM, connector, and result packaging."""

    def __init__(self, connector: BaseConnector, llm: LLMClient) -> None:
        self.connector = connector
        self.llm = llm
        self._chat_history: list[dict[str, str]] = []

    def ask(self, question: str) -> QueryResult:
        """Full pipeline: question → SQL → execute → result."""
        result = QueryResult(question=question)

        # Step 1: Get schema
        schema_summary = self.connector.get_schema_summary()
        if not schema_summary:
            result.error = "No schema found. Please connect a data source first."
            return result

        # Determine dialect
        source_type = "duckdb" if self.connector.source_type == "file" else self.connector.name

        # Step 2: Ask LLM to generate SQL
        try:
            llm_response = self.llm.generate_query(
                user_question=question,
                schema_summary=schema_summary,
                source_type=source_type,
                chat_history=self._chat_history,
            )
        except Exception as e:
            result.error = f"LLM error: {e}"
            return result

        result.thinking = llm_response.get("thinking", "")
        result.sql = llm_response.get("sql")
        result.chart_spec = llm_response.get("chart", {"type": "none"})
        result.answer_hint = llm_response.get("answer_hint", "")

        # Update chat history
        self._chat_history.append({"role": "user", "content": question})
        assistant_msg = f"SQL: {result.sql}\nHint: {result.answer_hint}"
        self._chat_history.append({"role": "assistant", "content": assistant_msg})

        return result

    def execute(self, result: QueryResult) -> QueryResult:
        """Execute the SQL in the result and populate the dataframe."""
        if not result.sql:
            result.error = "No SQL query to execute."
            return result

        try:
            start = time.perf_counter()
            result.dataframe = self.connector.execute_query(result.sql)
            result.execution_time_ms = (time.perf_counter() - start) * 1000
        except Exception as e:
            result.error = f"Query execution error: {e}"

        return result

    def ask_and_execute(self, question: str) -> QueryResult:
        """Convenience: ask + execute in one call."""
        result = self.ask(question)
        if result.sql and not result.error:
            result = self.execute(result)
        return result

    def execute_custom_sql(self, sql: str) -> QueryResult:
        """Run user-edited SQL directly."""
        result = QueryResult(question="[Custom SQL]", sql=sql)
        return self.execute(result)

    def clear_history(self) -> None:
        self._chat_history.clear()
