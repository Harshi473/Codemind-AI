import streamlit as st
from datetime import date, timedelta
from database import init_db
from models import Book, Transaction

init_db()

st.set_page_config(page_title="Library Management System", layout="wide")

st.title("📚 Library Management System")

menu = ["Catalog & Search", "Manage Books", "Issue & Return", "Borrowing History"]
choice = st.sidebar.selectbox("Navigation", menu)

if choice == "Catalog & Search":
    st.header("📖 Book Catalog & Search")
    search_query = st.text_input("Search by Title, Author, or ISBN")
    
    if search_query:
        books = Book.search(search_query)
    else:
        books = Book.get_all_books()

    if books:
        st.dataframe(books, use_container_width=True)
    else:
        st.info("No books found.")

elif choice == "Manage Books":
    st.header("🛠️ Manage Books")
    
    tab1, tab2, tab3 = st.tabs(["Add Book", "Update Book", "Delete Book"])
    
    with tab1:
        st.subheader("Add New Book")
        with st.form("add_book_form"):
            title = st.text_input("Title")
            author = st.text_input("Author")
            isbn = st.text_input("ISBN")
            total_copies = st.number_input("Total Copies", min_value=1, step=1)
            submit_add = st.form_submit_button("Add Book")
            
            if submit_add:
                try:
                    Book.add_book(title, author, isbn, int(total_copies))
                    st.success(f"Book '{title}' added successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {e}")

    with tab2:
        st.subheader("Update Existing Book")
        books = Book.get_all_books()
        if books:
            book_options = {f"{b['title']} by {b['author']} (ISBN: {b['isbn']})": b for b in books}
            selected_key = st.selectbox("Select Book to Update", list(book_options.keys()))
            selected_book = book_options[selected_key]
            
            with st.form("update_book_form"):
                up_title = st.text_input("Title", value=selected_book['title'])
                up_author = st.text_input("Author", value=selected_book['author'])
                up_isbn = st.text_input("ISBN", value=selected_book['isbn'])
                up_copies = st.number_input("Total Copies", min_value=1, value=selected_book['total_copies'], step=1)
                submit_update = st.form_submit_button("Update Book")
                
                if submit_update:
                    try:
                        Book.update_book(selected_book['id'], up_title, up_author, up_isbn, int(up_copies))
                        st.success("Book updated successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {e}")
        else:
            st.info("No books available to update.")

    with tab3:
        st.subheader("Delete Book")
        books = Book.get_all_books()
        if books:
            book_options = {f"{b['title']} by {b['author']} (Available: {b['available_copies']}/{b['total_copies']})": b for b in books}
            selected_key = st.selectbox("Select Book to Delete", list(book_options.keys()), key="del_select")
            selected_book = book_options[selected_key]
            
            if st.button("Delete Selected Book"):
                try:
                    Book.delete_book(selected_book['id'])
                    st.success("Book deleted successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {e}")
        else:
            st.info("No books available to delete.")

elif choice == "Issue & Return":
    st.header("🔄 Issue & Return Books")
    
    tab1, tab2 = st.tabs(["Issue Book", "Return Book"])
    
    with tab1:
        st.subheader("Issue Book to Borrower")
        books = Book.get_all_books()
        available_books = [b for b in books if b['available_copies'] > 0]
        
        if available_books:
            book_options = {f"{b['title']} (Available: {b['available_copies']})": b for b in available_books}
            selected_key = st.selectbox("Select Book", list(book_options.keys()))
            selected_book = book_options[selected_key]
            
            borrower_name = st.text_input("Borrower Name")
            issue_date = st.date_input("Issue Date", value=date.today())
            due_date = st.date_input("Due Date", value=date.today() + timedelta(days=14))
            
            if st.button("Issue Book"):
                try:
                    Transaction.issue_book(selected_book['id'], borrower_name, issue_date, due_date)
                    st.success(f"Book successfully issued to {borrower_name}!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {e}")
        else:
            st.info("No books available for issuing.")

    with tab2:
        st.subheader("Return Issued Book")
        transactions = Transaction.get_all_transactions()
        active_transactions = [t for t in transactions if t['return_date'] is None]
        
        if active_transactions:
            tx_options = {f"{t['title']} - Borrower: {t['borrower_name']} (Due: {t['due_date']})": t for t in active_transactions}
            selected_key = st.selectbox("Select Active Transaction", list(tx_options.keys()))
            selected_tx = tx_options[selected_key]
            
            return_date = st.date_input("Return Date", value=date.today())
            
            if st.button("Return Book"):
                try:
                    fine = Transaction.return_book(selected_tx['id'], return_date)
                    if fine > 0:
                        st.warning(f"Book returned late. Calculated fine: ${fine:.2f}")
                    else:
                        st.success("Book returned on time! No fine.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {e}")
        else:
            st.info("No active borrow transactions.")

elif choice == "Borrowing History":
    st.header("📋 Borrowing History & Fines")
    transactions = Transaction.get_all_transactions()
    if transactions:
        st.dataframe(transactions, use_container_width=True)
    else:
        st.info("No transaction history available.")