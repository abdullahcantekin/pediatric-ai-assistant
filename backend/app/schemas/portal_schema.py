from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class ApprovedMedicationItem(BaseModel):
    drug_name: str = Field(..., examples=["Azitromisin"])
    daily_dose: str = Field(..., examples=["115 mg/gün"])
    single_dose: str = Field(..., examples=["115 mg/doz"])
    doses_per_day: int = Field(default=1, ge=1, le=8)
    route: str = Field(default="Oral", examples=["Oral"])
    duration_days: Optional[str] = Field(default=None, examples=["5 gün"])
    parent_instruction: str = Field(
        ...,
        examples=["Günde 1 kez, her gün aynı saatte 115 mg olacak şekilde veriniz."],
    )


class PortalContraindicationItem(BaseModel):
    drug_name: str
    reason: str
    severity: str = "CRITICAL"


class ApproveCarePlanRequest(BaseModel):
    doctor_notes: Optional[str] = Field(
        default=None,
        description="Hekimin ebeveyne özel kullanım ve takip notu",
        examples=["Bol sıvı desteği veriniz. Ateş 38.5°C üzerine çıkarsa 6 saatte bir Parasetamol verebilirsiniz."],
    )
    custom_medications: Optional[List[ApprovedMedicationItem]] = Field(
        default=None,
        description="Opsiyonel: CDS önerileri yerine hekimin elle düzenlediği ilaç listesi",
    )
    custom_warning_signs: Optional[List[str]] = Field(
        default=None,
        description="Opsiyonel: Ebeveyne gösterilecek özel acil başvuru uyarı maddeleri",
    )
    is_published: bool = Field(
        default=True,
        description="True ise hasta/ebeveyn portalında anında yayınlanır",
    )


class ApprovedCarePlanResponse(BaseModel):
    id: int
    consultation_id: int
    patient_id: int
    doctor_notes: Optional[str] = None
    approved_medications: List[ApprovedMedicationItem] = Field(default_factory=list)
    contraindication_warnings: List[PortalContraindicationItem] = Field(default_factory=list)
    home_warning_signs: List[str] = Field(default_factory=list)
    is_published: bool
    approved_at: datetime

    class Config:
        from_attributes = True


class HomeCareLogCreate(BaseModel):
    consultation_id: Optional[int] = Field(
        default=None,
        description="Opsiyonel ilişkili konsültasyon ID'si",
    )
    log_type: Literal["temperature", "medication_given", "symptom_update"] = Field(
        ...,
        description="Kayıt türü: 'temperature', 'medication_given' veya 'symptom_update'",
        examples=["temperature"],
    )
    temperature_c: Optional[float] = Field(
        default=None,
        ge=34.0,
        le=43.0,
        description="Ölçülen vücut ısısı (°C)",
        examples=[38.4],
    )
    medication_name: Optional[str] = Field(
        default=None,
        max_length=120,
        description="Verilen ilaç adı (ör. Parasetamol)",
        examples=["Parasetamol"],
    )
    dose_slot: Optional[str] = Field(
        default=None,
        max_length=30,
        description="İlaç zaman dilimi (ör. 'Sabah', 'Öğle', 'Akşam', 'Gece')",
        examples=["Sabah"],
    )
    symptom_status: Optional[Literal["improving", "same", "worsening"]] = Field(
        default=None,
        description="Genel belirti gidişatı: 'improving', 'same', 'worsening'",
        examples=["improving"],
    )
    is_urgent_flag: bool = Field(
        default=False,
        description="Ebeveyn evde kırmızı bayrak semptomu işaretlediyse True",
    )
    parent_note: Optional[str] = Field(
        default=None,
        description="Ebeveyn gözlem notu",
        examples=["Ilık duş sonrası ateşi 37.8°C'ye geriledi, sıvı alımı iyi."],
    )


class HomeCareLogResponse(BaseModel):
    id: int
    patient_id: int
    consultation_id: Optional[int] = None
    log_type: str
    temperature_c: Optional[float] = None
    medication_name: Optional[str] = None
    dose_slot: Optional[str] = None
    symptom_status: Optional[str] = None
    is_urgent_flag: bool = False
    parent_note: Optional[str] = None
    recorded_at: datetime

    class Config:
        from_attributes = True


class PortalMessageCreate(BaseModel):
    consultation_id: Optional[int] = Field(default=None, description="Opsiyonel ilişkili konsültasyon ID'si")
    message_text: str = Field(
        ...,
        min_length=2,
        description="Ebeveynin hekime ilettiği soru veya durum güncellemesi",
        examples=["Gece öksürüğü biraz arttı, ilacı 1 saat erken verebilir miyiz?"],
    )
    is_urgent_flag: bool = Field(
        default=False,
        description="Acil dikkat gerektiren durum olarak işaretle",
    )


class DoctorReplyRequest(BaseModel):
    doctor_reply: str = Field(
        ...,
        min_length=2,
        description="Hekimin ebeveyn sorusuna yanıtı",
        examples=["İlaç saatini öne almayınız; solunumda zorlanma veya çekilme olursa acile başvurunuz."],
    )


class PortalMessageResponse(BaseModel):
    id: int
    patient_id: int
    consultation_id: Optional[int] = None
    message_text: str
    is_urgent_flag: bool = False
    doctor_reply: Optional[str] = None
    replied_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ParentMediaUploadResponse(BaseModel):
    filename: str
    file_path: str
    content_type: str
    patient_id: int
    consultation_id: int
    modality: str
    modality_subtype: Optional[str] = None
    auto_created_consultation: bool = False


class PortalPatientInfo(BaseModel):
    patient_id: int
    full_name: str
    age_months: int
    age_display: str
    gender: str
    weight_kg: Optional[float] = None
    known_allergies: List[str] = Field(default_factory=list)
    has_allergy_alert: bool = False
    chronic_conditions: Optional[str] = None


class PortalConsultationSummary(BaseModel):
    consultation_id: int
    date: datetime
    chief_complaint: Optional[str] = None
    pews_score: Optional[int] = None
    triage_color: str
    triage_status_label: str
    triage_parent_message: str
    multimodal_parent_summary: Optional[str] = None


class ParentPortalResponse(BaseModel):
    patient: PortalPatientInfo
    latest_consultation_summary: Optional[PortalConsultationSummary] = None
    approved_care_plan: Optional[ApprovedCarePlanResponse] = None
    emergency_warning_signs: List[str] = Field(default_factory=list)
    recent_home_logs: List[HomeCareLogResponse] = Field(default_factory=list)
    messages: List[PortalMessageResponse] = Field(default_factory=list)
    has_urgent_home_flag: bool = False
