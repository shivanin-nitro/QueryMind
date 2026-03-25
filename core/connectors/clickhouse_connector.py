"""
ClickHouse connector — direct TCP or HTTP connection.
"""

from __future__ import annotations

import pandas as pd

from core.connectors.base import BaseConnector


class ClickHouseConnector(BaseConnector):
    """Connect to a ClickHouse instance and run queries."""

    name = "clickhouse"
    source_type = "database"

    def __init__(self) -> None:
        self._client = None
        self._config: dict = {}

    def connect(self, **kwargs) -> None:
        """
        Accepts: host, port (default 9000), database,
                 user, password
        """
        from clickhouse_driver import Client

        self._config = {
            "host": kwargs.get("host", "localhost"),
            "port": int(kwargs.get("port", 9000)),
            "database": kwargs.get("database", "default"),
            "user": kwargs.get("user", "default"),
            "password": kwargs.get("password", ""),
        }
        self._client = Client(**self._config)

    def disconnect(self) -> None:
        if self._client:
            self._client.disconnect()
            self._client = None

    def get_schema(self) -> dict[str, list[dict[str, str]]]:
        if not self._client:
            return {}
        rows = self._client.execute(
            "SELECT table, name, type FROM system.columns "
            f"WHERE database = '{self._config['database']}' "
            "ORDER BY table, position"
        )
        schema: dict[str, list[dict[str, str]]] = {}
        for table, col, dtype in rows:
            schema.setdefault(table, []).append(
                {"column": col, "type": dtype}
            )
        return schema

    def execute_query(self, sql: str) -> pd.DataFrame:
        if not self._client:
            raise ConnectionError("Not connected to ClickHouse.")
        result = self._client.execute(sql, with_column_types=True)
        data, columns = result
        col_names = [c[0] for c in columns]
        return pd.DataFrame(data, columns=col_names)

    def test_connection(self) -> bool:
        if not self._client:
            return False
        try:
            self._client.execute("SELECT 1")
            return True
        except Exception:
            return False
