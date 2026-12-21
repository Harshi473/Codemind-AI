from typing import List, Optional
from database import Database

class Student:
    def __init__(self, student_id: Optional[int], name: str, age: int, email: str, course: str) -> None:
        self.student_id = student_id
        self.name = name
        self.age = age
        self.email = email
        self.course = course

    @staticmethod
    def validate_data(name: str, age: int, email: str, course: str) -> None:
        if not name.strip():
            raise ValueError("Name cannot be empty.")
        if not isinstance(age, int) or age <= 0 or age > 120:
            raise ValueError("Age must be a valid integer between 1 and 120.")
        if not email.strip() or "@" not in email:
            raise ValueError("Invalid email address.")
        if not course.strip():
            raise ValueError("Course cannot be empty.")

    @classmethod
    def add_student(cls, db: Database, name: str, age: int, email: str, course: str) -> bool:
        cls.validate_data(name, age, email, course)
        try:
            db.execute_query(
                "INSERT INTO students (name, age, email, course) VALUES (?, ?, ?, ?)",
                (name.strip(), age, email.strip().lower(), course.strip())
            )
            return True
        except Exception as e:
            raise ValueError(f"Could not add student (Email might already exist): {e}")

    @classmethod
    def get_all_students(cls, db: Database) -> List['Student']:
        rows = db.fetch_all("SELECT id, name, age, email, course FROM students")
        return [cls(row[0], row[1], row[2], row[3], row[4]) for row in rows]

    @classmethod
    def search_students(cls, db: Database, search_term: str) -> List['Student']:
        term = f"%{search_term.strip()}%"
        rows = db.fetch_all(
            "SELECT id, name, age, email, course FROM students WHERE name LIKE ? OR email LIKE ? OR course LIKE ?",
            (term, term, term)
        )
        return [cls(row[0], row[1], row[2], row[3], row[4]) for row in rows]

    @classmethod
    def update_student(cls, db: Database, student_id: int, name: str, age: int, email: str, course: str) -> bool:
        cls.validate_data(name, age, email, course)
        try:
            db.execute_query(
                "UPDATE students SET name = ?, age = ?, email = ?, course = ? WHERE id = ?",
                (name.strip(), age, email.strip().lower(), course.strip(), student_id)
            )
            return True
        except Exception as e:
            raise ValueError(f"Could not update student: {e}")

    @classmethod
    def delete_student(cls, db: Database, student_id: int) -> bool:
        try:
            db.execute_query("DELETE FROM students WHERE id = ?", (student_id,))
            return True
        except Exception as e:
            raise RuntimeError(f"Could not delete student: {e}")
