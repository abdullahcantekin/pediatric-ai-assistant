from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class AuthLoginRequest(BaseModel):
    role: Literal["doctor", "parent"] = Field(
        ...,
        description="Giriş rolü: 'doctor' (Hekim Kokpiti) veya 'parent' (Hasta/Ebeveyn Portalı)",
        examples=["doctor"],
    )
    email: Optional[str] = Field(
        default=None,
        description="Hekim girişi için e-posta",
        examples=["dr.ayse@pediatri.ai"],
    )
    password: Optional[str] = Field(
        default=None,
        description="Hekim girişi için şifre",
        examples=["pediatri2026"],
    )
    access_code: Optional[str] = Field(
        default=None,
        description="Ebeveyn girişi için hastaya özel erişim kodu (ör. 'DENIZ-18')",
        examples=["DENIZ-18"],
    )
    patient_id: Optional[int] = Field(
        default=None,
        description="Ebeveyn girişi için alternatif hasta ID'si",
        examples=[1],
    )


class AuthUserProfile(BaseModel):
    role: Literal["doctor", "parent"]
    full_name: str
    title: str
    email: Optional[str] = None
    allowed_patient_id: Optional[int] = Field(
        default=None,
        description="Ebeveyn rolü için yalnızca yetkili olduğu hasta ID'si; hekim için None (tüm hastalar)",
    )
    access_code: Optional[str] = None


class AuthLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    profile: AuthUserProfile


class DemoAccountCard(BaseModel):
    role: Literal["doctor", "parent"]
    label: str
    description: str
    email: Optional[str] = None
    password: Optional[str] = None
    access_code: Optional[str] = None
    patient_id: Optional[int] = None


class DemoAccountsResponse(BaseModel):
    doctor_accounts: List[DemoAccountCard]
    parent_accounts: List[DemoAccountCard]
