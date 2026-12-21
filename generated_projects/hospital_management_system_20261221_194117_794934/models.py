from database import get_connection, hash_password

class User:
    @staticmethod
    def authenticate(username, password):
        conn = get_connection()
        cursor = conn.cursor()
        hashed = hash_password(password)
        cursor.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, hashed))
        user = cursor.fetchone()
        conn.close()
        return user

    @staticmethod
    def add_user(username, password, role):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                           (username, hash_password(password), role))
            conn.commit()
            return True
        except Exception:
            return False
        finally:
            conn.close()

class Patient:
    @staticmethod
    def add_patient(name, age, gender, contact, address):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO patients (name, age, gender, contact, address) VALUES (?, ?, ?, ?, ?)",
                       (name, age, gender, contact, address))
        conn.commit()
        conn.close()

    @staticmethod
    def get_all():
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM patients")
        rows = cursor.fetchall()
        conn.close()
        return rows

class Doctor:
    @staticmethod
    def add_doctor(name, specialization, contact):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO doctors (name, specialization, contact) VALUES (?, ?, ?)",
                       (name, specialization, contact))
        conn.commit()
        conn.close()

    @staticmethod
    def get_all():
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM doctors")
        rows = cursor.fetchall()
        conn.close()
        return rows

class Appointment:
    @staticmethod
    def book(patient_id, doctor_id, date, status="Scheduled"):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO appointments (patient_id, doctor_id, date, status) VALUES (?, ?, ?, ?)",
                       (patient_id, doctor_id, date, status))
        conn.commit()
        conn.close()

    @staticmethod
    def get_all():
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT a.id, p.name as patient_name, d.name as doctor_name, a.date, a.status 
            FROM appointments a
            JOIN patients p ON a.patient_id = p.id
            JOIN doctors d ON a.doctor_id = d.id
        """)
        rows = cursor.fetchall()
        conn.close()
        return rows

class MedicalRecord:
    @staticmethod
    def add(patient_id, doctor_id, diagnosis, treatment, date):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO medical_records (patient_id, doctor_id, diagnosis, treatment, date) VALUES (?, ?, ?, ?, ?)",
                       (patient_id, doctor_id, diagnosis, treatment, date))
        conn.commit()
        conn.close()

    @staticmethod
    def get_for_patient(patient_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM medical_records WHERE patient_id = ?", (patient_id,))
        rows = cursor.fetchall()
        conn.close()
        return rows

class Billing:
    @staticmethod
    def add(patient_id, amount, status, date):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO billing (patient_id, amount, status, date) VALUES (?, ?, ?, ?)",
                       (patient_id, amount, status, date))
        conn.commit()
        conn.close()

    @staticmethod
    def get_all():
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT b.id, p.name as patient_name, b.amount, b.status, b.date 
            FROM billing b
            JOIN patients p ON b.patient_id = p.id
        """)
        rows = cursor.fetchall()
        conn.close()
        return rows

class Prescription:
    @staticmethod
    def add(patient_id, doctor_id, medication, dosage, date):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO prescriptions (patient_id, doctor_id, medication, dosage, date) VALUES (?, ?, ?, ?, ?)",
                       (patient_id, doctor_id, medication, dosage, date))
        conn.commit()
        conn.close()

    @staticmethod
    def get_for_patient(patient_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM prescriptions WHERE patient_id = ?", (patient_id,))
        rows = cursor.fetchall()
        conn.close()
        return rows
