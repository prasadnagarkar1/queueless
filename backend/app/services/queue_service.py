"""
Queue business logic, kept separate from the API routes so it is easy to read and test.
"""
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Doctor, Token


def start_of_today() -> datetime:
    return datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)


def todays_tokens_query(doctor_id: int):
    return select(Token).where(Token.doctor_id == doctor_id, Token.created_at >= start_of_today())


def next_token_number(db: Session, doctor_id: int) -> int:
    """Token numbers restart from 1 every day for each doctor."""
    highest = db.scalar(
        select(func.max(Token.token_number)).where(
            Token.doctor_id == doctor_id, Token.created_at >= start_of_today()
        )
    )
    return (highest or 0) + 1


def now_serving(db: Session, doctor_id: int) -> Token | None:
    return db.scalar(todays_tokens_query(doctor_id).where(Token.status == "serving"))


def people_ahead(db: Session, token: Token) -> int:
    """How many waiting patients got a token before this one (plus the one being served now)."""
    if token.status != "waiting":
        return 0
    waiting_before = db.scalar(
        select(func.count(Token.id)).where(
            Token.doctor_id == token.doctor_id,
            Token.created_at >= start_of_today(),
            Token.status == "waiting",
            Token.token_number < token.token_number,
        )
    ) or 0
    serving = 1 if now_serving(db, token.doctor_id) else 0
    return waiting_before + serving


def recent_service_durations(db: Session, doctor_id: int, limit: int = 10) -> list[float]:
    """Minutes taken for the doctor's last few completed patients (real data for better estimates)."""
    tokens = db.scalars(
        select(Token)
        .where(Token.doctor_id == doctor_id, Token.status == "done",
               Token.called_at.is_not(None), Token.completed_at.is_not(None))
        .order_by(Token.completed_at.desc())
        .limit(limit)
    ).all()
    return [round((t.completed_at - t.called_at).total_seconds() / 60, 2) for t in tokens]


def call_next(db: Session, doctor: Doctor) -> Token | None:
    """
    1. Mark the patient currently being served as 'done'.
    2. Move the lowest-numbered waiting patient to 'serving'.
    Returns the new patient being served (or None if the queue is empty).
    """
    current = now_serving(db, doctor.id)
    if current:
        current.status = "done"
        current.completed_at = datetime.now()

    next_token = db.scalar(
        todays_tokens_query(doctor.id).where(Token.status == "waiting").order_by(Token.token_number)
    )
    if next_token:
        next_token.status = "serving"
        next_token.called_at = datetime.now()

    db.commit()
    return next_token
