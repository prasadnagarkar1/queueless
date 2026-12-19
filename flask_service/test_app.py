"""Tests for the Flask service.  Run with:  pytest -v"""
from app import app, calculate_wait


def test_uses_default_when_little_data():
    result = calculate_wait(people_ahead=3, default_minutes=10, recent_durations=[8])
    assert result == {"estimated_minutes": 30, "minutes_per_patient": 10, "method": "default"}


def test_uses_recent_average_when_enough_data():
    result = calculate_wait(people_ahead=2, default_minutes=10, recent_durations=[6, 8, 7])
    assert result["estimated_minutes"] == 14
    assert result["method"] == "recent-average"


def test_qr_endpoint_returns_image():
    client = app.test_client()
    res = client.post("/qr", json={"data": "http://localhost:5173/join/1"})
    assert res.status_code == 200
    assert len(res.get_json()["image_base64"]) > 100


def test_qr_requires_data():
    res = app.test_client().post("/qr", json={})
    assert res.status_code == 400
