"""
MySQL connector — uses mysql-connector-python.
"""

from __future__ import annotations

import pandas as pd

from core.connectors.base import BaseConnector


class MySQLConnector(BaseConnector):
    """Connect to a MySQL instance."""

    name = "mysql"
    source_type = "database"

    def __init__(self) -> None:
        self._conn = None
        self._config: dict = {}

    def connect(self, **kwargs) -> None:
        """
        Accepts: host, port (default 3306), database,
                 user, password
        """
        import mysql.connector

        self._config = {
            "host": kwargs.get("host", "localhost"),
            "port": int(kwargs.get("port", 3306)),
            "database": kwargs.get("database", ""),
            "user": kwargs.get("user", "root"),
            "password": kwargs.get("password", ""),
        }
        self._conn = mysql.connector.connect(**self._config)

    def disconnect(self) -> None:
        if self._conn:
            self._conn.close()
            self._conn = None

    def get_schema(self) -> dict[str, list[dict[str, str]]]:
        if not self._conn:
            return {}
        query = """
            SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = %s
            ORDER BY TABLE_NAME, ORDINAL_POSITION
        """
        df = pd.read_sql(query, self._conn, params=[self._config["database"]])
        schema: dict[str, list[dict[str, str]]] = {}
        for _, row in df.iterrows():
            schema.setdefault(row["TABLE_NAME"], []).append(
                {"column": row["COLUMN_NAME"], "type": row["DATA_TYPE"]}
            )
        return schema

    def execute_query(self, sql: str) -> pd.DataFrame:
        if not self._conn:
            raise ConnectionError("Not connected to MySQL.")
        return pd.read_sql(sql, self._conn)

    def test_connection(self) -> bool:
        if not self._conn:
            return False
        try:
            cur = self._conn.cursor()
            cur.execute("SELECT 1")
            cur.fetchone()
            cur.close()
            return True
        except Exception:
            return False
