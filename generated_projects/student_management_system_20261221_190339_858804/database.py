import sqlite3
import os
from typing import List, Tuple, Any, Optional

class Database:
    def __init__(self, db_name: str = "students.db") -> None:
        self.db_name = db_name
        self.create_table()

    def get_connection(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_name)

    def create_table(self) -> None:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS students (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        age INTEGER NOT NULL,
                        email TEXT UNIQUE NOT NULL,
                        course TEXT NOT NULL
                    )
                    """
                )
                conn.commit()
        except sqlite3.Error as e:
            raise RuntimeError(f"Database error during table creation: {e}")

    def execute_query(self, query: str, params: Tuple[Any, ...] = ()) -> None:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                conn.commit()
        except sqlite3.Error as e:
            raise RuntimeError(f"Database execution error: {e}")

    def fetch_all(self, query: str, params: Tuple[Any, ...] = ()) -> List[Tuple[Any, ...]]:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                return cursor.fetchall()
        except sqlite3.Error as e:
            raise RuntimeError(f"Database fetch error: {e}")
