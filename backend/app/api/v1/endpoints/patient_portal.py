import shutil
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.multimodal import (
    ALLOWED_AUDIO_TYPES,
    ALLOWED_IMAGE_TYPES,
    AUDIO_DIR,
    IMAGE_DIR,
)
from app.core.database import get_db
from app.models.cds_report import CDSReport
from app.models.consultation import Consultation
from app.models.multimodal_analysis import MultimodalAnalysis
from app.models.patient import Patient
from app.models.patient_portal import ApprovedCarePlan, HomeCareLog, PortalMessage
from app.schemas.portal_schema import (
    ApproveCarePlanRequest,
    ApprovedCarePlanResponse,
    ApprovedMedicationItem,
    DoctorReplyRequest,
    HomeCareLogCreate,
    HomeCareLogResponse,
    ParentMediaUploadResponse,
    ParentPortalResponse,
    PortalConsultationSummary,
    PortalContraindicationItem,
    PortalMessageCreate,
    PortalMessageResponse,
    PortalPatientInfo,
)

router = APIRouter()

DEFAULT_HOME_WARNING_SIGNS: List[str] = [
    "Nefes almada belirgin zorlanma, kaburga aralarında veya boyunda içeri çekilme görülmesi",
    "Dudaklarda, dilde veya tırnak uçlarında morarma (siyanoz) ya da solukluk",
    "Çocuğun aşırı halsizleşmesi, uyandırmada güçlük veya çevreye tepkisinin azalması",
    "Sıvı alamama, 6-8 saatten uzun süre idrar yapmama veya sürekli kusma",
    "Ateşin düşmemesi, havale (nöbet) geçirilmesi veya vücutta basmakla solmayan mor döküntüler oluşması",
]


def _format_age_display(age_months: int) -> str:
    years, months = divmod(age_months, 12)
    if years == 0:
        return f"{months} ay"
    if months == 0:
        return f"{years} yaş ({age_months} ay)"
    return f"{years} yaş {months} ay ({age_months} ay)"


def _parse_allergies(raw: Optional[str]) -> List[str]:
    if not raw:
        return []
    result: List[str] = []
    for part in raw.replace(";", ",").split(","):
        cleaned = part.strip()
        if cleaned and cleaned.lower() not in {"yok", "none", "bilinmiyor", "-"}:
            result.append(cleaned)
    return result


def _parent_friendly_triage(triage_color: str) -> tuple[str, str]:
    normalized = (triage_color or "Yeşil").strip().lower()
    if normalized in {"kırmızı", "kirmizi", "red"}:
        return (
            "Yüksek Öncelik / Yakın Tıbbi Gözlem",
            "Çocuğunuzun bulguları yakın tıbbi takip veya acil değerlendirme gerektirmektedir. "
            "Lütfen hekiminizin acil yönlendirmesine ve kontrol planına birebir uyunuz.",
        )
    if normalized in {"sarı", "sari", "yellow"}:
        return (
            "Orta Düzey / Dikkatli Evde Takip",
            "Çocuğunuzda orta düzeyde klinik bulgular mevcuttur. Hekiminizin onayladığı tedavi "
            "planını düzenli uygulayınız; belirtilerde artış olursa beklemeden başvurunuz.",
        )
    return (
        "Stabil / Rutin Evde İzlem",
        "Çocuğunuzun genel durumu stabil görünmektedir. Önerilen destek bakımını ve ilaçları "
        "düzenli uygulayıp evde izleyebilirsiniz.",
    )


def _extract_plan_from_cds(
    cds_payload: Dict[str, Any],
) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[str]]:
    """CDS raporundan ebeveyn diline sadeleştirilmiş ilaç, kontrendikasyon ve uyarı listeleri üretir."""
    medications: List[Dict[str, Any]] = []
    seen_drugs = set()
    contraindications: List[Dict[str, Any]] = []
    seen_contras = set()

    for d_rec in cds_payload.get("dosage_recommendations") or []:
        for tr in d_rec.get("recommended_treatments") or []:
            drug_name = tr.get("drug_name")
            if not drug_name or drug_name in seen_drugs:
                continue
            seen_drugs.add(drug_name)

            dos = tr.get("dosage") or {}
            doses_per_day = int(dos.get("doses_per_day") or 1)
            route = tr.get("route") or "Oral"
            duration = tr.get("duration_days")

            if dos.get("calculation_type") == "fixed":
                daily_str = dos.get("fixed_instruction") or "Sabit doz"
                single_str = daily_str
                instruction = f"{route} yoluyla: {daily_str}."
            else:
                unit = dos.get("unit") or "mg"
                d_min, d_max = dos.get("daily_dose_min"), dos.get("daily_dose_max")
                s_min, s_max = dos.get("single_dose_min"), dos.get("single_dose_max")
                daily_str = f"{d_min:g}-{d_max:g} {unit}/gün" if d_min != d_max else f"{d_min:g} {unit}/gün"
                single_str = f"{s_min:g}-{s_max:g} {unit}/doz" if s_min != s_max else f"{s_min:g} {unit}/doz"
                interval_hours = max(1, round(24 / max(doses_per_day, 1)))
                instruction = (
                    f"{route} yoluyla günde {doses_per_day} kez (yaklaşık {interval_hours} saatte bir), "
                    f"her seferinde {single_str} veriniz."
                )
                if duration:
                    instruction += f" Önerilen süre: {duration}."

            medications.append(
                ApprovedMedicationItem(
                    drug_name=drug_name,
                    daily_dose=daily_str,
                    single_dose=single_str,
                    doses_per_day=doses_per_day,
                    route=route,
                    duration_days=duration,
                    parent_instruction=instruction,
                ).model_dump()
            )

        for ctr in d_rec.get("contraindicated_treatments") or []:
            drug_name = ctr.get("drug_name")
            if not drug_name or drug_name in seen_contras:
                continue
            seen_contras.add(drug_name)
            alerts = ctr.get("contraindication_alerts") or []
            reason = (
                "; ".join(f"{a.get('title')}: {a.get('reason')}" for a in alerts)
                if alerts
                else "Çocuğunuzun yaşı veya alerjisi nedeniyle kullanılmamalıdır."
            )
            contraindications.append(
                PortalContraindicationItem(
                    drug_name=drug_name,
                    reason=reason,
                    severity=alerts[0].get("severity", "CRITICAL") if alerts else "CRITICAL",
                ).model_dump()
            )

    warning_signs = list(DEFAULT_HOME_WARNING_SIGNS)
    for rf in cds_payload.get("red_flags") or []:
        if rf.get("category") == "HYPOXIA":
            msg = "Oksijen düşüklüğü bulguları (hızlı solunum, inleme, morarma) gelişirse vakit kaybetmeden acile başvurunuz."
            if msg not in warning_signs:
                warning_signs.insert(0, msg)

    return medications, contraindications, warning_signs


@router.post(
    "/approve-plan/{consultation_id}",
    response_model=ApprovedCarePlanResponse,
    summary="Hekim Onay Ucu: CDS Raporundan Onaylı Bakım Planı Oluştur ve Yayınla",
)
async def approve_care_plan(
    consultation_id: int,
    payload: Optional[ApproveCarePlanRequest] = Body(default=None),
    db: AsyncSession = Depends(get_db),
):
    req = payload or ApproveCarePlanRequest()

    c_res = await db.execute(select(Consultation).where(Consultation.id == consultation_id))
    consultation = c_res.scalar_one_or_none()
    if not consultation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID {consultation_id} olan konsültasyon bulunamadı.",
        )

    r_res = await db.execute(
        select(CDSReport)
        .where(CDSReport.consultation_id == consultation_id)
        .order_by(CDSReport.created_at.desc(), CDSReport.id.desc())
        .limit(1)
    )
    cds_report = r_res.scalar_one_or_none()

    if not cds_report and not req.custom_medications and not req.doctor_notes:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"Konsültasyon ID {consultation_id} için CDS raporu bulunamadı. "
                "Önce /api/v1/cds/evaluate/{consultation_id} çalıştırın veya custom_medications/doctor_notes gönderin."
            ),
        )

    meds, contras, warnings = (
        _extract_plan_from_cds(cds_report.report_payload or {})
        if cds_report
        else ([], [], list(DEFAULT_HOME_WARNING_SIGNS))
    )

    if req.custom_medications is not None:
        meds = [m.model_dump() for m in req.custom_medications]
    if req.custom_warning_signs is not None:
        warnings = req.custom_warning_signs

    existing_res = await db.execute(
        select(ApprovedCarePlan).where(ApprovedCarePlan.consultation_id == consultation_id)
    )
    plan = existing_res.scalar_one_or_none()

    if plan:
        plan.doctor_notes = req.doctor_notes if req.doctor_notes is not None else plan.doctor_notes
        plan.approved_medications = meds
        plan.contraindication_warnings = contras
        plan.home_warning_signs = warnings
        plan.is_published = req.is_published
        plan.approved_at = datetime.utcnow()
    else:
        plan = ApprovedCarePlan(
            consultation_id=consultation.id,
            patient_id=consultation.patient_id,
            doctor_notes=req.doctor_notes
            or "İlaçları belirtilen dozlarda düzenli uygulayınız; belirtilerde kötüleşme olursa acil servise başvurunuz.",
            approved_medications=meds,
            contraindication_warnings=contras,
            home_warning_signs=warnings,
            is_published=req.is_published,
        )
        db.add(plan)

    await db.commit()
    await db.refresh(plan)
    return plan


@router.get(
    "/{patient_id}",
    response_model=ParentPortalResponse,
    summary="Hasta / Ebeveyn Portalı Ana Görünümü",
)
async def get_parent_portal(patient_id: int, db: AsyncSession = Depends(get_db)):
    p_res = await db.execute(select(Patient).where(Patient.id == patient_id))
    patient = p_res.scalar_one_or_none()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID {patient_id} olan hasta bulunamadı.",
        )

    allergies = _parse_allergies(patient.known_allergies)
    patient_info = PortalPatientInfo(
        patient_id=patient.id,
        full_name=f"{patient.first_name} {patient.last_name}",
        age_months=patient.age_months,
        age_display=_format_age_display(patient.age_months),
        gender=patient.gender,
        weight_kg=patient.weight_kg,
        known_allergies=allergies,
        has_allergy_alert=len(allergies) > 0,
        chronic_conditions=patient.chronic_conditions,
    )

    # Son konsültasyon
    c_res = await db.execute(
        select(Consultation)
        .where(Consultation.patient_id == patient_id)
        .order_by(Consultation.created_at.desc(), Consultation.id.desc())
        .limit(1)
    )
    latest_consult = c_res.scalar_one_or_none()

    consult_summary: Optional[PortalConsultationSummary] = None
    if latest_consult:
        triage_color = latest_consult.triage_color or "Yeşil"
        status_label, parent_msg = _parent_friendly_triage(triage_color)

        mm_res = await db.execute(
            select(MultimodalAnalysis)
            .where(MultimodalAnalysis.consultation_id == latest_consult.id)
            .order_by(MultimodalAnalysis.created_at.desc())
            .limit(1)
        )
        mm_rec = mm_res.scalar_one_or_none()
        mm_parent_summary = None
        if mm_rec:
            parts = []
            if mm_rec.audio_files_count > 0:
                parts.append(f"{mm_rec.audio_files_count} adet solunum/öksürük ses kaydı ön değerlendirmeye alındı.")
            if mm_rec.image_files_count > 0:
                parts.append(f"{mm_rec.image_files_count} adet klinik görsel doktor incelemesine eklendi.")
            mm_parent_summary = " ".join(parts) if parts else None

        consult_summary = PortalConsultationSummary(
            consultation_id=latest_consult.id,
            date=latest_consult.created_at,
            chief_complaint=latest_consult.chief_complaint,
            pews_score=latest_consult.pews_score,
            triage_color=triage_color,
            triage_status_label=status_label,
            triage_parent_message=parent_msg,
            multimodal_parent_summary=mm_parent_summary,
        )

    # Yayınlanmış en son onaylı bakım planı
    plan_res = await db.execute(
        select(ApprovedCarePlan)
        .where(
            ApprovedCarePlan.patient_id == patient_id,
            ApprovedCarePlan.is_published.is_(True),
        )
        .order_by(ApprovedCarePlan.approved_at.desc(), ApprovedCarePlan.id.desc())
        .limit(1)
    )
    care_plan = plan_res.scalar_one_or_none()

    warning_signs = (
        list(care_plan.home_warning_signs)
        if care_plan and care_plan.home_warning_signs
        else list(DEFAULT_HOME_WARNING_SIGNS)
    )

    # Son 10 evde takip kaydı
    logs_res = await db.execute(
        select(HomeCareLog)
        .where(HomeCareLog.patient_id == patient_id)
        .order_by(HomeCareLog.recorded_at.desc(), HomeCareLog.id.desc())
        .limit(10)
    )
    recent_logs = list(logs_res.scalars().all())

    # Son 20 ebeveyn-hekim mesajı
    msg_res = await db.execute(
        select(PortalMessage)
        .where(PortalMessage.patient_id == patient_id)
        .order_by(PortalMessage.created_at.desc(), PortalMessage.id.desc())
        .limit(20)
    )
    messages = list(msg_res.scalars().all())

    has_urgent_flag = any(bool(lg.is_urgent_flag) for lg in recent_logs) or any(
        bool(m.is_urgent_flag) and not m.doctor_reply for m in messages
    )

    return ParentPortalResponse(
        patient=patient_info,
        latest_consultation_summary=consult_summary,
        approved_care_plan=care_plan,
        emergency_warning_signs=warning_signs,
        recent_home_logs=recent_logs,
        messages=messages,
        has_urgent_home_flag=has_urgent_flag,
    )


@router.post(
    "/{patient_id}/home-logs",
    response_model=HomeCareLogResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ebeveyn Evde Takip Kaydı Ekle (Ateş / İlaç / Belirti)",
)
async def create_home_care_log(
    patient_id: int,
    payload: HomeCareLogCreate,
    db: AsyncSession = Depends(get_db),
):
    p_res = await db.execute(select(Patient).where(Patient.id == patient_id))
    if not p_res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID {patient_id} olan hasta bulunamadı.",
        )

    log_entry = HomeCareLog(
        patient_id=patient_id,
        consultation_id=payload.consultation_id,
        log_type=payload.log_type,
        temperature_c=payload.temperature_c,
        medication_name=payload.medication_name,
        dose_slot=payload.dose_slot,
        symptom_status=payload.symptom_status,
        is_urgent_flag=payload.is_urgent_flag,
        parent_note=payload.parent_note,
    )
    db.add(log_entry)
    await db.commit()
    await db.refresh(log_entry)
    return log_entry


@router.get(
    "/{patient_id}/home-logs",
    response_model=List[HomeCareLogResponse],
    summary="Hastanın Evde Takip Kayıtlarını Listele",
)
async def list_home_care_logs(
    patient_id: int,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    p_res = await db.execute(select(Patient).where(Patient.id == patient_id))
    if not p_res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID {patient_id} olan hasta bulunamadı.",
        )

    res = await db.execute(
        select(HomeCareLog)
        .where(HomeCareLog.patient_id == patient_id)
        .order_by(HomeCareLog.recorded_at.desc(), HomeCareLog.id.desc())
        .limit(min(max(limit, 1), 100))
    )
    return list(res.scalars().all())


@router.post(
    "/{patient_id}/upload-media",
    response_model=ParentMediaUploadResponse,
    summary="Ebeveyn Ön Muayene Medya Yükleme (Ses / Döküntü Fotoğrafı / Röntgen)",
)
async def parent_upload_media(
    patient_id: int,
    modality_subtype: str = Form(
        "clinical_photo",
        description="Görsel ise 'clinical_photo' (döküntü/boğaz) veya 'radiology' (röntgen/MR); ses ise 'audio'",
    ),
    file: UploadFile = File(..., description="Ses (WAV/MP3) veya görsel (JPEG/PNG/WEBP)"),
    db: AsyncSession = Depends(get_db),
):
    p_res = await db.execute(select(Patient).where(Patient.id == patient_id))
    if not p_res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID {patient_id} olan hasta bulunamadı.",
        )

    is_audio = file.content_type in ALLOWED_AUDIO_TYPES
    is_image = file.content_type in ALLOWED_IMAGE_TYPES
    if not is_audio and not is_image:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Desteklenmeyen dosya formatı: {file.content_type}. WAV/MP3 veya JPEG/PNG/WEBP yükleyiniz.",
        )

    # Aktif (en son) konsültasyonu bul; yoksa otomatik ön muayene konsültasyonu oluştur
    c_res = await db.execute(
        select(Consultation)
        .where(Consultation.patient_id == patient_id)
        .order_by(Consultation.created_at.desc(), Consultation.id.desc())
        .limit(1)
    )
    consultation = c_res.scalar_one_or_none()
    auto_created = False
    if consultation is None:
        consultation = Consultation(
            patient_id=patient_id,
            chief_complaint="Ebeveyn portalından ön muayene medya paylaşımı",
            clinical_notes="Ebeveyn tarafından yüklenen dosya ile otomatik oluşturuldu.",
            pews_score=0,
            triage_color="Yeşil",
        )
        db.add(consultation)
        await db.commit()
        await db.refresh(consultation)
        auto_created = True

    subtype = modality_subtype.strip().lower()
    if is_audio:
        modality = "audio"
        resolved_subtype = "audio"
        safe_filename = f"consultation_{consultation.id}_{file.filename}"
        file_path = AUDIO_DIR / safe_filename
    else:
        modality = "image"
        resolved_subtype = "radiology" if subtype == "radiology" else "clinical_photo"
        prefix = (
            f"consultation_{consultation.id}_radiology_"
            if resolved_subtype == "radiology"
            else f"consultation_{consultation.id}_"
        )
        safe_filename = f"{prefix}{file.filename}"
        file_path = IMAGE_DIR / safe_filename

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return ParentMediaUploadResponse(
        filename=safe_filename,
        file_path=str(file_path),
        content_type=file.content_type,
        patient_id=patient_id,
        consultation_id=consultation.id,
        modality=modality,
        modality_subtype=resolved_subtype,
        auto_created_consultation=auto_created,
    )


@router.post(
    "/{patient_id}/messages",
    response_model=PortalMessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ebeveynden Hekime Soru / Durum Mesajı Gönder",
)
async def create_portal_message(
    patient_id: int,
    payload: PortalMessageCreate,
    db: AsyncSession = Depends(get_db),
):
    p_res = await db.execute(select(Patient).where(Patient.id == patient_id))
    if not p_res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID {patient_id} olan hasta bulunamadı.",
        )

    msg = PortalMessage(
        patient_id=patient_id,
        consultation_id=payload.consultation_id,
        message_text=payload.message_text,
        is_urgent_flag=payload.is_urgent_flag,
    )
    db.add(msg)
    await db.commit()
    await db.refresh(msg)
    return msg


@router.get(
    "/{patient_id}/messages",
    response_model=List[PortalMessageResponse],
    summary="Hastanın Ebeveyn-Hekim Mesajlarını Listele",
)
async def list_portal_messages(
    patient_id: int,
    db: AsyncSession = Depends(get_db),
):
    p_res = await db.execute(select(Patient).where(Patient.id == patient_id))
    if not p_res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID {patient_id} olan hasta bulunamadı.",
        )

    res = await db.execute(
        select(PortalMessage)
        .where(PortalMessage.patient_id == patient_id)
        .order_by(PortalMessage.created_at.desc(), PortalMessage.id.desc())
        .limit(50)
    )
    return list(res.scalars().all())


@router.post(
    "/messages/{message_id}/reply",
    response_model=PortalMessageResponse,
    summary="Hekim Yanıtı Gönder",
)
async def reply_portal_message(
    message_id: int,
    payload: DoctorReplyRequest,
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(PortalMessage).where(PortalMessage.id == message_id))
    msg = res.scalar_one_or_none()
    if not msg:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID {message_id} olan mesaj bulunamadı.",
        )

    msg.doctor_reply = payload.doctor_reply
    msg.replied_at = datetime.utcnow()
    await db.commit()
    await db.refresh(msg)
    return msg
