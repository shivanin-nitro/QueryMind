"""
PostgreSQL / Redshift connector — uses psycopg2.
Works for both vanilla PostgreSQL and Amazon Redshift.
"""

from __future__ import annotations

import pandas as pd

from core.connectors.base import BaseConnector


class PostgresConnector(BaseConnector):
    """Connect to PostgreSQL or Redshift via psycopg2."""

    name = "postgresql"
    source_type = "database"

    def __init__(self, flavor: str = "postgresql") -> None:
        self._conn = None
        self._config: dict = {}
        self.name = flavor  # "postgresql" or "redshift"

    def connect(self, **kwargs) -> None:
        """
        Accepts: host, port (default 5432 / 5439 for redshift),
                 database, user, password
        """
        import psycopg2

        default_port = 5439 if self.name == "redshift" else 5432
        self._config = {
            "host": kwargs.get("host", "localhost"),
            "port": int(kwargs.get("port", default_port)),
            "dbname": kwargs.get("database", "postgres"),
            "user": kwargs.get("user", "postgres"),
            "password": kwargs.get("password", ""),
        }
        self._conn = psycopg2.connect(**self._config)

    def disconnect(self) -> None:
        if self._conn:
            self._conn.close()
            self._conn = None

    def get_schema(self) -> dict[str, list[dict[str, str]]]:
        if not self._conn:
            return {}
        query = """
            SELECT table_name, column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = 'public'
            ORDER BY table_name, ordinal_position
        """
        df = pd.read_sql(query, self._conn)
        schema: dict[str, list[dict[str, str]]] = {}
        for _, row in df.iterrows():
            schema.setdefault(row["table_name"], []).append(
                {"column": row["column_name"], "type": row["data_type"]}
            )
        return schema

    def execute_query(self, sql: str) -> pd.DataFrame:
        if not self._conn:
            raise ConnectionError(f"Not connected to {self.name}.")
        return pd.read_sql(sql, self._conn)

    def test_connection(self) -> bool:
        if not self._conn:
            return False
        try:
            cur = self._conn.cursor()
            cur.execute("SELECT 1")
            cur.close()
            return True
        except Exception:
            return False
