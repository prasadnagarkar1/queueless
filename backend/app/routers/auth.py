"""Clinic registration, login and 'who am I'."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Clinic
from ..schemas import ClinicOut, ClinicRegister, LoginRequest, TokenResponse
from ..security import create_access_token, get_current_clinic, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["Auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(data: ClinicRegister, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.scalar(select(Clinic).where(Clinic.email == email)):
        raise HTTPException(status_code=400, detail="A clinic with this email already exists.")

    clinic = Clinic(name=data.name, email=email, password_hash=hash_password(data.password))
    db.add(clinic)
    db.commit()
    db.refresh(clinic)
    return TokenResponse(access_token=create_access_token(clinic.id), clinic_name=clinic.name, clinic_id=clinic.id)


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    clinic = db.scalar(select(Clinic).where(Clinic.email == data.email.lower()))
    # Same error for "wrong email" and "wrong password" so attackers can't find valid emails
    if clinic is None or not verify_password(data.password, clinic.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    return TokenResponse(access_token=create_access_token(clinic.id), clinic_name=clinic.name, clinic_id=clinic.id)


@router.get("/me", response_model=ClinicOut)
def me(clinic: Clinic = Depends(get_current_clinic)):
    return clinic
