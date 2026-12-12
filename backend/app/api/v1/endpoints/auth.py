import unicodedata
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.patient import Patient
from app.schemas.user_schema import (
    AuthLoginRequest,
    AuthLoginResponse,
    AuthUserProfile,
    DemoAccountCard,
    DemoAccountsResponse,
)

router = APIRouter()

# Demo hekim hesapları (Hekim Kokpiti hızlı girişi için)
DEMO_DOCTORS: Dict[str, Dict[str, str]] = {
    "dr.ayse@pediatri.ai": {
        "password": "pediatri2026",
        "full_name": "Uzm. Dr. Ayşe Karahan",
        "title": "Çocuk Sağlığı ve Hastalıkları / Çocuk Acil",
    },
    "admin@pediatri.ai": {
        "password": "admin123",
        "full_name": "Prof. Dr. Mehmet Özkan",
        "title": "Pediatri Klinik Şefi",
    },
}


def _ascii_upper(text: str) -> str:
    tr_map = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    normalized = unicodedata.normalize("NFKD", text.translate(tr_map))
    return "".join(ch for ch in normalized if ch.isalnum()).upper()


def build_patient_access_code(patient: Patient) -> str:
    """Hastanın adı ve ay cinsinden yaşından okunaklı erişim kodu üretir (ör: DENIZ-18)."""
    return f"{_ascii_upper(patient.first_name)}-{patient.age_months}"


@router.get(
    "/demo-accounts",
    response_model=DemoAccountsResponse,
    summary="Giriş Ekranı İçin Tek Tıkla Demo Hekim ve Ebeveyn Hesapları",
)
async def get_demo_accounts(db: AsyncSession = Depends(get_db)):
    doctor_cards = [
        DemoAccountCard(
            role="doctor",
            label="Tek Tıkla Demo Hekim Girişi",
            description="Uzm. Dr. Ayşe Karahan — Tüm hastalar, PEWS, CDS ve Reçete Onay yetkisi",
            email="dr.ayse@pediatri.ai",
            password="pediatri2026",
        )
    ]

    res = await db.execute(select(Patient).order_by(Patient.id.asc()).limit(5))
    patients = list(res.scalars().all())

    parent_cards: List[DemoAccountCard] = []
    for p in patients:
        code = build_patient_access_code(p)
        parent_cards.append(
            DemoAccountCard(
                role="parent",
                label=f"Ebeveyn Girişi — {p.first_name} {p.last_name} ({p.age_months} ay)",
                description=f"Sadece {p.first_name} {p.last_name} bakım planı, evde takip ve mesajlaşma erişimi",
                access_code=code,
                patient_id=p.id,
            )
        )

    if not parent_cards:
        parent_cards.append(
            DemoAccountCard(
                role="parent",
                label="Demo Ebeveyn Girişi (Önce /api/v1/demo/seed-cases çalıştırın)",
                description="Örnek vakalar yüklendikten sonra DENIZ-18 kodu aktif olur",
                access_code="DENIZ-18",
                patient_id=None,
            )
        )

    return DemoAccountsResponse(
        doctor_accounts=doctor_cards,
        parent_accounts=parent_cards,
    )


@router.post(
    "/login",
    response_model=AuthLoginResponse,
    summary="Rol Tabanlı (Hekim / Ebeveyn) JWT Girişi",
)
async def login(payload: AuthLoginRequest, db: AsyncSession = Depends(get_db)):
    if payload.role == "doctor":
        email = (payload.email or "").strip().lower()
        password = payload.password or ""
        doc = DEMO_DOCTORS.get(email)
        if not doc or doc["password"] != password:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Geçersiz hekim e-posta veya şifresi. Demo için: dr.ayse@pediatri.ai / pediatri2026",
            )

        token = create_access_token(
            subject=email,
            role="doctor",
            extra_claims={"scope": "clinical:all", "full_name": doc["full_name"]},
        )
        return AuthLoginResponse(
            access_token=token,
            expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
            profile=AuthUserProfile(
                role="doctor",
                full_name=doc["full_name"],
                title=doc["title"],
                email=email,
                allowed_patient_id=None,
            ),
        )

    # role == "parent"
    matched_patient: Optional[Patient] = None

    if payload.patient_id is not None:
        p_res = await db.execute(select(Patient).where(Patient.id == payload.patient_id))
        matched_patient = p_res.scalar_one_or_none()
    elif payload.access_code:
        target_code = payload.access_code.strip().upper()
        all_res = await db.execute(select(Patient).order_by(Patient.id.asc()))
        for p in all_res.scalars().all():
            if build_patient_access_code(p) == target_code:
                matched_patient = p
                break
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ebeveyn girişi için 'access_code' (ör. DENIZ-18) veya 'patient_id' gereklidir.",
        )

    if not matched_patient:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Girilen erişim kodu veya hasta ID ile eşleşen pediatrik hasta bulunamadı.",
        )

    code = build_patient_access_code(matched_patient)
    token = create_access_token(
        subject=f"parent:{matched_patient.id}",
        role="parent",
        extra_claims={
            "allowed_patient_id": matched_patient.id,
            "scope": f"patient:{matched_patient.id}",
            "access_code": code,
        },
    )

    return AuthLoginResponse(
        access_token=token,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        profile=AuthUserProfile(
            role="parent",
            full_name=f"{matched_patient.first_name} {matched_patient.last_name} Ebeveyni",
            title=f"Hasta/Ebeveyn Portalı ({matched_patient.age_months} ay)",
            allowed_patient_id=matched_patient.id,
            access_code=code,
        ),
    )
