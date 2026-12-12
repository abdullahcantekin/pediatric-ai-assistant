from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

from app.schemas.knowledge_schema import DrugDosageResponse, GuidelineResultItem


class VitalSignsInput(BaseModel):
    heart_rate: int = Field(..., ge=30, le=260, description="Kalp tepe atımı / Nabız (bpm)", examples=[148])
    respiratory_rate: int = Field(..., ge=8, le=120, description="Dakikadaki solunum sayısı", examples=[44])
    respiratory_effort: str = Field(
        ...,
        description="Solunum eforu: 'normal', 'mild', 'moderate', 'severe'",
        examples=["moderate"],
    )
    capillary_refill_seconds: int = Field(..., ge=1, le=10, description="Kapiller dolum zamanı (saniye)", examples=[2])
    behavior: str = Field(
        ...,
        description="Bilinç/davranış: 'normal', 'sleeping', 'irritable', 'lethargic'",
        examples=["irritable"],
    )
    oxygen_saturation: Optional[int] = Field(98, ge=50, le=100, description="SpO2 (%)", examples=[93])
    requires_oxygen: Optional[bool] = Field(False, description="Oksijen desteği alıyor mu?")


class CDSEvaluateRequest(BaseModel):
    vitals: Optional[VitalSignsInput] = Field(
        default=None,
        description="Opsiyonel güncel vital bulgular (gönderilirse PEWS anlık hesaplanıp konsültasyon güncellenir)",
    )
    additional_symptoms: Optional[List[str]] = Field(
        default=None,
        description="Opsiyonel ek semptom etiketleri (ör: ['yüksek ateş', 'öksürük', 'takipne'])",
        examples=[["yüksek ateş", "takipne", "öksürük"]],
    )
    top_k_guidelines: int = Field(default=4, ge=1, le=10, description="ChromaDB'den getirilecek kılavuz sayısı")
    max_differentials: int = Field(default=3, ge=1, le=5, description="Dozaj hesaplanacak maksimum ayırıcı tanı sayısı")


class PatientClinicalContext(BaseModel):
    patient_id: int
    full_name: str
    age_months: int
    gender: str
    weight_kg: Optional[float] = None
    height_cm: Optional[float] = None
    known_allergies: List[str] = Field(default_factory=list)
    chronic_conditions: Optional[str] = None


class TriageSummary(BaseModel):
    pews_score: int
    triage_color: str
    clinical_risk: str
    action_recommendation: str
    computed_from_live_vitals: bool = False


class MultimodalContextSummary(BaseModel):
    available: bool
    analysis_id: Optional[int] = None
    audio_files_count: int = 0
    image_files_count: int = 0
    highlights: List[str] = Field(default_factory=list)
    clinical_summary: str = ""


class DifferentialDiagnosisItem(BaseModel):
    disease_id: str
    disease_name: str
    icd10: Optional[str] = None
    urgency: Optional[str] = None
    age_group: Optional[str] = None
    confidence_score: float = Field(..., description="Hibrit (Neo4j + ChromaDB) kanıt eşleşme skoru (0-1)")
    matched_symptoms: List[str] = Field(default_factory=list)
    supporting_sources: List[str] = Field(default_factory=list)


class RedFlagWarning(BaseModel):
    severity: str = Field(..., description="CRITICAL / HIGH / WARNING")
    category: str = Field(..., description="TRIAGE / HYPOXIA / CONTRAINDICATION / GUIDELINE / DATA_MISSING")
    title: str
    detail: str


class SOAPNote(BaseModel):
    subjective: str = Field(..., description="S — Başvuru şikayeti ve ek semptomlar")
    objective: str = Field(..., description="O — Vital bulgular, PEWS skoru/rengi ve multimodal bulgular")
    assessment: str = Field(..., description="A — Öne çıkan ayırıcı tanılar ve kırmızı bayraklar")
    plan: str = Field(..., description="P — Kilo/yaş bazlı güvenli dozaj önerileri, kontrendikasyonlar ve kılavuz atıfları")
    soap_plain_text: str = Field(..., description="Tek tıkla kopyalamaya uygun tam SOAP epikriz metni")


class CDSReportResponse(BaseModel):
    report_id: int
    consultation_id: int
    patient_summary: PatientClinicalContext
    triage_summary: TriageSummary
    multimodal_summary: MultimodalContextSummary
    differential_diagnoses: List[DifferentialDiagnosisItem] = Field(default_factory=list)
    guideline_references: List[GuidelineResultItem] = Field(default_factory=list)
    dosage_recommendations: List[DrugDosageResponse] = Field(default_factory=list)
    red_flags: List[RedFlagWarning] = Field(default_factory=list)
    soap_note: Optional[SOAPNote] = None
    disclaimer: str
    created_at: datetime

    class Config:
        from_attributes = True
