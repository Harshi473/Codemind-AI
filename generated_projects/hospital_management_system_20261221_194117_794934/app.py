import streamlit as st
from datetime import date
from database import init_db
from models import User, Patient, Doctor, Appointment, MedicalRecord, Billing, Prescription

init_db()

st.set_page_config(page_title="Hospital Management System", layout="wide")

if "user" not in st.session_state:
    st.session_state.user = None

def login_page():
    st.subheader("Login to Hospital Management System")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    if st.button("Login"):
        user = User.authenticate(username, password)
        if user:
            st.session_state.user = {"id": user["id"], "username": user["username"], "role": user["role"]}
            st.success("Logged in successfully!")
            st.rerun()
        else:
            st.error("Invalid username or password")

def main():
    st.title("🏥 Hospital Management System")
    
    if not st.session_state.user:
        login_page()
        return

    user = st.session_state.user
    st.sidebar.write(f"Welcome, **{user['username']}** ({user['role']})")
    if st.sidebar.button("Logout"):
        st.session_state.user = None
        st.rerun()

    menu_options = ["Dashboard"]
    if user["role"] in ["Admin", "Receptionist"]:
        menu_options.extend(["Patient Registration", "Doctor Management", "Appointment Booking", "Billing Management"])
    if user["role"] in ["Admin", "Doctor"]:
        menu_options.extend(["Patient Records", "Prescription Management"])
    if user["role"] == "Admin":
        menu_options.append("User Management")

    choice = st.sidebar.selectbox("Navigation", menu_options)

    if choice == "Dashboard":
        st.header("Dashboard & Reports")
        col1, col2, col3 = st.columns(3)
        patients = Patient.get_all()
        doctors = Doctor.get_all()
        appointments = Appointment.get_all()
        bills = Billing.get_all()
        
        col1.metric("Total Patients", len(patients))
        col2.metric("Total Doctors", len(doctors))
        col3.metric("Total Appointments", len(appointments))
        
        st.subheader("Recent Appointments")
        if appointments:
            st.table(appointments[-5:])
        else:
            st.info("No appointments found.")

    elif choice == "Patient Registration":
        st.header("Patient Registration")
        with st.form("patient_form"):
            name = st.text_input("Full Name")
            age = st.number_input("Age", min_value=0, max_value=120, value=25)
            gender = st.selectbox("Gender", ["Male", "Female", "Other"])
            contact = st.text_input("Contact Number")
            address = st.text_area("Address")
            submitted = st.form_submit_button("Register Patient")
            if submitted:
                if name and contact:
                    Patient.add_patient(name, age, gender, contact, address)
                    st.success(f"Patient {name} registered successfully!")
                else:
                    st.error("Please fill in all mandatory fields.")

    elif choice == "Doctor Management":
        st.header("Doctor Management")
        with st.form("doctor_form"):
            name = st.text_input("Doctor Name")
            specialization = st.text_input("Specialization")
            contact = st.text_input("Contact Number")
            submitted = st.form_submit_button("Add Doctor")
            if submitted:
                if name and specialization:
                    Doctor.add_doctor(name, specialization, contact)
                    st.success(f"Doctor {name} added successfully!")
                else:
                    st.error("Please fill in all mandatory fields.")
        
        st.subheader("Current Doctors")
        doctors = Doctor.get_all()
        if doctors:
            st.table(doctors)
        else:
            st.info("No doctors registered.")

    elif choice == "Appointment Booking":
        st.header("Appointment Booking")
        patients = Patient.get_all()
        doctors = Doctor.get_all()
        
        if not patients or not doctors:
            st.warning("Please ensure both patients and doctors exist before booking appointments.")
        else:
            patient_dict = {p["name"]: p["id"] for p in patients}
            doctor_dict = {d["name"]: d["id"] for d in doctors}
            
            with st.form("appointment_form"):
                selected_patient = st.selectbox("Select Patient", list(patient_dict.keys()))
                selected_doctor = st.selectbox("Select Doctor", list(doctor_dict.keys()))
                appt_date = st.date_input("Appointment Date", value=date.today())
                submitted = st.form_submit_button("Book Appointment")
                if submitted:
                    Appointment.book(patient_dict[selected_patient], doctor_dict[selected_doctor], str(appt_date))
                    st.success("Appointment booked successfully!")
            
            st.subheader("All Appointments")
            st.table(Appointment.get_all())

    elif choice == "Patient Records":
        st.header("Patient Medical Records")
        patients = Patient.get_all()
        doctors = Doctor.get_all()
        if patients:
            patient_dict = {p["name"]: p["id"] for p in patients}
            doctor_dict = {d["name"]: d["id"] for d in doctors}
            selected_patient = st.selectbox("Select Patient", list(patient_dict.keys()))
            pid = patient_dict[selected_patient]
            
            with st.form("record_form"):
                selected_doctor = st.selectbox("Attending Doctor", list(doctor_dict.keys()))
                diagnosis = st.text_area("Diagnosis")
                treatment = st.text_area("Treatment")
                rec_date = st.date_input("Date", value=date.today())
                submitted = st.form_submit_button("Save Record")
                if submitted:
                    MedicalRecord.add(pid, doctor_dict[selected_doctor], diagnosis, treatment, str(rec_date))
                    st.success("Medical record added successfully!")
            
            st.subheader("History")
            records = MedicalRecord.get_for_patient(pid)
            for r in records:
                st.write(f"**Date:** {r['date']} | **Diagnosis:** {r['diagnosis']} | **Treatment:** {r['treatment']}")
        else:
            st.info("No patients found.")

    elif choice == "Billing Management":
        st.header("Billing Management")
        patients = Patient.get_all()
        if patients:
            patient_dict = {p["name"]: p["id"] for p in patients}
            with st.form("billing_form"):
                selected_patient = st.selectbox("Select Patient", list(patient_dict.keys()))
                amount = st.number_input("Amount ($)", min_value=0.0, step=10.0)
                status = st.selectbox("Status", ["Unpaid", "Paid"])
                bill_date = st.date_input("Date", value=date.today())
                submitted = st.form_submit_button("Create Bill")
                if submitted:
                    Billing.add(patient_dict[selected_patient], amount, status, str(bill_date))
                    st.success("Bill created successfully!")
            
            st.subheader("All Bills")
            st.table(Billing.get_all())
        else:
            st.info("No patients found.")

    elif choice == "Prescription Management":
        st.header("Prescription Management")
        patients = Patient.get_all()
        doctors = Doctor.get_all()
        if patients and doctors:
            patient_dict = {p["name"]: p["id"] for p in patients}
            doctor_dict = {d["name"]: d["id"] for d in doctors}
            selected_patient = st.selectbox("Select Patient", list(patient_dict.keys()))
            pid = patient_dict[selected_patient]
            
            with st.form("prescription_form"):
                selected_doctor = st.selectbox("Prescribing Doctor", list(doctor_dict.keys()))
                medication = st.text_input("Medication")
                dosage = st.text_input("Dosage")
                pres_date = st.date_input("Date", value=date.today())
                submitted = st.form_submit_button("Add Prescription")
                if submitted:
                    Prescription.add(pid, doctor_dict[selected_doctor], medication, dosage, str(pres_date))
                    st.success("Prescription added successfully!")
            
            st.subheader("Prescriptions")
            prescs = Prescription.get_for_patient(pid)
            for p in prescs:
                st.write(f"**Date:** {p['date']} | **Medication:** {p['medication']} | **Dosage:** {p['dosage']}")
        else:
            st.warning("Patients and doctors required.")

    elif choice == "User Management" and user["role"] == "Admin":
        st.header("User Management")
        with st.form("new_user_form"):
            new_username = st.text_input("New Username")
            new_password = st.text_input("Password", type="password")
            new_role = st.selectbox("Role", ["Admin", "Doctor", "Receptionist"])
            submitted = st.form_submit_button("Create User")
            if submitted:
                if new_username and new_password:
                    success = User.add_user(new_username, new_password, new_role)
                    if success:
                        st.success(f"User {new_username} created successfully!")
                    else:
                        st.error("Username already exists.")
                else:
                    st.error("Please fill in all fields.")

if __name__ == "__main__":
    main()
