"""
Connector factory — returns the right connector for a source type.
"""

from __future__ import annotations

from core.connectors.base import BaseConnector
from core.connectors.file_connector import FileConnector
from core.connectors.clickhouse_connector import ClickHouseConnector
from core.connectors.postgres_connector import PostgresConnector
from core.connectors.mysql_connector import MySQLConnector


def get_connector(source_key: str) -> BaseConnector:
    """Return an unconnected connector instance for the given source key."""
    mapping: dict[str, type[BaseConnector]] = {
        "csv": FileConnector,
        "xlsx": FileConnector,
        "clickhouse": ClickHouseConnector,
        "postgresql": PostgresConnector,
        "redshift": lambda: PostgresConnector(flavor="redshift"),  # type: ignore
        "mysql": MySQLConnector,
    }
    factory = mapping.get(source_key)
    if factory is None:
        raise ValueError(f"Unknown data source: {source_key}")
    if callable(factory) and not isinstance(factory, type):
        return factory()
    return factory()
