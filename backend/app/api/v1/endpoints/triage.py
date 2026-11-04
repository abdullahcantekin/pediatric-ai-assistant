from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.patient import Patient
from app.schemas.pews_schema import PEWSCalculationRequest, PEWSCalculationResponse

router = APIRouter()


def compute_pews_score(age_months: int, req: PEWSCalculationRequest) -> int:
    score = 0

    # 1. Davranış / Nörolojik Değerlendirme
    if req.behavior == "sleeping":
        score += 1
    elif req.behavior == "irritable":
        score += 2
    elif req.behavior == "lethargic":
        score += 3

    # 2. Kardiyovasküler (Kapiller Dolum Zamanı & Nabız)
    if req.capillary_refill_seconds in [3, 4]:
        score += 1
    elif req.capillary_refill_seconds >= 5:
        score += 2

    if age_months <= 12:
        if req.heart_rate > 160 or req.heart_rate < 100:
            score += 1
        if req.heart_rate > 180 or req.heart_rate < 80:
            score += 2
    else:
        if req.heart_rate > 130 or req.heart_rate < 70:
            score += 1
        if req.heart_rate > 150 or req.heart_rate < 60:
            score += 2

    # 3. Solunum Sistemi
    if req.respiratory_effort == "mild":
        score += 1
    elif req.respiratory_effort == "moderate":
        score += 2
    elif req.respiratory_effort == "severe":
        score += 3

    if req.requires_oxygen or (req.oxygen_saturation and req.oxygen_saturation < 92):
        score += 2

    return score


@router.post("/calculate-pews", response_model=PEWSCalculationResponse, summary="Pediatrik Erken Uyarı Skoru ve Triyaj Hesapla")
async def calculate_pews(payload: PEWSCalculationRequest, db: AsyncSession = Depends(get_db)):
    # Hastanın yaşını almak için kontrol et
    res = await db.execute(select(Patient).where(Patient.id == payload.patient_id))
    patient = res.scalar_one_or_none()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID {payload.patient_id} olan hasta bulunamadı."
        )

    score = compute_pews_score(patient.age_months, payload)

    # Triyaj rengi ve aksiyon kararı
    if score <= 2:
        triage_color = "Yeşil"
        clinical_risk = "Düşük Risk"
        action = "Rutin klinik izlem ve poliklinik takibi yeterli."
    elif 3 <= score <= 5:
        triage_color = "Sarı"
        clinical_risk = "Orta Risk"
        action = "Kıdemli hekim değerlendirmesi gerekir. 30-60 dakikada bir vital bulgu takibi önerilir."
    else:
        triage_color = "Kırmızı"
        clinical_risk = "Yüksek / Kritik Risk"
        action = "Acil resüsitasyon/yoğun bakım konsültasyonu. Sürekli monitörizasyon ve acil müdahale."

    return PEWSCalculationResponse(
        patient_id=patient.id,
        pews_score=score,
        triage_color=triage_color,
        clinical_risk=clinical_risk,
        action_recommendation=action
    )