"""
Base connector interface — all data-source connectors inherit from this.
"""

from abc import ABC, abstractmethod
from typing import Any

import pandas as pd


class BaseConnector(ABC):
    """Abstract base class for all data-source connectors."""

    name: str = "base"
    source_type: str = "unknown"  # "file" or "database"

    @abstractmethod
    def connect(self, **kwargs) -> None:
        """Establish a connection (or load a file)."""

    @abstractmethod
    def disconnect(self) -> None:
        """Close any open connections."""

    @abstractmethod
    def get_schema(self) -> dict[str, list[dict[str, str]]]:
        """
        Return schema as:
        {
            "table_name": [
                {"column": "col1", "type": "VARCHAR"},
                ...
            ]
        }
        """

    @abstractmethod
    def execute_query(self, sql: str) -> pd.DataFrame:
        """Execute a SQL query and return a DataFrame."""

    @abstractmethod
    def test_connection(self) -> bool:
        """Return True if the connection is alive."""

    def get_schema_summary(self) -> str:
        """Return a human-readable schema summary for LLM context."""
        schema = self.get_schema()
        lines = []
        for table, columns in schema.items():
            col_defs = ", ".join(
                f'{c["column"]} ({c["type"]})'for c in columns
            )
            lines.append(f"Table: {table}\n  Columns: {col_defs}")
        return "\n\n".join(lines)
