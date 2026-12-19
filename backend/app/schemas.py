"""
Pydantic schemas = the shape of data coming IN (requests) and going OUT (responses).

FastAPI uses these to automatically validate input (e.g. reject an invalid email
or an empty name with a 422 error) and to document the API in Swagger.
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------- Auth ----------
class ClinicRegister(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6, max_length=72)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    clinic_name: str
    clinic_id: int


class ClinicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str


# ---------- Doctors ----------
class DoctorCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    specialization: str = Field(default="General", max_length=120)
    avg_minutes: int = Field(default=10, ge=1, le=120)


class DoctorUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    specialization: str | None = Field(default=None, max_length=120)
    avg_minutes: int | None = Field(default=None, ge=1, le=120)
    is_active: bool | None = None


class DoctorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    specialization: str
    avg_minutes: int
    is_active: bool


# ---------- Tokens / Queue ----------
class TokenCreate(BaseModel):
    doctor_id: int
    patient_name: str = Field(min_length=2, max_length=120)
    patient_phone: str = Field(pattern=r"^[0-9]{10}$", description="10-digit mobile number")


class TokenOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    public_code: str
    doctor_id: int
    token_number: int
    patient_name: str
    patient_phone: str
    status: str
    created_at: datetime
    called_at: datetime | None
    completed_at: datetime | None


class TokenStatus(BaseModel):
    """What the patient sees on their live status page."""
    public_code: str
    token_number: int
    patient_name: str
    status: str
    doctor_name: str
    clinic_name: str
    now_serving: int | None
    people_ahead: int
    estimated_wait_minutes: int
    estimate_source: str  # "flask-service" or "fallback"


class PublicDoctor(BaseModel):
    id: int
    name: str
    specialization: str
    waiting_count: int


class PublicClinic(BaseModel):
    id: int
    name: str
    doctors: list[PublicDoctor]


class DisplayDoctor(BaseModel):
    doctor_name: str
    specialization: str
    now_serving: int | None
    up_next: list[int]


class DisplayBoard(BaseModel):
    clinic_name: str
    doctors: list[DisplayDoctor]
