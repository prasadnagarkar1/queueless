"""
Automated API tests.  Run with:  pytest -v

Each test uses a fresh in-memory database, so tests never touch your real data.
The Flask service URL is pointed at an unused port, which also proves the fallback works
(even if you have the real Flask service running at the same time).
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings
from app.database import Base, get_db
from app.main import app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(settings, "flask_service_url", "http://127.0.0.1:59999")
    test_engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    TestSession = sessionmaker(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def register(client, email="admin@clinic.com"):
    res = client.post("/api/auth/register",
                      json={"name": "Test Clinic", "email": email, "password": "secret123"})
    assert res.status_code == 201
    body = res.json()
    return {"Authorization": f"Bearer {body['access_token']}"}, body["clinic_id"]


def test_register_and_login(client):
    register(client)
    res = client.post("/api/auth/login", json={"email": "admin@clinic.com", "password": "secret123"})
    assert res.status_code == 200
    assert "access_token" in res.json()


def test_wrong_password_rejected(client):
    register(client)
    res = client.post("/api/auth/login", json={"email": "admin@clinic.com", "password": "wrong"})
    assert res.status_code == 401


def test_admin_routes_need_login(client):
    assert client.get("/api/doctors").status_code == 401


def test_invalid_phone_rejected(client):
    headers, clinic_id = register(client)
    doctor = client.post("/api/doctors", json={"name": "Dr. Test"}, headers=headers).json()
    res = client.post(f"/api/public/clinics/{clinic_id}/tokens",
                      json={"doctor_id": doctor["id"], "patient_name": "Ravi", "patient_phone": "12345"})
    assert res.status_code == 422


def test_full_queue_flow(client):
    headers, clinic_id = register(client)
    doctor = client.post("/api/doctors", json={"name": "Dr. Test", "avg_minutes": 10}, headers=headers).json()

    # Two patients join
    url = f"/api/public/clinics/{clinic_id}/tokens"
    t1 = client.post(url, json={"doctor_id": doctor["id"], "patient_name": "Ravi", "patient_phone": "9876543210"}).json()
    t2 = client.post(url, json={"doctor_id": doctor["id"], "patient_name": "Sita", "patient_phone": "9876543211"}).json()
    assert (t1["token_number"], t2["token_number"]) == (1, 2)

    # Patient 2 has 1 person ahead -> fallback estimate = 1 x 10 min (Flask is unreachable in tests)
    status = client.get(f"/api/public/tokens/{t2['public_code']}").json()
    assert status["people_ahead"] == 1
    assert status["estimated_wait_minutes"] == 10
    assert status["estimate_source"] == "fallback"

    # Admin calls next -> token 1 is now being served
    served = client.post(f"/api/queue/{doctor['id']}/next", headers=headers).json()
    assert served["token_number"] == 1

    status = client.get(f"/api/public/tokens/{t2['public_code']}").json()
    assert status["now_serving"] == 1

    # Call next again -> token 1 done, token 2 serving
    client.post(f"/api/queue/{doctor['id']}/next", headers=headers)
    status = client.get(f"/api/public/tokens/{t2['public_code']}").json()
    assert status["status"] == "serving"


def test_clinic_cannot_see_other_clinics_doctors(client):
    headers_a, _ = register(client, "a@clinic.com")
    headers_b, _ = register(client, "b@clinic.com")
    doctor = client.post("/api/doctors", json={"name": "Dr. A"}, headers=headers_a).json()
    res = client.get(f"/api/queue/{doctor['id']}", headers=headers_b)
    assert res.status_code == 404


def test_stats_endpoint(client):
    headers, _ = register(client)
    res = client.get("/api/stats", headers=headers)
    assert res.status_code == 200
    assert len(res.json()["last_7_days"]) == 7
