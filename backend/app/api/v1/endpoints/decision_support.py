from typing import Optional
from fastapi import APIRouter, Body, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.cds_report import CDSReport
from app.schemas.cds_schema import CDSEvaluateRequest, CDSReportResponse
from app.services.cds_engine import cds_engine

router = APIRouter()


@router.post(
    "/evaluate/{consultation_id}",
    response_model=CDSReportResponse,
    summary="Uçtan Uca Klinik Karar Destek (CDS) Değerlendirmesi Çalıştır",
)
async def evaluate_consultation_cds(
    consultation_id: int,
    payload: Optional[CDSEvaluateRequest] = Body(default=None),
    db: AsyncSession = Depends(get_db),
):
    report = await cds_engine.evaluate_consultation(
        consultation_id=consultation_id,
        db=db,
        payload=payload,
    )
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID {consultation_id} olan konsültasyon veya bağlı hasta kaydı bulunamadı.",
        )
    return CDSReportResponse(**report)


@router.get(
    "/report/{consultation_id}",
    response_model=CDSReportResponse,
    summary="Konsültasyonun En Son Klinik Karar Destek (CDS) Raporunu Getir",
)
async def get_latest_cds_report(
    consultation_id: int,
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(CDSReport)
        .where(CDSReport.consultation_id == consultation_id)
        .order_by(CDSReport.created_at.desc())
        .limit(1)
    )
    record = res.scalar_one_or_none()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Konsültasyon ID {consultation_id} için kaydedilmiş CDS raporu bulunamadı.",
        )

    payload = record.report_payload or {}
    return CDSReportResponse(
        report_id=record.id,
        consultation_id=record.consultation_id,
        created_at=record.created_at,
        **payload,
    )
