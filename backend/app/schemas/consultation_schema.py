from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ConsultationBase(BaseModel):
    patient_id: int = Field(..., description="Bağlı olduğu hasta ID'si", example=1)
    chief_complaint: str = Field(..., description="Ana şikayet", example="Ateş, havlar tarzda öksürük ve geceleri artan nefes darlığı")
    clinical_notes: Optional[str] = Field(None, example="Solunum seslerinde hafif stridor mevcut.")
    pews_score: Optional[int] = Field(0, description="Pediatrik Erken Uyarı Skoru (PEWS)", example=3)
    triage_color: Optional[str] = Field("Sarı", description="Yeşil / Sarı / Kırmızı Aciliyet Kodu", example="Sarı")


class ConsultationCreate(ConsultationBase):
    pass


class ConsultationResponse(ConsultationBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True