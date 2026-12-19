"""
Talks to the Flask microservice over HTTP.

If the Flask service is down, the main app must NOT crash. So every call has a
short timeout and a fallback:
  - wait estimate -> simple local calculation
  - QR code       -> returns None (frontend shows the link instead)
"""
import httpx

from ..config import settings

TIMEOUT_SECONDS = 2.0


def estimate_wait(people_ahead: int, default_minutes: int, recent_durations: list[float]) -> tuple[int, str]:
    """Returns (minutes, source). Source tells us whether Flask answered or we used the fallback."""
    try:
        response = httpx.post(
            f"{settings.flask_service_url}/estimate",
            json={
                "people_ahead": people_ahead,
                "default_minutes": default_minutes,
                "recent_durations": recent_durations,
            },
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return int(response.json()["estimated_minutes"]), "flask-service"
    except (httpx.HTTPError, KeyError, ValueError):
        # Fallback: people ahead x default minutes per patient
        return people_ahead * default_minutes, "fallback"


def generate_qr(url: str) -> str | None:
    """Returns the QR code as a base64 PNG string, or None if Flask is unavailable."""
    try:
        response = httpx.post(f"{settings.flask_service_url}/qr", json={"data": url}, timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
        return response.json()["image_base64"]
    except (httpx.HTTPError, KeyError, ValueError):
        return None
