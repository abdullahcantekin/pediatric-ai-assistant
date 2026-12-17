from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.fhir_exporter import build_patient_fhir_bundle

router = APIRouter()


@router.get(
    "/patients/{patient_id}/bundle",
    summary="HL7 FHIR R4 Bundle Dışa Aktarımı (Patient + Observation + MedicationRequest)",
)
async def export_patient_fhir_bundle(
    patient_id: int,
    db: AsyncSession = Depends(get_db),
):
    bundle = await build_patient_fhir_bundle(patient_id=patient_id, db=db)
    if not bundle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID {patient_id} olan hasta bulunamadığı için FHIR R4 Bundle üretilemedi.",
        )
    return bundle
