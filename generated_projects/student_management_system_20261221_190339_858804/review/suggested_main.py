import streamlit as st
from database import Database
from student import Student
from typing import List, Dict, Any

st.set_page_config(
    page_title="Student Management System",
    page_icon="🎓",
    layout="wide"
)

@st.cache_resource
def get_db() -> Database:
    return Database()

db: Database = get_db()

st.title("🎓 Student Management System")
st.markdown("Manage student records efficiently with Object-Oriented Python, SQLite, and Streamlit.")

menu: List[str] = ["View Students", "Add Student", "Search Student", "Update Student", "Delete Student"]
choice: str = st.sidebar.selectbox("Navigation", menu)

if choice == "View Students":
    st.subheader("📋 All Registered Students")
    try:
        students = Student.get_all_students(db)
        if students:
            data: List[Dict[str, Any]] = [
                {
                    "ID": s.student_id,
                    "Name": s.name,
                    "Age": s.age,
                    "Email": s.email,
                    "Course": s.course
                }
                for s in students
            ]
            st.dataframe(data, use_container_width=True)
            st.info(f"Total Students: {len(students)}")
        else:
            st.info("No student records found in the database.")
    except Exception as e:
        st.error(f"Error loading students: {e}")

elif choice == "Add Student":
    st.subheader("➕ Register a New Student")
    with st.form("add_student_form"):
        name: str = st.text_input("Full Name")
        age: int = st.number_input("Age", min_value=1, max_value=120, value=20)
        email: str = st.text_input("Email Address")
        course: str = st.text_input("Course / Program")
        submit: bool = st.form_submit_button("Add Student")

        if submit:
            try:
                if not name.strip():
                    raise ValueError("Name cannot be empty.")
                if not email.strip() or "@" not in email:
                    raise ValueError("Please enter a valid email address.")
                if not course.strip():
                    raise ValueError("Course cannot be empty.")
                
                Student.add_student(db, name.strip(), int(age), email.strip(), course.strip())
                st.success(f"Successfully added student: {name}!")
                st.rerun()
            except ValueError as ve:
                st.error(f"Validation Error: {ve}")
            except Exception as e:
                st.error(f"An unexpected error occurred: {e}")

elif choice == "Search Student":
    st.subheader("🔍 Search Student Records")
    search_term: str = st.text_input("Search by Name, Email, or Course")
    if st.button("Search"):
        try:
            if not search_term.strip():
                st.warning("Please enter a search term.")
            else:
                results = Student.search_students(db, search_term.strip())
                if results:
                    st.success(f"Found {len(results)} matching record(s).")
                    data = [
                        {
                            "ID": s.student_id,
                            "Name": s.name,
                            "Age": s.age,
                            "Email": s.email,
                            "Course": s.course
                        }
                        for s in results
                    ]
                    st.dataframe(data, use_container_width=True)
                else:
                    st.warning("No matching students found.")
        except Exception as e:
            st.error(f"Search error: {e}")

elif choice == "Update Student":
    st.subheader("✏️ Update Student Record")
    try:
        students = Student.get_all_students(db)
        if students:
            student_dict = {f"{s.name} (ID: {s.student_id})": s for s in students}
            selected_label = st.selectbox("Select Student to Update", list(student_dict.keys()))
            selected_student = student_dict[selected_label]

            with st.form("update_student_form"):
                new_name = st.text_input("Full Name", value=selected_student.name)
                new_age = st.number_input("Age", min_value=1, max_value=120, value=selected_student.age)
                new_email = st.text_input("Email Address", value=selected_student.email)
                new_course = st.text_input("Course / Program", value=selected_student.course)
                update_submit = st.form_submit_button("Update Student")

                if update_submit:
                    try:
                        if not new_name.strip():
                            raise ValueError("Name cannot be empty.")
                        if not new_email.strip() or "@" not in new_email:
                            raise ValueError("Please enter a valid email address.")
                        if not new_course.strip():
                            raise ValueError("Course cannot be empty.")

                        Student.update_student(
                            db, selected_student.student_id, new_name.strip(), int(new_age), new_email.strip(), new_course.strip()
                        )
                        st.success(f"Successfully updated student ID {selected_student.student_id}!")
                        st.rerun()
                    except ValueError as ve:
                        st.error(f"Validation Error: {ve}")
                    except Exception as e:
                        st.error(f"An error occurred: {e}")
        else:
            st.info("No students available to update.")
    except Exception as e:
        st.error(f"Error loading students: {e}")

elif choice == "Delete Student":
    st.subheader("🗑️ Delete Student Record")
    try:
        students = Student.get_all_students(db)
        if students:
            student_dict = {f"{s.name} (ID: {s.student_id})": s for s in students}
            selected_label = st.selectbox("Select Student to Delete", list(student_dict.keys()))
            selected_student = student_dict[selected_label]

            if st.button("Delete Selected Student", type="primary"):
                try:
                    Student.delete_student(db, selected_student.student_id)
                    st.success(f"Successfully deleted student: {selected_student.name}!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error deleting student: {e}")
        else:
            st.info("No students available to delete.")
    except Exception as e:
        st.error(f"Error loading students: {e}")