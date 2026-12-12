from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class GuidelineSearchRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=2,
        description="Semptomlar veya ön tanı metni",
        examples=["gece başlayan havlar tarzda öksürük, stridor ve ses kısıklığı"],
    )
    top_k: int = Field(
        default=3,
        ge=1,
        le=15,
        description="Döndürülecek en alakalı kılavuz parçası sayısı",
    )
    disease_id: Optional[str] = Field(
        default=None,
        description="Opsiyonel hastalık filtresi (ör: bronchiolitis, croup, pneumonia, febrile_seizure, dehydration, pharyngitis, otitis_media)",
    )
    section: Optional[str] = Field(
        default=None,
        description="Opsiyonel bölüm filtresi: 'diagnosis', 'treatment', 'red_flags'",
    )


class GuidelineResultItem(BaseModel):
    id: str
    content: str
    relevance_score: float
    disease_id: Optional[str] = None
    disease_name: Optional[str] = None
    section: Optional[str] = None
    source: Optional[str] = None
    age_group: Optional[str] = None
    evidence_level: Optional[str] = None


class GuidelineSearchResponse(BaseModel):
    query: str
    total_results: int
    results: List[GuidelineResultItem]


class DrugDosageRequest(BaseModel):
    disease: str = Field(
        ...,
        min_length=2,
        description="Hastalık ID'si veya adı (ör: 'pneumonia', 'croup', 'Akut Otitis Media', 'pharyngitis')",
        examples=["pneumonia"],
    )
    weight_kg: float = Field(
        ...,
        gt=0.5,
        le=150.0,
        description="Hastanın kilosu (kg) — mg/kg/gün hesabı için zorunlu",
        examples=[11.5],
    )
    age_months: int = Field(
        ...,
        ge=0,
        le=216,
        description="Hastanın yaşı (ay cinsinden, 0-216 ay)",
        examples=[18],
    )
    known_allergies: Optional[List[str]] = Field(
        default=None,
        description="Bilinen ilaç alerjileri listesi (ör: ['Penisilin'])",
        examples=[["Penisilin"]],
    )


class ContraindicationAlert(BaseModel):
    type: str
    severity: str
    title: str
    reason: str


class DosageCalculationDetail(BaseModel):
    calculation_type: str
    unit: str
    rate_per_kg_day: Optional[str] = None
    fixed_instruction: Optional[str] = None
    daily_dose_min: Optional[float] = None
    daily_dose_max: Optional[float] = None
    single_dose_min: Optional[float] = None
    single_dose_max: Optional[float] = None
    doses_per_day: int
    max_daily_cap: Optional[float] = None
    max_dose_capped: bool = False


class TreatmentDosageItem(BaseModel):
    drug_id: str
    drug_name: str
    drug_class: Optional[str] = None
    line: str
    route: Optional[str] = None
    duration_days: Optional[str] = None
    notes: Optional[str] = None
    dosage: DosageCalculationDetail
    is_safe: bool
    contraindication_alerts: List[ContraindicationAlert] = []


class DrugDosageResponse(BaseModel):
    disease_id: str
    disease_name: str
    icd10: Optional[str] = None
    urgency: Optional[str] = None
    age_group: Optional[str] = None
    patient_context: Dict[str, Any]
    recommended_treatments: List[TreatmentDosageItem]
    contraindicated_treatments: List[TreatmentDosageItem]
