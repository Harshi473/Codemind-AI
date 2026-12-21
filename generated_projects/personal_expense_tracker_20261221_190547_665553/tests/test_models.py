import pytest
from models import Transaction

def test_valid_transaction():
    tx = Transaction(id=1, type="Income", amount=500.0, category="Salary", date="2023-05-01", description="Test")
    tx.validate()  # Should not raise

def test_invalid_type():
    tx = Transaction(id=1, type="Invalid", amount=500.0, category="Salary", date="2023-05-01", description="Test")
    with pytest.raises(ValueError, match="Transaction type must be 'Income' or 'Expense'."):
        tx.validate()

def test_invalid_amount():
    tx = Transaction(id=1, type="Expense", amount=-10.0, category="Food", date="2023-05-01", description="Test")
    with pytest.raises(ValueError, match="Amount must be greater than zero."):
        tx.validate()

def test_empty_category():
    tx = Transaction(id=1, type="Expense", amount=50.0, category="   ", date="2023-05-01", description="Test")
    with pytest.raises(ValueError, match="Category cannot be empty."):
        tx.validate()

def test_invalid_date():
    tx = Transaction(id=1, type="Expense", amount=50.0, category="Food", date="01-05-2023", description="Test")
    with pytest.raises(ValueError, match="Date must be in YYYY-MM-DD format."):
        tx.validate()
