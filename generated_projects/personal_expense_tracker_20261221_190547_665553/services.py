from typing import List, Dict, Any, Optional
import pandas as pd
from models import Transaction
from repository import TransactionRepository

class FinanceService:
    def __init__(self, repository: TransactionRepository) -> None:
        self.repo = repository

    def add_transaction(self, type: str, amount: float, category: str, date: str, description: str) -> None:
        tx = Transaction(id=None, type=type, amount=amount, category=category, date=date, description=description)
        self.repo.add_transaction(tx)

    def update_transaction(self, tx_id: int, type: str, amount: float, category: str, date: str, description: str) -> None:
        tx = Transaction(id=tx_id, type=type, amount=amount, category=category, date=date, description=description)
        self.repo.update_transaction(tx_id, tx)

    def delete_transaction(self, tx_id: int) -> None:
        self.repo.delete_transaction(tx_id)

    def get_all_transactions(self) -> List[Transaction]:
        return self.repo.get_all_transactions()

    def get_dataframe(self) -> pd.DataFrame:
        txs = self.get_all_transactions()
        if not txs:
            return pd.DataFrame(columns=["id", "type", "amount", "category", "date", "description"])
        data = [
            {
                "id": t.id,
                "type": t.type,
                "amount": t.amount,
                "category": t.category,
                "date": t.date,
                "description": t.description
            }
            for t in txs
        ]
        df = pd.DataFrame(data)
        df["date"] = pd.to_datetime(df["date"])
        return df

    def calculate_totals(self, df: Optional[pd.DataFrame] = None) -> Dict[str, float]:
        if df is None:
            df = self.get_dataframe()
        
        if df.empty:
            return {"total_income": 0.0, "total_expense": 0.0, "balance": 0.0}

        income_mask = df["type"] == "Income"
        expense_mask = df["type"] == "Expense"

        total_income = float(df.loc[income_mask, "amount"].sum())
        total_expense = float(df.loc[expense_mask, "amount"].sum())
        balance = total_income - total_expense

        return {
            "total_income": total_income,
            "total_expense": total_expense,
            "balance": balance
        }

    def filter_transactions(self, start_date: Optional[str] = None, end_date: Optional[str] = None, category: Optional[str] = None, type_filter: Optional[str] = None) -> pd.DataFrame:
        df = self.get_dataframe()
        if df.empty:
            return df

        if start_date:
            df = df[df["date"] >= pd.to_datetime(start_date)]
        if end_date:
            df = df[df["date"] <= pd.to_datetime(end_date)]
        if category and category != "All":
            df = df[df["category"] == category]
        if type_filter and type_filter != "All":
            df = df[df["type"] == type_filter]
            
        return df

    def get_monthly_report(self, year: int, month: int) -> Dict[str, Any]:
        df = self.get_dataframe()
        if df.empty:
            return {"income": 0.0, "expense": 0.0, "balance": 0.0, "details": df}

        mask = (df["date"].dt.year == year) & (df["date"].dt.month == month)
        monthly_df = df[mask]
        
        totals = self.calculate_totals(monthly_df)
        return {
            "income": totals["total_income"],
            "expense": totals["total_expense"],
            "balance": totals["balance"],
            "details": monthly_df
        }

    def get_yearly_report(self, year: int) -> Dict[str, Any]:
        df = self.get_dataframe()
        if df.empty:
            return {"income": 0.0, "expense": 0.0, "balance": 0.0, "details": df}

        mask = df["date"].dt.year == year
        yearly_df = df[mask]
        
        totals = self.calculate_totals(yearly_df)
        return {
            "income": totals["total_income"],
            "expense": totals["total_expense"],
            "balance": totals["balance"],
            "details": yearly_df
        }
