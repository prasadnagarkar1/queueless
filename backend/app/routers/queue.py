"""Queue control for the clinic admin: see today's queue, call next, skip, get the QR code."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import Clinic, Doctor, Token
from ..schemas import TokenOut
from ..security import get_current_clinic
from ..services import flask_client, queue_service
from .doctors import get_own_doctor

router = APIRouter(prefix="/api/queue", tags=["Queue (admin)"])


@router.get("/qr")
def clinic_qr(clinic: Clinic = Depends(get_current_clinic)):
    """QR code that patients scan. It opens the clinic's 'join queue' page."""
    join_url = f"{settings.frontend_url}/join/{clinic.id}"
    return {"join_url": join_url, "image_base64": flask_client.generate_qr(join_url)}


@router.get("/{doctor_id}", response_model=list[TokenOut])
def todays_queue(doctor_id: int, clinic: Clinic = Depends(get_current_clinic), db: Session = Depends(get_db)):
    get_own_doctor(doctor_id, clinic, db)
    return db.scalars(queue_service.todays_tokens_query(doctor_id).order_by(Token.token_number)).all()


@router.post("/{doctor_id}/next", response_model=TokenOut | None)
def call_next_patient(doctor_id: int, clinic: Clinic = Depends(get_current_clinic), db: Session = Depends(get_db)):
    doctor = get_own_doctor(doctor_id, clinic, db)
    return queue_service.call_next(db, doctor)


@router.post("/tokens/{token_id}/skip", response_model=TokenOut)
def skip_token(token_id: int, clinic: Clinic = Depends(get_current_clinic), db: Session = Depends(get_db)):
    """Skip a patient who did not show up. Only waiting or serving tokens can be skipped."""
    token = db.scalar(
        select(Token).join(Doctor).where(Token.id == token_id, Doctor.clinic_id == clinic.id)
    )
    if token is None:
        raise HTTPException(status_code=404, detail="Token not found.")
    if token.status not in ("waiting", "serving"):
        raise HTTPException(status_code=400, detail=f"Cannot skip a token that is already '{token.status}'.")
    token.status = "skipped"
    db.commit()
    db.refresh(token)
    return token
