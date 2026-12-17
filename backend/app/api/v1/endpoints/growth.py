from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.patient import Patient
from app.services.growth_vaccine_service import evaluate_growth_and_vaccines

router = APIRouter()


@router.get(
    "/patients/{patient_id}/summary",
    summary="WHO / Neyzi Büyüme Persentili ve T.C. Sağlık Bakanlığı Aşı Takvimi Özeti",
)
async def get_patient_growth_and_vaccine_summary(
    patient_id: int,
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Patient).where(Patient.id == patient_id))
    patient = res.scalar_one_or_none()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID {patient_id} olan hasta bulunamadı.",
        )

    summary = evaluate_growth_and_vaccines(
        age_months=patient.age_months,
        gender=patient.gender,
        weight_kg=patient.weight_kg,
        height_cm=patient.height_cm,
    )
    return {
        "patient_id": patient.id,
        "full_name": f"{patient.first_name} {patient.last_name}",
        **summary,
    }
