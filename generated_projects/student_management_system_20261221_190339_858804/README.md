# Student Management System

A clean, modular, and robust Student Management System built using Python, Object-Oriented Programming (OOP), SQLite, and Streamlit.

## Features

- **Add Student**: Register new students with validation for name, age, email uniqueness, and course.
- **View All Students**: Display all registered students in a formatted tabular interface.
- **Search Student**: Real-time search across student names, emails, and courses.
- **Update Student**: Modify existing student records seamlessly.
- **Delete Student**: Remove student records securely.
- **Database Integration**: Built-in SQLite database persistence.
- **Automated Tests**: Comprehensive pytest test suite.

## Project Structure

```text
student_management_system/
│
├── main.py           # Streamlit user interface
├── database.py       # SQLite database connector & setup
├── student.py        # Student OOP model and business logic
├── requirements.txt  # Project dependencies
└── tests/
    └── test_main.py  # Pytest unit tests
```

## Installation

1. Clone or download the repository.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

Execute the Streamlit application via command line:
```bash
streamlit run main.py
```

## Running Tests

Run the test suite using pytest:
```bash
pytest
```
