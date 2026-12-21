import streamlit as st
from datetime import date
import pandas as pd

from database import DatabaseManager
from repository import TransactionRepository
from services import FinanceService
from components.charts import ChartComponent

# Initialize services
@st.cache_resource
def get_service() -> FinanceService:
    db = DatabaseManager()
    repo = TransactionRepository(db)
    return FinanceService(repo)

service = get_service()

st.set_page_config(page_title="Personal Expense Tracker", page_icon="💰", layout="wide")

st.title("💰 Personal Expense Tracker")

# Sidebar Navigation
st.sidebar.header("Navigation")
menu = st.sidebar.radio("Go to", ["Dashboard", "Transactions", "Reports & Analytics"])

INCOME_CATEGORIES = ["Salary", "Freelance", "Investments", "Gifts", "Other Income"]
EXPENSE_CATEGORIES = ["Food", "Rent", "Utilities", "Transport", "Entertainment", "Healthcare", "Shopping", "Other Expense"]

if menu == "Dashboard":
    st.header("Financial Dashboard")
    
    df = service.get_dataframe()
    totals = service.calculate_totals(df)
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Income", f"${totals['total_income']:,.2f}")
    col2.metric("Total Expenses", f"${totals['total_expense']:,.2f}")
    balance_color = "normal" if totals['balance'] >= 0 else "inverse"
    col3.metric("Net Balance", f"${totals['balance']:,.2f}", delta_color=balance_color)
    
    st.markdown("---")
    
    st.subheader("Quick Add Transaction")
    with st.form("quick_add_form"):
        q_type = st.selectbox("Type", ["Expense", "Income"])
        q_amount = st.number_input("Amount", min_value=0.01, step=1.0)
        
        # Dynamically set category options based on type to ensure consistency
        current_categories = EXPENSE_CATEGORIES if q_type == "Expense" else INCOME_CATEGORIES
        q_category = st.selectbox("Category", current_categories)
        
        q_date = st.date_input("Date", value=date.today())
        q_desc = st.text_input("Description")
        
        submitted = st.form_submit_button("Add Transaction")
        if submitted:
            # Input validation
            if q_amount <= 0:
                st.error("Amount must be greater than zero.")
            elif not q_category:
                st.error("Please select a valid category.")
            else:
                try:
                    service.add_transaction(
                        type=q_type,
                        amount=float(q_amount),
                        category=q_category,
                        date=q_date.strftime("%Y-%m-%d"),
                        description=q_desc
                    )
                    st.success("Transaction added successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error adding transaction: {e}")

elif menu == "Transactions":
    st.header("Manage Transactions")
    
    # Filters
    st.subheader("Filter Transactions")
    f_col1, f_col2, f_col3, f_col4 = st.columns(4)
    with f_col1:
        f_type = st.selectbox("Type Filter", ["All", "Income", "Expense"])
    with f_col2:
        all_cats = ["All"] + list(set(INCOME_CATEGORIES + EXPENSE_CATEGORIES))
        f_cat = st.selectbox("Category Filter", all_cats)
    with f_col3:
        f_start = st.date_input("Start Date", value=date(date.today().year, 1, 1))
    with f_col4:
        f_end = st.date_input("End Date", value=date.today())
        
    filtered_df = service.filter_transactions(
        start_date=f_start.strftime("%Y-%m-%d") if f_start else None,
        end_date=f_end.strftime("%Y-%m-%d") if f_end else None,
        category=f_cat,
        type_filter=f_type
    )

    st.dataframe(filtered_df, use_container_width=True)
    
    st.markdown("---")
    st.subheader("Edit or Delete Transaction")
    all_txs = service.get_all_transactions()
    if all_txs:
        tx_options = {f"{t.id}: {t.date} - {t.type} - ${t.amount} ({t.category})": t for t in all_txs}
        selected_label = st.selectbox("Select Transaction", list(tx_options.keys()))
        selected_tx = tx_options[selected_label]
        
        with st.form("edit_delete_form"):
            e_type = st.selectbox("Type", ["Income", "Expense"], index=0 if selected_tx.type == "Income" else 1)
            e_amount = st.number_input("Amount", value=float(selected_tx.amount), min_value=0.01)
            cat_list = INCOME_CATEGORIES if e_type == "Income" else EXPENSE_CATEGORIES
            default_cat_idx = cat_list.index(selected_tx.category) if selected_tx.category in cat_list else 0
            e_category = st.selectbox("Category", cat_list, index=default_cat_idx)
            e_date = st.date_input("Date", value=pd.to_datetime(selected_tx.date).date())
            e_desc = st.text_input("Description", value=selected_tx.description)
            
            col_update, col_delete = st.columns(2)
            with col_update:
                update_btn = st.form_submit_button("Update Transaction")
            with col_delete:
                delete_btn = st.form_submit_button("Delete Transaction")
                
            if update_btn:
                if e_amount <= 0:
                    st.error("Amount must be greater than zero.")
                elif not e_category:
                    st.error("Please select a valid category.")
                else:
                    try:
                        service.update_transaction(
                            tx_id=selected_tx.id,
                            type=e_type,
                            amount=e_amount,
                            category=e_category,
                            date=e_date.strftime("%Y-%m-%d"),
                            description=e_desc
                        )
                        st.success("Transaction updated successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error updating transaction: {e}")
                    
            if delete_btn:
                try:
                    service.delete_transaction(selected_tx.id)
                    st.success("Transaction deleted successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error deleting transaction: {e}")
    else:
        st.info("No transactions available to edit or delete.")

elif menu == "Reports & Analytics":
    st.header("Financial Reports & Analytics")
    
    tab1, tab2 = st.tabs(["Periodic Reports", "Visual Charts"])
    
    with tab1:
        report_type = st.radio("Report Type", ["Monthly", "Yearly"])
        if report_type == "Monthly":
            r_year = st.number_input("Year", value=date.today().year, step=1)
            r_month = st.selectbox("Month", list(range(1, 13)), index=date.today().month - 1)
            report = service.get_monthly_report(int(r_year), int(r_month))
        else:
            r_year = st.number_input("Year", value=date.today().year, step=1, key="yearly_input")
            report = service.get_yearly_report(int(r_year))
            
        st.markdown(f"### Summary")
        col1, col2, col3 = st.columns(3)
        col1.metric("Income", f"${report['income']:,.2f}")
        col2.metric("Expense", f"${report['expense']:,.2f}")
        col3.metric("Balance", f"${report['balance']:,.2f}")
        
        st.markdown(f"### Details")
        st.dataframe(report["details"], use_container_width=True)
        
    with tab2:
        df = service.get_dataframe()
        ChartComponent.render_spending_by_category(df)
        st.markdown("---")
        ChartComponent.render_monthly_trend(df)