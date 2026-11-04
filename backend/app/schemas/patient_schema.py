from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class PatientBase(BaseModel):
    first_name: str = Field(..., example="Ali")
    last_name: str = Field(..., example="Yılmaz")
    age_months: int = Field(..., ge=0, le=216, description="Ay cinsinden yaş (0-18 yaş)", example=18)
    gender: str = Field(..., example="Erkek")
    weight_kg: Optional[float] = Field(None, ge=0.5, le=150.0, description="Doz hesabı için kritik", example=11.5)
    height_cm: Optional[float] = Field(None, ge=30.0, le=220.0, example=82.0)
    known_allergies: Optional[str] = Field(None, example="Penisilin")
    chronic_conditions: Optional[str] = Field(None, example="Yok")


class PatientCreate(PatientBase):
    pass


class PatientResponse(PatientBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True