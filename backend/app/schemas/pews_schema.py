from typing import Optional
from pydantic import BaseModel, Field


class PEWSCalculationRequest(BaseModel):
    patient_id: int = Field(..., description="Hastanın ID numarası", example=1)
    heart_rate: int = Field(..., description="Kalp tepe atımı / Nabız (bpm)", example=135)
    respiratory_rate: int = Field(..., description="Dakikadaki solunum sayısı", example=38)
    respiratory_effort: str = Field(
        ...,
        description="Solunum eforu / çekilme derecesi: 'normal', 'mild', 'moderate', 'severe'",
        example="mild"
    )
    capillary_refill_seconds: int = Field(..., description="Kapiller dolum zamanı (saniye)", example=2)
    behavior: str = Field(
        ...,
        description="Bilinç ve davranış durumu: 'normal', 'sleeping', 'irritable', 'lethargic'",
        example="normal"
    )
    oxygen_saturation: Optional[int] = Field(98, description="Oksijen saturasyonu (SpO2 %)", example=96)
    requires_oxygen: Optional[bool] = Field(False, description="Oksijen desteği alıyor mu?")


class PEWSCalculationResponse(BaseModel):
    patient_id: int
    pews_score: int
    triage_color: str  # "Yeşil", "Sarı", "Kırmızı"
    clinical_risk: str
    action_recommendation: str