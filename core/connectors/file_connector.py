"""
CSV / Excel connector — uses DuckDB to run SQL on flat files.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

from core.connectors.base import BaseConnector


class FileConnector(BaseConnector):
    """Load CSV or Excel files into DuckDB and query them with SQL."""

    name = "file"
    source_type = "file"

    def __init__(self) -> None:
        self._conn: duckdb.DuckDBPyConnection | None = None
        self._tables: dict[str, pd.DataFrame] = {}

    # ── public ───────────────────────────────────────────────────

    def connect(self, **kwargs) -> None:
        """
        Accepts:
            files: list of (filename, file_bytes) tuples
        """
        files: list[tuple[str, bytes]] = kwargs.get("files", [])
        self._conn = duckdb.connect(database=":memory:")

        for filename, file_bytes in files:
            table_name = self._sanitize_table_name(filename)
            df = self._read_file(filename, file_bytes)
            self._tables[table_name] = df
            self._conn.register(table_name, df)

    def disconnect(self) -> None:
        if self._conn:
            self._conn.close()
            self._conn = None
        self._tables.clear()

    def get_schema(self) -> dict[str, list[dict[str, str]]]:
        schema: dict[str, list[dict[str, str]]] = {}
        if not self._conn:
            return schema
        for table_name, df in self._tables.items():
            cols = []
            for col in df.columns:
                dtype = str(df[col].dtype)
                cols.append({"column": col, "type": dtype})
            schema[table_name] = cols
        return schema

    def execute_query(self, sql: str) -> pd.DataFrame:
        if not self._conn:
            raise ConnectionError("No file loaded. Please upload a file first.")
        return self._conn.execute(sql).fetchdf()

    def test_connection(self) -> bool:
        if not self._conn:
            return False
        try:
            self._conn.execute("SELECT 1")
            return True
        except Exception:
            return False

    def add_file(self, filename: str, file_bytes: bytes) -> str:
        """Add a single file to the existing connection. Returns table name."""
        if not self._conn:
            self.connect(files=[(filename, file_bytes)])
            table_name = self._sanitize_table_name(filename)
        else:
            table_name = self._sanitize_table_name(filename)
            df = self._read_file(filename, file_bytes)
            self._tables[table_name] = df
            self._conn.register(table_name, df)
        return table_name

    # ── private ──────────────────────────────────────────────────

    @staticmethod
    def _sanitize_table_name(filename: str) -> str:
        name = Path(filename).stem
        # Keep only alphanumeric and underscores
        clean = "".join(c if c.isalnum() or c == "_" else "_" for c in name)
        # Ensure it doesn't start with a digit
        if clean and clean[0].isdigit():
            clean = "t_" + clean
        return clean.lower()

    @staticmethod
    def _read_file(filename: str, file_bytes: bytes) -> pd.DataFrame:
        ext = Path(filename).suffix.lower()
        # Write to a temp file so pandas can read it
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            tmp.write(file_bytes)
            tmp_path = tmp.name
        try:
            if ext == ".csv":
                return pd.read_csv(tmp_path)
            elif ext in (".xlsx", ".xls"):
                return pd.read_excel(tmp_path)
            else:
                raise ValueError(f"Unsupported file type: {ext}")
        finally:
            os.unlink(tmp_path)
