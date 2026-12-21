import pytest
import os
from datetime import date, timedelta
import database
from models import Book, Transaction

@pytest.fixture(autouse=True)
def setup_test_db():
    database.DB_NAME = "test_library.db"
    if os.path.exists(database.DB_NAME):
        os.remove(database.DB_NAME)
    database.init_db()
    yield
    if os.path.exists(database.DB_NAME):
        os.remove(database.DB_NAME)

def test_add_and_search_book():
    Book.add_book("Test Python", "Guido", "1234567890", 3)
    books = Book.search("Python")
    assert len(books) == 1
    assert books[0]['title'] == "Test Python"
    assert books[0]['available_copies'] == 3

def test_add_invalid_book():
    with pytest.raises(ValueError):
        Book.add_book("", "Author", "111", 2)
    with pytest.raises(ValueError):
        Book.add_book("Title", "Author", "111", 0)

def test_update_book():
    Book.add_book("Old Title", "Author", "9999", 2)
    books = Book.search("Old Title")
    book_id = books[0]['id']
    
    Book.update_book(book_id, "New Title", "Author", "9999", 5)
    updated = Book.search("New Title")
    assert len(updated) == 1
    assert updated[0]['total_copies'] == 5
    assert updated[0]['available_copies'] == 5

def test_delete_book():
    Book.add_book("Temp Book", "Author", "5555", 1)
    books = Book.search("Temp Book")
    book_id = books[0]['id']
    
    Book.delete_book(book_id)
    assert len(Book.search("Temp Book")) == 0

def test_issue_and_return_book():
    Book.add_book("Issue Test", "Author", "7777", 1)
    books = Book.search("Issue Test")
    book_id = books[0]['id']

    today = date.today()
    due = today + timedelta(days=7)
    
    Transaction.issue_book(book_id, "Alice", today, due)
    
    catalog = Book.search("Issue Test")
    assert catalog[0]['available_copies'] == 0

    transactions = Transaction.get_all_transactions()
    assert len(transactions) == 1
    tx_id = transactions[0]['id']

    fine = Transaction.return_book(tx_id, today)
    assert fine == 0.0

    catalog_after = Book.search("Issue Test")
    assert catalog_after[0]['available_copies'] == 1

def test_fine_calculation():
    fine = Transaction.calculate_fine("2023-01-01", "2023-01-05", daily_fine_rate=3.0)
    assert fine == 12.0
    
    fine_no_late = Transaction.calculate_fine("2023-01-05", "2023-01-01", daily_fine_rate=3.0)
    assert fine_no_late == 0.0
