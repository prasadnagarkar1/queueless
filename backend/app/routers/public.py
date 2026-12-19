"""
Public routes (no login): used by patients and the waiting-room display screen.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Clinic, Doctor, Token
from ..schemas import (DisplayBoard, DisplayDoctor, PublicClinic, PublicDoctor,
                       TokenCreate, TokenOut, TokenStatus)
from ..services import flask_client, queue_service

router = APIRouter(prefix="/api/public", tags=["Public (patients)"])


def get_clinic_or_404(clinic_id: int, db: Session) -> Clinic:
    clinic = db.get(Clinic, clinic_id)
    if clinic is None:
        raise HTTPException(status_code=404, detail="Clinic not found.")
    return clinic


def waiting_count(db: Session, doctor_id: int) -> int:
    return db.scalar(
        select(func.count(Token.id)).where(
            Token.doctor_id == doctor_id,
            Token.status == "waiting",
            Token.created_at >= queue_service.start_of_today(),
        )
    ) or 0


@router.get("/clinics/{clinic_id}", response_model=PublicClinic)
def clinic_info(clinic_id: int, db: Session = Depends(get_db)):
    """Clinic name + active doctors, shown on the 'join queue' page."""
    clinic = get_clinic_or_404(clinic_id, db)
    doctors = [
        PublicDoctor(id=d.id, name=d.name, specialization=d.specialization, waiting_count=waiting_count(db, d.id))
        for d in clinic.doctors if d.is_active
    ]
    return PublicClinic(id=clinic.id, name=clinic.name, doctors=doctors)


@router.post("/clinics/{clinic_id}/tokens", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def join_queue(clinic_id: int, data: TokenCreate, db: Session = Depends(get_db)):
    get_clinic_or_404(clinic_id, db)
    doctor = db.scalar(
        select(Doctor).where(Doctor.id == data.doctor_id, Doctor.clinic_id == clinic_id, Doctor.is_active)
    )
    if doctor is None:
        raise HTTPException(status_code=404, detail="Doctor not available.")

    token = Token(
        doctor_id=doctor.id,
        token_number=queue_service.next_token_number(db, doctor.id),
        patient_name=data.patient_name.strip(),
        patient_phone=data.patient_phone,
    )
    db.add(token)
    db.commit()
    db.refresh(token)
    return token


@router.get("/tokens/{public_code}", response_model=TokenStatus)
def token_status(public_code: str, db: Session = Depends(get_db)):
    """The patient's live status page calls this every few seconds."""
    token = db.scalar(select(Token).where(Token.public_code == public_code))
    if token is None:
        raise HTTPException(status_code=404, detail="Token not found.")

    doctor = token.doctor
    serving = queue_service.now_serving(db, doctor.id)
    ahead = queue_service.people_ahead(db, token)

    if token.status == "waiting":
        minutes, source = flask_client.estimate_wait(
            people_ahead=ahead,
            default_minutes=doctor.avg_minutes,
            recent_durations=queue_service.recent_service_durations(db, doctor.id),
        )
    else:
        minutes, source = 0, "none"

    return TokenStatus(
        public_code=token.public_code,
        token_number=token.token_number,
        patient_name=token.patient_name,
        status=token.status,
        doctor_name=doctor.name,
        clinic_name=doctor.clinic.name,
        now_serving=serving.token_number if serving else None,
        people_ahead=ahead,
        estimated_wait_minutes=minutes,
        estimate_source=source,
    )


@router.get("/clinics/{clinic_id}/display", response_model=DisplayBoard)
def display_board(clinic_id: int, db: Session = Depends(get_db)):
    """Data for the big TV screen in the waiting room."""
    clinic = get_clinic_or_404(clinic_id, db)
    boards = []
    for doctor in clinic.doctors:
        if not doctor.is_active:
            continue
        serving = queue_service.now_serving(db, doctor.id)
        up_next = db.scalars(
            select(Token.token_number)
            .where(Token.doctor_id == doctor.id, Token.status == "waiting",
                   Token.created_at >= queue_service.start_of_today())
            .order_by(Token.token_number)
            .limit(3)
        ).all()
        boards.append(DisplayDoctor(
            doctor_name=doctor.name,
            specialization=doctor.specialization,
            now_serving=serving.token_number if serving else None,
            up_next=list(up_next),
        ))
    return DisplayBoard(clinic_name=clinic.name, doctors=boards)
