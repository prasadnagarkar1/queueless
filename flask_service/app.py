"""
QueueLess Flask microservice.

A small, separate service with two jobs:
  1. POST /qr        -> generate a QR code image (base64 PNG) for any link
  2. POST /estimate  -> estimate a patient's waiting time

The main FastAPI backend calls this service over HTTP.  The React app never
talks to it directly.

Run with:  python app.py      (starts on http://127.0.0.1:5001)
"""
import base64
import io

import qrcode
from flask import Flask, jsonify, request

app = Flask(__name__)


@app.get("/health")
def health():
    return jsonify(status="ok", service="queueless-flask")


@app.post("/qr")
def make_qr():
    data = (request.get_json(silent=True) or {}).get("data")
    if not data or not isinstance(data, str):
        return jsonify(error="'data' (text or link) is required"), 400

    image = qrcode.make(data, box_size=10, border=2)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode()
    return jsonify(image_base64=encoded)


def calculate_wait(people_ahead: int, default_minutes: float, recent_durations: list[float]) -> dict:
    """
    Wait time = people ahead x minutes per patient.

    "Minutes per patient" comes from REAL data when we have it:
      - 3 or more recent visits -> use their average (the doctor's actual speed today)
      - otherwise               -> use the doctor's default minutes set by the admin
    """
    valid = [d for d in recent_durations if 0 < d < 180]  # ignore impossible values
    if len(valid) >= 3:
        per_patient = sum(valid) / len(valid)
        method = "recent-average"
    else:
        per_patient = default_minutes
        method = "default"
    return {
        "estimated_minutes": round(people_ahead * per_patient),
        "minutes_per_patient": round(per_patient, 1),
        "method": method,
    }


@app.post("/estimate")
def estimate():
    body = request.get_json(silent=True) or {}
    try:
        people_ahead = int(body.get("people_ahead", 0))
        default_minutes = float(body.get("default_minutes", 10))
        recent = [float(x) for x in body.get("recent_durations", [])]
    except (TypeError, ValueError):
        return jsonify(error="Invalid input"), 400
    if people_ahead < 0 or default_minutes <= 0:
        return jsonify(error="Values must be positive"), 400

    return jsonify(calculate_wait(people_ahead, default_minutes, recent))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True)
