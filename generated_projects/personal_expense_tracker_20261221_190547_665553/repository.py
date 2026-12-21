from typing import List, Optional
from database import DatabaseManager
from models import Transaction

class TransactionRepository:
    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db = db_manager

    def add_transaction(self, tx: Transaction) -> None:
        tx.validate()
        query = """
            INSERT INTO transactions (type, amount, category, date, description)
            VALUES (?, ?, ?, ?, ?)
        """
        self.db.execute_query(query, (tx.type, tx.amount, tx.category, tx.date, tx.description))

    def update_transaction(self, tx_id: int, tx: Transaction) -> None:
        tx.validate()
        query = """
            UPDATE transactions
            SET type = ?, amount = ?, category = ?, date = ?, description = ?
            WHERE id = ?
        """
        self.db.execute_query(query, (tx.type, tx.amount, tx.category, tx.date, tx.description, tx_id))

    def delete_transaction(self, tx_id: int) -> None:
        query = "DELETE FROM transactions WHERE id = ?"
        self.db.execute_query(query, (tx_id,))

    def get_all_transactions(self) -> List[Transaction]:
        query = "SELECT id, type, amount, category, date, description FROM transactions ORDER BY date DESC, id DESC"
        rows = self.db.fetch_all(query)
        return [
            Transaction(
                id=row["id"],
                type=row["type"],
                amount=row["amount"],
                category=row["category"],
                date=row["date"],
                description=row["description"]
            )
            for row in rows
        ]

    def get_transaction_by_id(self, tx_id: int) -> Optional[Transaction]:
        query = "SELECT id, type, amount, category, date, description FROM transactions WHERE id = ?"
        row = self.db.fetch_one(query, (tx_id,))
        if row:
            return Transaction(
                id=row["id"],
                type=row["type"],
                amount=row["amount"],
                category=row["category"],
                date=row["date"],
                description=row["description"]
            )
        return None
