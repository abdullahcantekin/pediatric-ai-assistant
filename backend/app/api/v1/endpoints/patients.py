from typing import Dict, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.cds_report import CDSReport
from app.models.consultation import Consultation
from app.models.patient import Patient
from app.models.patient_portal import HomeCareLog, PortalMessage
from app.schemas.patient_schema import (
    PEWSTrendPoint,
    PatientClinicalTimelineResponse,
    PatientCreate,
    PatientResponse,
    SafetyBannerInfo,
    TimelineCDSSummary,
    TimelineConsultationItem,
)

router = APIRouter()


@router.post("/", response_model=PatientResponse, status_code=status.HTTP_201_CREATED, summary="Yeni Hasta Kaydı")
async def create_patient(payload: PatientCreate, db: AsyncSession = Depends(get_db)):
    patient = Patient(**payload.model_dump())
    db.add(patient)
    await db.commit()
    await db.refresh(patient)
    return patient


@router.get("/", response_model=List[PatientResponse], summary="Kayıtlı Hastaları Listele")
async def list_patients(skip: int = 0, limit: int = 50, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Patient).offset(skip).limit(limit))
    patients = list(result.scalars().all())
    if not patients:
        return []

    patient_ids = [p.id for p in patients]
    urgent_log_res = await db.execute(
        select(HomeCareLog.patient_id)
        .where(HomeCareLog.patient_id.in_(patient_ids), HomeCareLog.is_urgent_flag.is_(True))
        .distinct()
    )
    urgent_msg_res = await db.execute(
        select(PortalMessage.patient_id)
        .where(
            PortalMessage.patient_id.in_(patient_ids),
            PortalMessage.is_urgent_flag.is_(True),
            PortalMessage.doctor_reply.is_(None),
        )
        .distinct()
    )
    urgent_ids = set(urgent_log_res.scalars().all()) | set(urgent_msg_res.scalars().all())

    return [
        PatientResponse.model_validate(p).model_copy(
            update={"has_urgent_home_flag": p.id in urgent_ids}
        )
        for p in patients
    ]


@router.get("/{patient_id}", response_model=PatientResponse, summary="Hasta Detayı Getir")
async def get_patient(patient_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Patient).where(Patient.id == patient_id))
    patient = result.scalar_one_or_none()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID {patient_id} olan hasta bulunamadı."
        )
    return patient


def _format_pediatric_age(age_months: int) -> str:
    years, months = divmod(age_months, 12)
    if years == 0:
        return f"{months} ay"
    if months == 0:
        return f"{years} yaş ({age_months} ay)"
    return f"{years} yaş {months} ay ({age_months} ay)"


def _parse_patient_allergies(raw: str | None) -> List[str]:
    if not raw:
        return []
    items: List[str] = []
    for part in raw.replace(";", ",").split(","):
        cleaned = part.strip()
        if cleaned and cleaned.lower() not in {"yok", "none", "bilinmiyor", "-"}:
            items.append(cleaned)
    return items


@router.get(
    "/{patient_id}/clinical-timeline",
    response_model=PatientClinicalTimelineResponse,
    summary="Hasta Güvenlik Şeridi, Geçmiş Muayeneler ve PEWS Trend Özeti",
)
async def get_patient_clinical_timeline(patient_id: int, db: AsyncSession = Depends(get_db)):
    p_res = await db.execute(select(Patient).where(Patient.id == patient_id))
    patient = p_res.scalar_one_or_none()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID {patient_id} olan hasta bulunamadı.",
        )

    c_res = await db.execute(
        select(Consultation)
        .where(Consultation.patient_id == patient_id)
        .order_by(Consultation.created_at.asc(), Consultation.id.asc())
    )
    consultations = list(c_res.scalars().all())

    # Hastaya ait tüm CDS raporlarını çekip her konsültasyonun en son raporunu eşle
    r_res = await db.execute(
        select(CDSReport)
        .where(CDSReport.patient_id == patient_id)
        .order_by(CDSReport.created_at.asc(), CDSReport.id.asc())
    )
    latest_report_by_consult: Dict[int, CDSReport] = {}
    for rep in r_res.scalars().all():
        latest_report_by_consult[rep.consultation_id] = rep

    # Ebeveyn acil dikkat bayrağı kontrolü (evde kırmızı bayrak veya yanıtlanmamış acil mesaj)
    urgent_log = await db.execute(
        select(HomeCareLog.id)
        .where(HomeCareLog.patient_id == patient_id, HomeCareLog.is_urgent_flag.is_(True))
        .limit(1)
    )
    urgent_msg = await db.execute(
        select(PortalMessage.id)
        .where(
            PortalMessage.patient_id == patient_id,
            PortalMessage.is_urgent_flag.is_(True),
            PortalMessage.doctor_reply.is_(None),
        )
        .limit(1)
    )
    has_urgent_home_flag = (
        urgent_log.scalar_one_or_none() is not None
        or urgent_msg.scalar_one_or_none() is not None
    )

    allergies = _parse_patient_allergies(patient.known_allergies)
    safety_banner = SafetyBannerInfo(
        patient_id=patient.id,
        full_name=f"{patient.first_name} {patient.last_name}",
        age_months=patient.age_months,
        age_display=_format_pediatric_age(patient.age_months),
        gender=patient.gender,
        weight_kg=patient.weight_kg,
        height_cm=patient.height_cm,
        known_allergies=allergies,
        has_allergy_alert=len(allergies) > 0,
        has_urgent_home_flag=has_urgent_home_flag,
        chronic_conditions=patient.chronic_conditions,
    )

    pews_trend: List[PEWSTrendPoint] = []
    timeline_items: List[TimelineConsultationItem] = []

    for c in consultations:
        score = c.pews_score if c.pews_score is not None else 0
        color = c.triage_color or "Yeşil"
        pews_trend.append(
            PEWSTrendPoint(
                consultation_id=c.id,
                recorded_at=c.created_at,
                pews_score=score,
                triage_color=color,
            )
        )

        cds_summary = None
        rep = latest_report_by_consult.get(c.id)
        if rep:
            payload = rep.report_payload or {}
            diffs = payload.get("differential_diagnoses") or []
            top_dx = diffs[0].get("disease_name") if diffs else None
            red_flags = payload.get("red_flags") or []
            cds_summary = TimelineCDSSummary(
                report_id=rep.id,
                pews_score=rep.pews_score,
                triage_color=rep.triage_color,
                clinical_risk=rep.clinical_risk,
                top_diagnosis=top_dx,
                red_flags_count=len(red_flags),
                created_at=rep.created_at,
            )

        timeline_items.append(
            TimelineConsultationItem(
                consultation_id=c.id,
                created_at=c.created_at,
                chief_complaint=c.chief_complaint,
                clinical_notes=c.clinical_notes,
                pews_score=c.pews_score,
                triage_color=color,
                latest_cds_summary=cds_summary,
            )
        )

    if len(pews_trend) < 2:
        trend_direction = "insufficient_data"
    else:
        delta = pews_trend[-1].pews_score - pews_trend[-2].pews_score
        if delta > 0:
            trend_direction = "worsening"
        elif delta < 0:
            trend_direction = "improving"
        else:
            trend_direction = "stable"

    return PatientClinicalTimelineResponse(
        safety_banner=safety_banner,
        total_consultations=len(consultations),
        pews_trend_direction=trend_direction,
        pews_trend=pews_trend,
        consultations=timeline_items,
    )