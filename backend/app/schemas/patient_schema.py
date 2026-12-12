from datetime import datetime
from typing import List, Optional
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
    has_urgent_home_flag: bool = False

    class Config:
        from_attributes = True


class SafetyBannerInfo(BaseModel):
    patient_id: int
    full_name: str
    age_months: int
    age_display: str
    gender: str
    weight_kg: Optional[float] = None
    height_cm: Optional[float] = None
    known_allergies: List[str] = Field(default_factory=list)
    has_allergy_alert: bool = False
    has_urgent_home_flag: bool = False
    chronic_conditions: Optional[str] = None


class PEWSTrendPoint(BaseModel):
    consultation_id: int
    recorded_at: datetime
    pews_score: int
    triage_color: str


class TimelineCDSSummary(BaseModel):
    report_id: int
    pews_score: Optional[int] = None
    triage_color: str
    clinical_risk: str
    top_diagnosis: Optional[str] = None
    red_flags_count: int = 0
    created_at: datetime


class TimelineConsultationItem(BaseModel):
    consultation_id: int
    created_at: datetime
    chief_complaint: Optional[str] = None
    clinical_notes: Optional[str] = None
    pews_score: Optional[int] = None
    triage_color: str
    latest_cds_summary: Optional[TimelineCDSSummary] = None


class PatientClinicalTimelineResponse(BaseModel):
    safety_banner: SafetyBannerInfo
    total_consultations: int
    pews_trend_direction: str = Field(
        ...,
        description="'improving', 'worsening', 'stable' veya 'insufficient_data'",
    )
    pews_trend: List[PEWSTrendPoint] = Field(default_factory=list)
    consultations: List[TimelineConsultationItem] = Field(default_factory=list)