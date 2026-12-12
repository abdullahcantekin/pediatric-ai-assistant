from datetime import datetime, timedelta
from typing import Any, Dict, List
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.consultation import Consultation
from app.models.patient import Patient
from app.models.patient_portal import ApprovedCarePlan, HomeCareLog
from app.schemas.demo_schema import (
    DemoScenarioItem,
    DemoScenariosListResponse,
    DemoSeedCasesResponse,
)

router = APIRouter()

DEMO_SCENARIOS: List[Dict[str, Any]] = [
    {
        "scenario_key": "pneumonia_penicillin_allergy_hypoxia",
        "title": "Vaka 1: Penisilin Alerjili Pnömoni & Hipoksi (18 Ay)",
        "clinical_focus": "Kırmızı PEWS Triyaj + Hipoksi Kırmızı Bayrağı + Penisilin Kontrendikasyon Filtresi (Amoksisilin -> Azitromisin)",
        "expected_triage": "Kırmızı",
        "patient_template": {
            "first_name": "Deniz",
            "last_name": "Kaya",
            "age_months": 18,
            "gender": "Erkek",
            "weight_kg": 11.5,
            "height_cm": 82.0,
            "known_allergies": "Penisilin",
            "chronic_conditions": "Yok",
        },
        "consultation_template": {
            "chief_complaint": "3 gündür yüksek ateş, öksürük ve hızlı solunum (takipne)",
            "clinical_notes": "Sağ alt zonda ince krepitan raller ve subkostal göğüs çekilmesi mevcut. Bilinen Penisilin alerjisi var.",
            "pews_score": 7,
            "triage_color": "Kırmızı",
        },
        "sample_cds_payload": {
            "vitals": {
                "heart_rate": 156,
                "respiratory_rate": 48,
                "respiratory_effort": "moderate",
                "capillary_refill_seconds": 3,
                "behavior": "irritable",
                "oxygen_saturation": 90,
                "requires_oxygen": True,
            },
            "additional_symptoms": ["yüksek ateş", "takipne", "öksürük", "göğüs çekilmesi"],
            "top_k_guidelines": 4,
            "max_differentials": 2,
        },
    },
    {
        "scenario_key": "acute_croup_stridor",
        "title": "Vaka 2: Akut Krup / Laringotrakeit & Stridor (24 Ay)",
        "clinical_focus": "Sarı PEWS Triyaj + Havlar Tarzda Öksürük / Stridor + Tek Doz Deksametazon Doz Hesabı",
        "expected_triage": "Sarı",
        "patient_template": {
            "first_name": "Zeynep",
            "last_name": "Demir",
            "age_months": 24,
            "gender": "Kız",
            "weight_kg": 12.8,
            "height_cm": 87.0,
            "known_allergies": "Yok",
            "chronic_conditions": "Yok",
        },
        "consultation_template": {
            "chief_complaint": "Gece aniden başlayan havlar tarzda öksürük, ses kısıklığı ve stridor",
            "clinical_notes": "Ağlarken belirginleşen inspiratuar stridor ve hafif suprasternal çekilme mevcut.",
            "pews_score": 4,
            "triage_color": "Sarı",
        },
        "sample_cds_payload": {
            "vitals": {
                "heart_rate": 138,
                "respiratory_rate": 36,
                "respiratory_effort": "mild",
                "capillary_refill_seconds": 2,
                "behavior": "irritable",
                "oxygen_saturation": 96,
                "requires_oxygen": False,
            },
            "additional_symptoms": ["havlar tarzda öksürük", "stridor", "ses kısıklığı"],
            "top_k_guidelines": 4,
            "max_differentials": 2,
        },
    },
    {
        "scenario_key": "acute_bronchiolitis_infant",
        "title": "Vaka 3: Akut Bronşiyolit & Hışıltı (8 Ay)",
        "clinical_focus": "Süt Çocuğu Solunum Sıkıntısı + Destekleyici Tedavi (Gereksiz Antibiyotik Önleme)",
        "expected_triage": "Sarı",
        "patient_template": {
            "first_name": "Ege",
            "last_name": "Arslan",
            "age_months": 8,
            "gender": "Erkek",
            "weight_kg": 8.2,
            "height_cm": 70.0,
            "known_allergies": "Yok",
            "chronic_conditions": "Prematürite (35 hafta)",
        },
        "consultation_template": {
            "chief_complaint": "Burun akıntısı sonrası başlayan hışıltı (wheezing), hızlı solunum ve göğüs çekilmesi",
            "clinical_notes": "Bilateral ekspiratuar hışıltı ve interkostal çekilmeler mevcut; ateş 37.8°C.",
            "pews_score": 4,
            "triage_color": "Sarı",
        },
        "sample_cds_payload": {
            "vitals": {
                "heart_rate": 164,
                "respiratory_rate": 56,
                "respiratory_effort": "moderate",
                "capillary_refill_seconds": 2,
                "behavior": "sleeping",
                "oxygen_saturation": 93,
                "requires_oxygen": False,
            },
            "additional_symptoms": ["hışıltı", "takipne", "göğüs çekilmesi", "burun akıntısı"],
            "top_k_guidelines": 4,
            "max_differentials": 2,
        },
    },
]


async def _find_existing_demo_patient(db: AsyncSession, tpl: Dict[str, Any]) -> Patient | None:
    res = await db.execute(
        select(Patient).where(
            Patient.first_name == tpl["first_name"],
            Patient.last_name == tpl["last_name"],
            Patient.age_months == tpl["age_months"],
        )
    )
    return res.scalar_one_or_none()


async def _find_latest_consultation(db: AsyncSession, patient_id: int) -> Consultation | None:
    res = await db.execute(
        select(Consultation)
        .where(Consultation.patient_id == patient_id)
        .order_by(Consultation.created_at.desc(), Consultation.id.desc())
        .limit(1)
    )
    return res.scalar_one_or_none()


@router.get(
    "/scenarios",
    response_model=DemoScenariosListResponse,
    summary="Hazır Pediatrik Acil Demo Vaka Şablonlarını Listele",
)
async def list_demo_scenarios(db: AsyncSession = Depends(get_db)):
    items: List[DemoScenarioItem] = []
    for sc in DEMO_SCENARIOS:
        existing_p = await _find_existing_demo_patient(db, sc["patient_template"])
        existing_c = (
            await _find_latest_consultation(db, existing_p.id) if existing_p else None
        )
        items.append(
            DemoScenarioItem(
                **sc,
                seeded=existing_p is not None and existing_c is not None,
                patient_id=existing_p.id if existing_p else None,
                consultation_id=existing_c.id if existing_c else None,
            )
        )
    return DemoScenariosListResponse(total=len(items), scenarios=items)


@router.post(
    "/seed-cases",
    response_model=DemoSeedCasesResponse,
    summary="3 Gerçekçi Pediatrik Acil Vakasını Tek Tıkla (Idempotent) Oluştur",
)
async def seed_demo_cases(db: AsyncSession = Depends(get_db)):
    created_patients = 0
    existing_patients = 0
    created_consultations = 0
    items: List[DemoScenarioItem] = []

    for sc in DEMO_SCENARIOS:
        p_tpl = sc["patient_template"]
        c_tpl = sc["consultation_template"]

        patient = await _find_existing_demo_patient(db, p_tpl)
        if patient is None:
            patient = Patient(**p_tpl)
            db.add(patient)
            await db.flush()
            created_patients += 1
        else:
            existing_patients += 1

        consultation = await _find_latest_consultation(db, patient.id)
        if consultation is None:
            consultation = Consultation(patient_id=patient.id, **c_tpl)
            db.add(consultation)
            await db.flush()
            created_consultations += 1

        # İlk örnek vaka (Vaka 1) için örnek onaylı bakım planı ve 2 evde takip kaydı (idempotent)
        if sc["scenario_key"] == "pneumonia_penicillin_allergy_hypoxia":
            plan_res = await db.execute(
                select(ApprovedCarePlan).where(ApprovedCarePlan.consultation_id == consultation.id)
            )
            if plan_res.scalar_one_or_none() is None:
                demo_plan = ApprovedCarePlan(
                    consultation_id=consultation.id,
                    patient_id=patient.id,
                    doctor_notes=(
                        "Penisilin alerjisi nedeniyle Amoksisilin grubu antibiyotik kesinlikle kullanılmamalıdır. "
                        "Azitromisin şurubu günde 1 kez aynı saatte veriniz, bol sıvı desteği sağlayınız ve "
                        "48 saat içinde ateş düşmezse veya solunum sıkıntısı artarsa acil servise başvurunuz."
                    ),
                    approved_medications=[
                        {
                            "drug_name": "Azitromisin",
                            "daily_dose": "115 mg/gün",
                            "single_dose": "115 mg/doz",
                            "doses_per_day": 1,
                            "route": "Oral",
                            "duration_days": "5 gün (1. gün 115 mg, 2-5. gün 57.5 mg)",
                            "parent_instruction": "Günde 1 kez, her gün aynı saatte 115 mg (1. gün) olacak şekilde veriniz.",
                        },
                        {
                            "drug_name": "Parasetamol (Asetaminofen)",
                            "daily_dose": "460-690 mg/gün",
                            "single_dose": "115-172.5 mg/doz",
                            "doses_per_day": 4,
                            "route": "Oral",
                            "duration_days": "Ateş/huzursuzluk süresince",
                            "parent_instruction": "Ateş 38.5°C üzerine çıkarsa 6 saatte bir 150 mg (en fazla günde 4 kez) veriniz.",
                        },
                    ],
                    contraindication_warnings=[
                        {
                            "drug_name": "Amoksisilin / Penisilin Grubu",
                            "reason": "Penisilin alerjisi nedeniyle Tip-1 anafilaksi riski — kesinlikle kullanılmamalıdır.",
                            "severity": "CRITICAL",
                        }
                    ],
                    home_warning_signs=[
                        "Nefes almada zorlanma, kaburga aralarında veya boyunda içeri çekilme görülmesi",
                        "Dudaklarda veya tırnak uçlarında morarma (siyanoz) ya da belirgin solukluk",
                        "Aşırı halsizlik, uyandırmada güçlük veya sıvı alımının belirgin azalması",
                        "48 saat içinde ateşin düşmemesi veya solunum hızının artması",
                    ],
                    is_published=True,
                )
                db.add(demo_plan)

            logs_res = await db.execute(
                select(HomeCareLog).where(HomeCareLog.patient_id == patient.id).limit(1)
            )
            if logs_res.scalar_one_or_none() is None:
                now = datetime.utcnow()
                db.add(
                    HomeCareLog(
                        patient_id=patient.id,
                        consultation_id=consultation.id,
                        log_type="temperature",
                        temperature_c=38.4,
                        symptom_status="same",
                        parent_note="Akşam ölçümünde ateş 38.4°C, hafif öksürük devam ediyor.",
                        recorded_at=now - timedelta(hours=3),
                    )
                )
                db.add(
                    HomeCareLog(
                        patient_id=patient.id,
                        consultation_id=consultation.id,
                        log_type="medication_given",
                        medication_name="Parasetamol (150 mg)",
                        symptom_status="improving",
                        parent_note="İlaç sonrası 1 saat içinde ateşi 37.6°C'ye geriledi, su içti.",
                        recorded_at=now - timedelta(hours=1),
                    )
                )

        items.append(
            DemoScenarioItem(
                **sc,
                seeded=True,
                patient_id=patient.id,
                consultation_id=consultation.id,
            )
        )

    await db.commit()
    return DemoSeedCasesResponse(
        created_patients=created_patients,
        existing_patients=existing_patients,
        created_consultations=created_consultations,
        scenarios=items,
    )
