import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

class ChartComponent:
    @staticmethod
    def render_spending_by_category(df: pd.DataFrame) -> None:
        st.subheader("Expenses by Category")
        if df.empty:
            st.info("No data available for charts.")
            return

        expense_df = df[df["type"] == "Expense"]
        if expense_df.empty:
            st.info("No expense records found.")
            return

        category_sums = expense_df.groupby("category")["amount"].sum()
        
        fig, ax = plt.subplots(figsize=(6, 4))
        category_sums.plot(kind="pie", autopct="%1.1f%%", ax=ax, startangle=90, cmap="Set3")
        ax.set_ylabel("")
        st.pyplot(fig)
        plt.close(fig)

    @staticmethod
    def render_monthly_trend(df: pd.DataFrame) -> None:
        st.subheader("Monthly Income vs Expense Trend")
        if df.empty:
            st.info("No data available for trend analysis.")
            return

        df["year_month"] = df["date"].dt.to_period("M").astype(str)
        trend = df.groupby(["year_month", "type"])["amount"].sum().unstack(fill_value=0)

        fig, ax = plt.subplots(figsize=(8, 4))
        trend.plot(kind="bar", ax=ax, color=["#2ecc71", "#e74c3c"])
        ax.set_xlabel("Month")
        ax.set_ylabel("Amount")
        plt.xticks(rotation=45)
        st.pyplot(fig)
        plt.close(fig)
