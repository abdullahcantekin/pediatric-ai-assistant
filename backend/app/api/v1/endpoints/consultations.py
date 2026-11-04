from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.consultation import Consultation
from app.models.patient import Patient
from app.schemas.consultation_schema import ConsultationCreate, ConsultationResponse

router = APIRouter()


@router.post("/", response_model=ConsultationResponse, status_code=status.HTTP_201_CREATED, summary="Yeni Muayene Kaydı Aç")
async def create_consultation(payload: ConsultationCreate, db: AsyncSession = Depends(get_db)):
    patient_res = await db.execute(select(Patient).where(Patient.id == payload.patient_id))
    if not patient_res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID {payload.patient_id} olan hasta bulunamadığı için muayene açılamaz."
        )

    consultation = Consultation(**payload.model_dump())
    db.add(consultation)
    await db.commit()
    await db.refresh(consultation)
    return consultation


@router.get("/patient/{patient_id}", response_model=List[ConsultationResponse], summary="Hastanın Geçmiş Muayenelerini Listele")
async def get_patient_consultations(patient_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Consultation).where(Consultation.patient_id == patient_id).order_by(Consultation.created_at.desc())
    )
    return result.scalars().all()