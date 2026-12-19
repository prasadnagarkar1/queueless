"""Doctors CRUD (admin only). Every query is filtered by the logged-in clinic's id."""
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Clinic, Doctor
from ..schemas import DoctorCreate, DoctorOut, DoctorUpdate
from ..security import get_current_clinic

router = APIRouter(prefix="/api/doctors", tags=["Doctors"])


def get_own_doctor(doctor_id: int, clinic: Clinic, db: Session) -> Doctor:
    """Find a doctor that belongs to THIS clinic. Another clinic's doctor returns 404."""
    doctor = db.scalar(select(Doctor).where(Doctor.id == doctor_id, Doctor.clinic_id == clinic.id))
    if doctor is None:
        raise HTTPException(status_code=404, detail="Doctor not found.")
    return doctor


@router.get("", response_model=list[DoctorOut])
def list_doctors(clinic: Clinic = Depends(get_current_clinic), db: Session = Depends(get_db)):
    return db.scalars(select(Doctor).where(Doctor.clinic_id == clinic.id).order_by(Doctor.id)).all()


@router.post("", response_model=DoctorOut, status_code=status.HTTP_201_CREATED)
def create_doctor(data: DoctorCreate, clinic: Clinic = Depends(get_current_clinic), db: Session = Depends(get_db)):
    doctor = Doctor(clinic_id=clinic.id, **data.model_dump())
    db.add(doctor)
    db.commit()
    db.refresh(doctor)
    return doctor


@router.put("/{doctor_id}", response_model=DoctorOut)
def update_doctor(doctor_id: int, data: DoctorUpdate,
                  clinic: Clinic = Depends(get_current_clinic), db: Session = Depends(get_db)):
    doctor = get_own_doctor(doctor_id, clinic, db)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(doctor, field, value)
    db.commit()
    db.refresh(doctor)
    return doctor


@router.delete("/{doctor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_doctor(doctor_id: int, clinic: Clinic = Depends(get_current_clinic), db: Session = Depends(get_db)):
    doctor = get_own_doctor(doctor_id, clinic, db)
    db.delete(doctor)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
