import os
import pytest
from database import DatabaseManager
from repository import TransactionRepository
from services import FinanceService

@pytest.fixture
def service(tmp_path):
    db_file = tmp_path / "service_test.db"
    db = DatabaseManager(str(db_file))
    repo = TransactionRepository(db)
    yield FinanceService(repo)
    if db_file.exists():
        os.remove(db_file)

def test_calculate_totals(service):
    service.add_transaction("Income", 2000.0, "Salary", "2023-07-01", "Job")
    service.add_transaction("Expense", 500.0, "Rent", "2023-07-02", "Apartment")
    
    totals = service.calculate_totals()
    assert totals["total_income"] == 2000.0
    assert totals["total_expense"] == 500.0
    assert totals["balance"] == 1500.0

def test_filter_transactions(service):
    service.add_transaction("Income", 1000.0, "Freelance", "2023-01-10", "Project")
    service.add_transaction("Expense", 100.0, "Food", "2023-06-15", "Groceries")
    
    filtered_cat = service.filter_transactions(category="Food")
    assert len(filtered_cat) == 1
    assert filtered_cat.iloc[0]["category"] == "Food"

    filtered_type = service.filter_transactions(type_filter="Income")
    assert len(filtered_type) == 1
    assert filtered_type.iloc[0]["type"] == "Income"

def test_monthly_and_yearly_reports(service):
    service.add_transaction("Income", 3000.0, "Salary", "2023-05-10", "Salary")
    service.add_transaction("Expense", 200.0, "Utilities", "2023-05-15", "Power")
    
    m_report = service.get_monthly_report(2023, 5)
    assert m_report["income"] == 3000.0
    assert m_report["expense"] == 200.0
    assert m_report["balance"] == 2800.0
    
    y_report = service.get_yearly_report(2023)
    assert y_report["income"] == 3000.0
    assert y_report["expense"] == 200.0
