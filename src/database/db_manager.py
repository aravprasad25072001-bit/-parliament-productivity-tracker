"""Database manager for Parliament Productivity Tracker."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Optional

import pandas as pd


class DatabaseManager:
    """SQLite database manager with WAL mode and foreign key enforcement."""

    _VALID_TABLES = frozenset({
        'parties', 'states', 'lok_sabha_terms', 'sessions', 'members',
        'bills', 'questions', 'disruptions', 'attendance',
    })

    def __init__(self, db_path: str = 'data/parliament.db'):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(str(self.db_path))
        conn.execute('PRAGMA journal_mode = WAL')
        conn.execute('PRAGMA foreign_keys = ON')
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self):
        schema_path = Path(__file__).parent / 'schema.sql'
        with open(schema_path) as f:
            schema_sql = f.read()
        with self.get_connection() as conn:
            conn.executescript(schema_sql)

    def execute(self, sql: str, params: tuple = ()) -> list:
        """Execute SQL and return fetched rows (list of sqlite3.Row)."""
        with self.get_connection() as conn:
            cursor = conn.execute(sql, params)
            return cursor.fetchall()

    def executemany(self, sql: str, params_list: list) -> None:
        with self.get_connection() as conn:
            conn.executemany(sql, params_list)

    def query_df(self, sql: str, params: tuple = ()) -> pd.DataFrame:
        with self.get_connection() as conn:
            return pd.read_sql_query(sql, conn, params=params)

    def insert_dataframe(self, df: pd.DataFrame, table: str, if_exists: str = 'append') -> int:
        if table not in self._VALID_TABLES:
            raise ValueError(f"Invalid table name: {table}")
        with self.get_connection() as conn:
            return df.to_sql(table, conn, if_exists=if_exists, index=False)

    def get_row_count(self, table: str) -> int:
        if table not in self._VALID_TABLES:
            raise ValueError(f"Invalid table name: {table}")
        with self.get_connection() as conn:
            cursor = conn.execute(f'SELECT COUNT(*) FROM {table}')
            return cursor.fetchone()[0]

    def get_all_counts(self) -> dict:
        return {table: self.get_row_count(table) for table in sorted(self._VALID_TABLES)}

    def reset_database(self):
        with self.get_connection() as conn:
            tables = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
            conn.execute('PRAGMA foreign_keys = OFF')
            for table in tables:
                conn.execute(f'DROP TABLE IF EXISTS {table[0]}')
            conn.execute('PRAGMA foreign_keys = ON')
        self.init_schema()

    def table_exists(self, table: str) -> bool:
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name=?",
                (table,)
            )
            return cursor.fetchone()[0] > 0
