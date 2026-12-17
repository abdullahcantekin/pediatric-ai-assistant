import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.cds_report import CDSReport
from app.models.consultation import Consultation
from app.models.patient import Patient
from app.models.patient_portal import ApprovedCarePlan


def _fhir_gender(raw: Optional[str]) -> str:
    val = (raw or "").strip().lower()
    if val in {"erkek", "male", "m"}:
        return "male"
    if val in {"kız", "kiz", "kadın", "kadin", "female", "f"}:
        return "female"
    return "unknown"


def _approx_birthdate(age_months: int) -> str:
    approx_days = int(round(age_months * 30.4375))
    dob = datetime.now(timezone.utc) - timedelta(days=approx_days)
    return dob.strftime("%Y-%m-%d")


def _extract_vitals_from_soap(soap_objective: str) -> Dict[str, float]:
    """SOAP Objective metninde kayıtlı canlı vital değerleri (Nabız, Solunum, SpO2) yakalar."""
    found: Dict[str, float] = {}
    if not soap_objective:
        return found
    m_hr = re.search(r"Nabız\s+(\d+(?:\.\d+)?)\s*/dk", soap_objective)
    if m_hr:
        found["heart_rate"] = float(m_hr.group(1))
    m_rr = re.search(r"Solunum\s+(\d+(?:\.\d+)?)\s*/dk", soap_objective)
    if m_rr:
        found["respiratory_rate"] = float(m_rr.group(1))
    m_spo2 = re.search(r"SpO2\s*%(\d+(?:\.\d+)?)", soap_objective)
    if m_spo2:
        found["oxygen_saturation"] = float(m_spo2.group(1))
    return found


def _make_observation(
    obs_id: str,
    patient_ref: str,
    loinc_code: str,
    display: str,
    value: float,
    unit: str,
    ucum_code: str,
    effective_iso: str,
    note_text: Optional[str] = None,
) -> Dict[str, Any]:
    resource: Dict[str, Any] = {
        "resourceType": "Observation",
        "id": obs_id,
        "status": "final",
        "category": [
            {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                        "code": "vital-signs",
                        "display": "Vital Signs",
                    }
                ]
            }
        ],
        "code": {
            "coding": [
                {
                    "system": "http://loinc.org",
                    "code": loinc_code,
                    "display": display,
                }
            ],
            "text": display,
        },
        "subject": {"reference": patient_ref},
        "effectiveDateTime": effective_iso,
        "valueQuantity": {
            "value": value,
            "unit": unit,
            "system": "http://unitsofmeasure.org",
            "code": ucum_code,
        },
    }
    if note_text:
        resource["note"] = [{"text": note_text}]
    return resource


async def build_patient_fhir_bundle(
    patient_id: int,
    db: AsyncSession,
) -> Optional[Dict[str, Any]]:
    """
    Seçili pediatrik hastanın verilerini, son vital/PEWS gözlemlerini ve onaylı/önerilen
    reçetesini uluslararası HL7 FHIR R4 Bundle (collection) formatında döndürür.
    """
    p_res = await db.execute(select(Patient).where(Patient.id == patient_id))
    patient = p_res.scalar_one_or_none()
    if not patient:
        return None

    c_res = await db.execute(
        select(Consultation)
        .where(Consultation.patient_id == patient_id)
        .order_by(Consultation.created_at.desc(), Consultation.id.desc())
        .limit(1)
    )
    latest_consult = c_res.scalar_one_or_none()

    r_res = await db.execute(
        select(CDSReport)
        .where(CDSReport.patient_id == patient_id)
        .order_by(CDSReport.created_at.desc(), CDSReport.id.desc())
        .limit(1)
    )
    latest_cds = r_res.scalar_one_or_none()

    plan_res = await db.execute(
        select(ApprovedCarePlan)
        .where(ApprovedCarePlan.patient_id == patient_id)
        .order_by(ApprovedCarePlan.approved_at.desc(), ApprovedCarePlan.id.desc())
        .limit(1)
    )
    latest_plan = plan_res.scalar_one_or_none()

    now_iso = datetime.now(timezone.utc).isoformat()
    effective_iso = (
        latest_consult.created_at.isoformat() if latest_consult and latest_consult.created_at else now_iso
    )
    patient_ref = f"Patient/patient-{patient.id}"
    entries: List[Dict[str, Any]] = []

    # 1. Patient Kaynağı
    patient_resource: Dict[str, Any] = {
        "resourceType": "Patient",
        "id": f"patient-{patient.id}",
        "identifier": [
            {
                "system": "urn:pediatric-ai-cdss:patient-id",
                "value": str(patient.id),
            }
        ],
        "active": True,
        "name": [
            {
                "use": "official",
                "family": patient.last_name,
                "given": [patient.first_name],
                "text": f"{patient.first_name} {patient.last_name}",
            }
        ],
        "gender": _fhir_gender(patient.gender),
        "birthDate": _approx_birthdate(patient.age_months),
        "extension": [
            {
                "url": "http://pediatric-ai-cdss.local/fhir/StructureDefinition/age-months",
                "valueInteger": patient.age_months,
            },
            {
                "url": "http://pediatric-ai-cdss.local/fhir/StructureDefinition/known-allergies",
                "valueString": patient.known_allergies or "Yok",
            },
        ],
    }
    entries.append({"fullUrl": f"urn:uuid:patient-{patient.id}", "resource": patient_resource})

    # 2. Observation Kaynakları (Kilo, Boy, PEWS, Vital Bulgular)
    if patient.weight_kg is not None:
        obs_w = _make_observation(
            obs_id=f"obs-weight-{patient.id}",
            patient_ref=patient_ref,
            loinc_code="29463-7",
            display="Body weight",
            value=round(float(patient.weight_kg), 2),
            unit="kg",
            ucum_code="kg",
            effective_iso=effective_iso,
        )
        entries.append({"fullUrl": f"urn:uuid:obs-weight-{patient.id}", "resource": obs_w})

    if patient.height_cm is not None:
        obs_h = _make_observation(
            obs_id=f"obs-height-{patient.id}",
            patient_ref=patient_ref,
            loinc_code="8302-2",
            display="Body height",
            value=round(float(patient.height_cm), 1),
            unit="cm",
            ucum_code="cm",
            effective_iso=effective_iso,
        )
        entries.append({"fullUrl": f"urn:uuid:obs-height-{patient.id}", "resource": obs_h})

    if latest_consult is not None:
        pews_val = float(latest_consult.pews_score if latest_consult.pews_score is not None else 0)
        obs_pews = _make_observation(
            obs_id=f"obs-pews-{latest_consult.id}",
            patient_ref=patient_ref,
            loinc_code="9269-2",
            display="Pediatric Early Warning Score (PEWS)",
            value=pews_val,
            unit="{score}",
            ucum_code="{score}",
            effective_iso=effective_iso,
            note_text=f"Triyaj Kodu: {latest_consult.triage_color or 'Yeşil'} | Şikayet: {latest_consult.chief_complaint or ''}",
        )
        entries.append({"fullUrl": f"urn:uuid:obs-pews-{latest_consult.id}", "resource": obs_pews})

    # Son CDS raporundan vital bulgular (varsa)
    if latest_cds and isinstance(latest_cds.report_payload, dict):
        soap_obj = ((latest_cds.report_payload.get("soap_note") or {}).get("objective")) or ""
        vitals = _extract_vitals_from_soap(soap_obj)
        if "heart_rate" in vitals:
            entries.append(
                {
                    "fullUrl": f"urn:uuid:obs-hr-{latest_cds.id}",
                    "resource": _make_observation(
                        obs_id=f"obs-hr-{latest_cds.id}",
                        patient_ref=patient_ref,
                        loinc_code="8867-4",
                        display="Heart rate",
                        value=vitals["heart_rate"],
                        unit="beats/minute",
                        ucum_code="/min",
                        effective_iso=effective_iso,
                    ),
                }
            )
        if "respiratory_rate" in vitals:
            entries.append(
                {
                    "fullUrl": f"urn:uuid:obs-rr-{latest_cds.id}",
                    "resource": _make_observation(
                        obs_id=f"obs-rr-{latest_cds.id}",
                        patient_ref=patient_ref,
                        loinc_code="9279-1",
                        display="Respiratory rate",
                        value=vitals["respiratory_rate"],
                        unit="breaths/minute",
                        ucum_code="/min",
                        effective_iso=effective_iso,
                    ),
                }
            )
        if "oxygen_saturation" in vitals:
            entries.append(
                {
                    "fullUrl": f"urn:uuid:obs-spo2-{latest_cds.id}",
                    "resource": _make_observation(
                        obs_id=f"obs-spo2-{latest_cds.id}",
                        patient_ref=patient_ref,
                        loinc_code="59408-5",
                        display="Oxygen saturation in Arterial blood by Pulse oximetry",
                        value=vitals["oxygen_saturation"],
                        unit="%",
                        ucum_code="%",
                        effective_iso=effective_iso,
                    ),
                }
            )

    # 3. MedicationRequest Kaynakları (Öncelik: Onaylı Bakım Planı -> yoksa son CDS önerileri)
    med_items: List[Dict[str, Any]] = []
    if latest_plan and latest_plan.approved_medications:
        for idx, med in enumerate(latest_plan.approved_medications, start=1):
            med_items.append(
                {
                    "id": f"medreq-plan-{latest_plan.id}-{idx}",
                    "drug_name": med.get("drug_name", "Bilinmeyen Etken Madde"),
                    "dosage_text": med.get("parent_instruction") or f"{med.get('daily_dose', '')} ({med.get('route', 'Oral')})",
                    "route": med.get("route", "Oral"),
                    "authored_on": latest_plan.approved_at.isoformat() if latest_plan.approved_at else now_iso,
                    "intent": "order",
                }
            )
    elif latest_cds and isinstance(latest_cds.report_payload, dict):
        idx = 1
        for d_rec in latest_cds.report_payload.get("dosage_recommendations") or []:
            for tr in d_rec.get("recommended_treatments") or []:
                dos = tr.get("dosage") or {}
                txt = (
                    dos.get("fixed_instruction")
                    if dos.get("calculation_type") == "fixed"
                    else f"{dos.get('daily_dose_min')}-{dos.get('daily_dose_max')} {dos.get('unit', 'mg')}/gün ({dos.get('doses_per_day', 1)}x/gün)"
                )
                med_items.append(
                    {
                        "id": f"medreq-cds-{latest_cds.id}-{idx}",
                        "drug_name": tr.get("drug_name", "Bilinmeyen Etken Madde"),
                        "dosage_text": f"{txt} — {tr.get('notes', '')}".strip(" —"),
                        "route": tr.get("route", "Oral"),
                        "authored_on": latest_cds.created_at.isoformat() if latest_cds.created_at else now_iso,
                        "intent": "proposal",
                    }
                )
                idx += 1

    for med in med_items:
        med_req: Dict[str, Any] = {
            "resourceType": "MedicationRequest",
            "id": med["id"],
            "status": "active",
            "intent": med["intent"],
            "medicationCodeableConcept": {
                "text": med["drug_name"],
            },
            "subject": {"reference": patient_ref},
            "authoredOn": med["authored_on"],
            "dosageInstruction": [
                {
                    "text": med["dosage_text"],
                    "route": {"text": med["route"]},
                }
            ],
        }
        entries.append({"fullUrl": f"urn:uuid:{med['id']}", "resource": med_req})

    return {
        "resourceType": "Bundle",
        "id": f"pediatric-cdss-bundle-patient-{patient.id}",
        "meta": {
            "lastUpdated": now_iso,
            "profile": ["http://hl7.org/fhir/StructureDefinition/Bundle"],
        },
        "type": "collection",
        "timestamp": now_iso,
        "total": len(entries),
        "entry": entries,
    }
