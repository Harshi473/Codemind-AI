import os
import pytest
from database import Database
from student import Student

@pytest.fixture
def test_db():
    db_path = "test_students.db"
    if os.path.exists(db_path):
        os.remove(db_path)
    db = Database(db_name=db_path)
    yield db
    if os.path.exists(db_path):
        os.remove(db_path)

def test_add_and_get_student(test_db):
    Student.add_student(test_db, "Alice Smith", 22, "alice@example.com", "Computer Science")
    students = Student.get_all_students(test_db)
    assert len(students) == 1
    assert students[0].name == "Alice Smith"
    assert students[0].age == 22
    assert students[0].email == "alice@example.com"
    assert students[0].course == "Computer Science"

def test_validation_errors(test_db):
    with pytest.raises(ValueError):
        Student.add_student(test_db, "", 22, "invalid@example.com", "Math")
    with pytest.raises(ValueError):
        Student.add_student(test_db, "Bob", 150, "bob@example.com", "Math")
    with pytest.raises(ValueError):
        Student.add_student(test_db, "Charlie", 20, "invalid-email", "Math")

def test_search_students(test_db):
    Student.add_student(test_db, "Alice Smith", 22, "alice@example.com", "Computer Science")
    Student.add_student(test_db, "Bob Jones", 25, "bob@example.com", "Mathematics")
    
    results = Student.search_students(test_db, "Computer")
    assert len(results) == 1
    assert results[0].name == "Alice Smith"

    results_email = Student.search_students(test_db, "bob@example.com")
    assert len(results_email) == 1
    assert results_email[0].name == "Bob Jones"

def test_update_student(test_db):
    Student.add_student(test_db, "Alice Smith", 22, "alice@example.com", "Computer Science")
    students = Student.get_all_students(test_db)
    student_id = students[0].student_id

    Student.update_student(test_db, student_id, "Alice Wonderland", 23, "alice.w@example.com", "Physics")
    updated_students = Student.get_all_students(test_db)
    
    assert updated_students[0].name == "Alice Wonderland"
    assert updated_students[0].age == 23
    assert updated_students[0].email == "alice.w@example.com"
    assert updated_students[0].course == "Physics"

def test_delete_student(test_db):
    Student.add_student(test_db, "Alice Smith", 22, "alice@example.com", "Computer Science")
    students = Student.get_all_students(test_db)
    student_id = students[0].student_id

    Student.delete_student(test_db, student_id)
    remaining_students = Student.get_all_students(test_db)
    assert len(remaining_students) == 0
