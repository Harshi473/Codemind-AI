import os
import pytest
from database import DatabaseManager
from models import Transaction
from repository import TransactionRepository

@pytest.fixture
def repo(tmp_path):
    db_file = tmp_path / "repo_test.db"
    db = DatabaseManager(str(db_file))
    yield TransactionRepository(db)
    if db_file.exists():
        os.remove(db_file)

def test_add_and_get_transaction(repo):
    tx = Transaction(id=None, type="Income", amount=1500.0, category="Salary", date="2023-06-01", description="June salary")
    repo.add_transaction(tx)
    
    txs = repo.get_all_transactions()
    assert len(txs) == 1
    assert txs[0].amount == 1500.0
    assert txs[0].category == "Salary"

def test_update_transaction(repo):
    tx = Transaction(id=None, type="Expense", amount=50.0, category="Food", date="2023-06-02", description="Lunch")
    repo.add_transaction(tx)
    
    txs = repo.get_all_transactions()
    tx_id = txs[0].id
    
    updated_tx = Transaction(id=tx_id, type="Expense", amount=60.0, category="Food", date="2023-06-02", description="Big Lunch")
    repo.update_transaction(tx_id, updated_tx)
    
    fetched = repo.get_transaction_by_id(tx_id)
    assert fetched.amount == 60.0
    assert fetched.description == "Big Lunch"

def test_delete_transaction(repo):
    tx = Transaction(id=None, type="Expense", amount=20.0, category="Transport", date="2023-06-03", description="Bus")
    repo.add_transaction(tx)
    
    txs = repo.get_all_transactions()
    tx_id = txs[0].id
    
    repo.delete_transaction(tx_id)
    assert len(repo.get_all_transactions()) == 0
