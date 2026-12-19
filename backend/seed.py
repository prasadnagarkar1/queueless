"""
Fills the database with demo data so the app looks alive on the first run.

Run with:  python seed.py
Demo login:  demo@queueless.com  /  demo1234
"""
import random
from datetime import datetime, timedelta

from app.database import Base, SessionLocal, engine
from app.models import Clinic, Doctor, Token
from app.security import hash_password

FIRST_NAMES = ["Aarav", "Priya", "Rohan", "Ananya", "Vikram", "Sneha", "Arjun", "Kavya",
               "Rahul", "Meera", "Karan", "Isha", "Aditya", "Pooja", "Siddharth", "Neha"]
LAST_NAMES = ["Sharma", "Patel", "Reddy", "Iyer", "Gupta", "Nair", "Singh", "Das", "Mehta", "Joshi"]


def random_patient():
    name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
    phone = "9" + "".join(random.choices("0123456789", k=9))
    return name, phone


def main():
    random.seed(42)
    # Start fresh every time
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    clinic = Clinic(name="City Care Clinic", email="demo@queueless.com", password_hash=hash_password("demo1234"))
    db.add(clinic)
    db.flush()

    doctors = [
        Doctor(clinic_id=clinic.id, name="Dr. Asha Menon", specialization="General Physician", avg_minutes=8),
        Doctor(clinic_id=clinic.id, name="Dr. Rajesh Kumar", specialization="Pediatrician", avg_minutes=12),
        Doctor(clinic_id=clinic.id, name="Dr. Fatima Khan", specialization="Dermatologist", avg_minutes=15),
    ]
    db.add_all(doctors)
    db.flush()

    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    # --- Past 6 days: completed visits (for the analytics charts) ---
    for days_ago in range(6, 0, -1):
        day = today - timedelta(days=days_ago)
        for doctor in doctors:
            for number in range(1, random.randint(8, 18) + 1):
                created = day + timedelta(hours=random.choice([9, 10, 10, 11, 11, 12, 16, 17, 17, 18]),
                                          minutes=random.randint(0, 59))
                called = created + timedelta(minutes=random.randint(5, 40))
                name, phone = random_patient()
                status = "skipped" if random.random() < 0.08 else "done"
                db.add(Token(
                    doctor_id=doctor.id, token_number=number, patient_name=name, patient_phone=phone,
                    status=status, created_at=created,
                    called_at=called if status == "done" else None,
                    completed_at=called + timedelta(minutes=random.randint(doctor.avg_minutes - 3,
                                                                           doctor.avg_minutes + 4))
                    if status == "done" else None,
                ))

    # --- Today: a live queue (some done, one serving, several waiting) ---
    # (if you run this just after midnight, pretend it's 3 AM so all of today's tokens stay "today")
    now = max(datetime.now(), today + timedelta(hours=3))
    for doctor in doctors:
        done_count, waiting_count = random.randint(3, 6), random.randint(3, 6)
        start = now - timedelta(minutes=(done_count + 1) * doctor.avg_minutes + 20)
        number = 0
        for i in range(done_count):
            number += 1
            created = start + timedelta(minutes=i * 4)
            called = start + timedelta(minutes=10 + i * doctor.avg_minutes)
            name, phone = random_patient()
            db.add(Token(doctor_id=doctor.id, token_number=number, patient_name=name, patient_phone=phone,
                         status="done", created_at=created, called_at=called,
                         completed_at=called + timedelta(minutes=doctor.avg_minutes + random.randint(-2, 3))))
        number += 1
        name, phone = random_patient()
        db.add(Token(doctor_id=doctor.id, token_number=number, patient_name=name, patient_phone=phone,
                     status="serving", created_at=now - timedelta(minutes=25),
                     called_at=now - timedelta(minutes=3)))
        for i in range(waiting_count):
            number += 1
            name, phone = random_patient()
            db.add(Token(doctor_id=doctor.id, token_number=number, patient_name=name, patient_phone=phone,
                         status="waiting", created_at=now - timedelta(minutes=20 - i * 3)))

    db.commit()
    db.close()
    print("Demo data created!")
    print("Login with  ->  email: demo@queueless.com   password: demo1234")


if __name__ == "__main__":
    main()
