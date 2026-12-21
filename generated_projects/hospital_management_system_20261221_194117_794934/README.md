# Hospital Management System

A complete Hospital Management System built using Python, Streamlit, SQLite, and Object-Oriented Programming principles.

## Features

- **Role-based Authentication**: Admin, Doctor, and Receptionist logins.
- **Patient Registration**: Register and manage patient demographics.
- **Doctor Management**: Add and list doctors and their specializations.
- **Appointment Booking**: Schedule appointments between patients and doctors.
- **Medical Records**: Track patient diagnoses and treatments.
- **Billing Management**: Generate and monitor invoices and payments.
- **Prescription Management**: Issue and view prescriptions.
- **Dashboard & Reports**: Overview metrics and quick insights.
- **Automated Testing**: Comprehensive test suite using `pytest`.

## Installation & Setup

1. Install the required dependencies:
   ```bash
   pip install streamlit pytest
   ```

2. Run the application:
   ```bash
   streamlit run app.py
   ```

3. Default Login Credentials:
   - **Username**: `admin`
   - **Password**: `admin123`
   - **Role**: `Admin`

## Running Tests

Execute pytest to verify functionality:
```bash
pytest
```
