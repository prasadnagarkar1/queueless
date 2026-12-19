"""
Analytics for the admin dashboard. Mostly SQL COUNT + GROUP BY queries.
"""
from datetime import timedelta

from sqlalchemy import extract, func, select
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends

from ..database import get_db
from ..models import Clinic, Doctor, Token
from ..security import get_current_clinic
from ..services.queue_service import start_of_today

router = APIRouter(prefix="/api/stats", tags=["Analytics"])


@router.get("")
def clinic_stats(clinic: Clinic = Depends(get_current_clinic), db: Session = Depends(get_db)):
    today = start_of_today()
    week_start = today - timedelta(days=6)

    # Base filter: only tokens of THIS clinic's doctors
    clinic_tokens = select(Token).join(Doctor).where(Doctor.clinic_id == clinic.id)

    # 1) Today's numbers by status  ->  SELECT status, COUNT(*) ... GROUP BY status
    status_rows = db.execute(
        select(Token.status, func.count(Token.id))
        .join(Doctor).where(Doctor.clinic_id == clinic.id, Token.created_at >= today)
        .group_by(Token.status)
    ).all()
    by_status = {status: count for status, count in status_rows}

    # 2) Average wait today (time from getting a token to being called)
    called_today = db.scalars(
        clinic_tokens.where(Token.created_at >= today, Token.called_at.is_not(None))
    ).all()
    waits = [(t.called_at - t.created_at).total_seconds() / 60 for t in called_today]
    avg_wait = round(sum(waits) / len(waits), 1) if waits else 0

    # 3) Patients per day for the last 7 days  ->  GROUP BY date
    day_rows = db.execute(
        select(func.date(Token.created_at).label("day"), func.count(Token.id))
        .join(Doctor).where(Doctor.clinic_id == clinic.id, Token.created_at >= week_start)
        .group_by("day")
    ).all()
    per_day_map = {str(day): count for day, count in day_rows}
    last_7_days = []
    for i in range(7):
        day = (week_start + timedelta(days=i)).date()
        last_7_days.append({"date": day.strftime("%d %b"), "patients": per_day_map.get(str(day), 0)})

    # 4) Busiest hours (last 7 days)  ->  GROUP BY hour
    hour_col = extract("hour", Token.created_at).label("hour")
    hour_rows = db.execute(
        select(hour_col, func.count(Token.id))
        .join(Doctor).where(Doctor.clinic_id == clinic.id, Token.created_at >= week_start)
        .group_by(hour_col).order_by(hour_col)
    ).all()
    busiest_hours = [{"hour": f"{int(h):02d}:00", "patients": c} for h, c in hour_rows]

    # 5) Per-doctor summary for today
    per_doctor = []
    for doctor in clinic.doctors:
        rows = db.execute(
            select(Token.status, func.count(Token.id))
            .where(Token.doctor_id == doctor.id, Token.created_at >= today)
            .group_by(Token.status)
        ).all()
        counts = dict(rows)
        per_doctor.append({
            "doctor": doctor.name,
            "served": counts.get("done", 0),
            "waiting": counts.get("waiting", 0),
        })

    return {
        "today": {
            "total": sum(by_status.values()),
            "waiting": by_status.get("waiting", 0),
            "serving": by_status.get("serving", 0),
            "served": by_status.get("done", 0),
            "skipped": by_status.get("skipped", 0),
            "avg_wait_minutes": avg_wait,
        },
        "last_7_days": last_7_days,
        "busiest_hours": busiest_hours,
        "per_doctor": per_doctor,
    }
