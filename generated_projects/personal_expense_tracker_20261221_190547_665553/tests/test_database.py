import os
import pytest
from database import DatabaseManager

@pytest.fixture
def temp_db(tmp_path):
    db_file = tmp_path / "test.db"
    manager = DatabaseManager(str(db_file))
    yield manager
    if db_file.exists():
        os.remove(db_file)

def test_database_initialization(temp_db):
    conn = temp_db.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='transactions';")
    table = cursor.fetchone()
    conn.close()
    assert table is not None

def test_execute_and_fetch(temp_db):
    temp_db.execute_query(
        "INSERT INTO transactions (type, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
        ("Income", 1000.0, "Salary", "2023-01-01", "Test")
    )
    rows = temp_db.fetch_all("SELECT * FROM transactions")
    assert len(rows) == 1
    assert rows[0]["amount"] == 1000.0
    assert rows[0]["category"] == "Salary"
