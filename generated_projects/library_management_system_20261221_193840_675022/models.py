from datetime import datetime, date
from database import get_db_connection

class Book:
    def __init__(self, book_id, title, author, isbn, total_copies, available_copies):
        self.book_id = book_id
        self.title = title
        self.author = author
        self.isbn = isbn
        self.total_copies = total_copies
        self.available_copies = available_copies

    @staticmethod
    def add_book(title, author, isbn, total_copies):
        if not title or not author or not isbn:
            raise ValueError("Title, author, and ISBN cannot be empty.")
        if total_copies < 1:
            raise ValueError("Total copies must be at least 1.")
        
        with get_db_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "INSERT INTO books (title, author, isbn, total_copies, available_copies) VALUES (?, ?, ?, ?, ?)",
                    (title, author, isbn, total_copies, total_copies)
                )
                conn.commit()
            except sqlite3.IntegrityError:
                raise ValueError(f"Book with ISBN {isbn} already exists.")

    @staticmethod
    def update_book(book_id, title, author, isbn, total_copies):
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT total_copies, available_copies FROM books WHERE id = ?", (book_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("Book not found.")
            
            old_total, available = row['total_copies'], row['available_copies']
            diff = total_copies - old_total
            new_available = available + diff
            
            if new_available < 0:
                raise ValueError("Total copies cannot be less than currently issued copies.")

            cursor.execute(
                "UPDATE books SET title = ?, author = ?, isbn = ?, total_copies = ?, available_copies = ? WHERE id = ?",
                (title, author, isbn, total_copies, new_available, book_id)
            )
            conn.commit()

    @staticmethod
    def delete_book(book_id):
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT available_copies, total_copies FROM books WHERE id = ?", (book_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("Book not found.")
            if row['available_copies'] != row['total_copies']:
                raise ValueError("Cannot delete book while copies are currently issued.")
            
            cursor.execute("DELETE FROM books WHERE id = ?", (book_id,))
            conn.commit()

    @staticmethod
    def search(query):
        with get_db_connection() as conn:
            cursor = conn.cursor()
            q = f"%{query}%"
            cursor.execute(
                "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? OR isbn LIKE ?",
                (q, q, q)
            )
            return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def get_all_books():
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM books")
            return [dict(row) for row in cursor.fetchall()]


class Transaction:
    @staticmethod
    def issue_book(book_id, borrower_name, issue_date, due_date):
        if not borrower_name.strip():
            raise ValueError("Borrower name cannot be empty.")
        
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT available_copies FROM books WHERE id = ?", (book_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("Book not found.")
            if row['available_copies'] <= 0:
                raise ValueError("No available copies to issue.")

            cursor.execute(
                "UPDATE books SET available_copies = available_copies - 1 WHERE id = ?",
                (book_id,)
            )
            cursor.execute(
                "INSERT INTO transactions (book_id, borrower_name, issue_date, due_date) VALUES (?, ?, ?, ?)",
                (book_id, borrower_name, issue_date.isoformat(), due_date.isoformat())
            )
            conn.commit()

    @staticmethod
    def calculate_fine(due_date_str, return_date_str, daily_fine_rate=2.0):
        due_date = datetime.strptime(due_date_str, "%Y-%m-%d").date()
        return_date = datetime.strptime(return_date_str, "%Y-%m-%d").date()
        if return_date > due_date:
            delta = return_date - due_date
            return delta.days * daily_fine_rate
        return 0.0

    @staticmethod
    def return_book(transaction_id, return_date):
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM transactions WHERE id = ? AND return_date IS NULL", (transaction_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("Active transaction not found.")

            book_id = row['book_id']
            due_date_str = row['due_date']
            return_date_str = return_date.isoformat()
            
            fine = Transaction.calculate_fine(due_date_str, return_date_str)

            cursor.execute(
                "UPDATE transactions SET return_date = ?, fine = ? WHERE id = ?",
                (return_date_str, fine, transaction_id)
            )
            cursor.execute(
                "UPDATE books SET available_copies = available_copies + 1 WHERE id = ?",
                (book_id,)
            )
            conn.commit()
            return fine

    @staticmethod
    def get_all_transactions():
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT t.id, b.title, t.borrower_name, t.issue_date, t.due_date, t.return_date, t.fine 
                FROM transactions t 
                JOIN books b ON t.book_id = b.id
                """
            )
            return [dict(row) for row in cursor.fetchall()]
