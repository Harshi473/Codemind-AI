import os
import pytest
from database import init_db, get_connection, hash_password
from models import User, Patient, Doctor, Appointment, MedicalRecord, Billing, Prescription

@pytest.fixture(autouse=True)
def setup_test_db():
    if os.path.exists("hospital.db"):
        os.remove("hospital.db")
    init_db()
    yield
    if os.path.exists("hospital.db"):
        os.remove("hospital.db")

def test_admin_authentication():
    user = User.authenticate("admin", "admin123")
    assert user is not None
    assert user["role"] == "Admin"

def test_add_user():
    success = User.add_user("doc1", "pass123", "Doctor")
    assert success is True
    user = User.authenticate("doc1", "pass123")
    assert user is not None
    assert user["role"] == "Doctor"

def test_patient_management():
    Patient.add_patient("John Doe", 30, "Male", "1234567890", "123 Main St")
    patients = Patient.get_all()
    assert len(patients) == 1
    assert patients[0]["name"] == "John Doe"

def test_doctor_management():
    Doctor.add_doctor("Dr. Smith", "Cardiology", "0987654321")
    doctors = Doctor.get_all()
    assert len(doctors) == 1
    assert doctors[0]["name"] == "Dr. Smith"

def test_appointment_booking():
    Patient.add_patient("Jane Doe", 25, "Female", "1112223333", "456 Elm St")
    Doctor.add_doctor("Dr. House", "Diagnostics", "4445556666")
    patients = Patient.get_all()
    doctors = Doctor.get_all()
    
    Appointment.book(patients[0]["id"], doctors[0]["id"], "2023-10-10")
    appointments = Appointment.get_all()
    assert len(appointments) == 1
    assert appointments[0]["patient_name"] == "Jane Doe"
    assert appointments[0]["doctor_name"] == "Dr. House"

def test_medical_records():
    Patient.add_patient("Test Patient", 40, "Male", "0000000000", "Test St")
    Doctor.add_doctor("Dr. Test", "General", "9999999999")
    pid = Patient.get_all()[0]["id"]
    did = Doctor.get_all()[0]["id"]
    
    MedicalRecord.add(pid, did, "Flu", "Rest", "2023-10-11")
    records = MedicalRecord.get_for_patient(pid)
    assert len(records) == 1
    assert records[0]["diagnosis"] == "Flu"

def test_billing():
    Patient.add_patient("Bill Patient", 50, "Female", "1231231234", "Bill St")
    pid = Patient.get_all()[0]["id"]
    
    Billing.add(pid, 250.0, "Unpaid", "2023-10-12")
    bills = Billing.get_all()
    assert len(bills) == 1
    assert bills[0]["amount"] == 250.0

def test_prescription():
    Patient.add_patient("Rx Patient", 35, "Male", "3213214321", "Rx St")
    Doctor.add_doctor("Dr. Rx", "Pharmacology", "8888888888")
    pid = Patient.get_all()[0]["id"]
    did = Doctor.get_all()[0]["id"]
    
    Prescription.add(pid, did, "Paracetamol", "500mg", "2023-10-13")
    prescs = Prescription.get_for_patient(pid)
    assert len(prescs) == 1
    assert prescs[0]["medication"] == "Paracetamol"
