import os
import shutil
from pathlib import Path
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.consultation import Consultation
from app.models.multimodal_analysis import MultimodalAnalysis
from app.schemas.multimodal_schema import MultimodalAnalyzeResponse
from app.services.multimodal_analyzer import multimodal_analyzer

router = APIRouter()

# Yüklenen dosyaların tutulacağı ana dizin
UPLOAD_DIR = Path("uploads")
AUDIO_DIR = UPLOAD_DIR / "audio"
IMAGE_DIR = UPLOAD_DIR / "images"

# Dizinleri otomatik oluştur
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_AUDIO_TYPES = {"audio/wav", "audio/mpeg", "audio/mp3", "audio/x-wav"}
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}


class UploadSuccessResponse(BaseModel):
    filename: str
    file_path: str
    content_type: str
    consultation_id: int
    modality: str  # "audio" veya "image"
    modality_subtype: str | None = None  # "clinical_photo" veya "radiology"


@router.post("/upload-audio", response_model=UploadSuccessResponse, summary="Solunum/Öksürük Ses Kaydı Yükle")
async def upload_audio(
    consultation_id: int = Form(..., description="Bağlı olduğu muayene ID'si"),
    file: UploadFile = File(..., description="Steteskop veya ortam ses kaydı (WAV, MP3)")
):
    if file.content_type not in ALLOWED_AUDIO_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Desteklenmeyen ses formatı: {file.content_type}. Sadece WAV veya MP3 kabul edilir."
        )

    # consultation_1_sesdosyasi.wav formatında kaydet
    safe_filename = f"consultation_{consultation_id}_{file.filename}"
    file_path = AUDIO_DIR / safe_filename

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return UploadSuccessResponse(
        filename=safe_filename,
        file_path=str(file_path),
        content_type=file.content_type,
        consultation_id=consultation_id,
        modality="audio"
    )


@router.post("/upload-image", response_model=UploadSuccessResponse, summary="Döküntü/Boğaz veya Radyoloji (Röntgen/MR) Görseli Yükle")
async def upload_image(
    consultation_id: int = Form(..., description="Bağlı olduğu muayene ID'si"),
    modality_subtype: str = Form(
        "clinical_photo",
        description="Görsel alt türü: 'clinical_photo' (döküntü/boğaz) veya 'radiology' (akciğer röntgeni / MR)",
    ),
    file: UploadFile = File(..., description="Klinik veya radyoloji görseli (JPEG, PNG, WEBP)")
):
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Desteklenmeyen görsel formatı: {file.content_type}. Sadece JPEG, PNG veya WEBP kabul edilir."
        )

    subtype = modality_subtype.strip().lower()
    if subtype not in {"clinical_photo", "radiology"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Geçersiz modality_subtype. Sadece 'clinical_photo' veya 'radiology' kabul edilir."
        )

    prefix = f"consultation_{consultation_id}_radiology_" if subtype == "radiology" else f"consultation_{consultation_id}_"
    safe_filename = f"{prefix}{file.filename}"
    file_path = IMAGE_DIR / safe_filename

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return UploadSuccessResponse(
        filename=safe_filename,
        file_path=str(file_path),
        content_type=file.content_type,
        consultation_id=consultation_id,
        modality="image",
        modality_subtype=subtype,
    )


@router.post(
    "/analyze/{consultation_id}",
    response_model=MultimodalAnalyzeResponse,
    summary="Konsültasyona Ait Ses ve Görselleri Analiz Et ve Kaydet",
)
async def analyze_consultation_multimodal(
    consultation_id: int,
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Consultation).where(Consultation.id == consultation_id))
    consultation = res.scalar_one_or_none()
    if not consultation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID {consultation_id} olan konsültasyon bulunamadı.",
        )

    analysis_data = await multimodal_analyzer.analyze_consultation_media(
        consultation_id=consultation_id,
        clinical_context=consultation.chief_complaint,
    )

    if analysis_data["audio_files_count"] == 0 and analysis_data["image_files_count"] == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"Konsültasyon ID {consultation_id} için yüklenmiş ses veya görsel dosyası bulunamadı. "
                "Önce /api/v1/multimodal/upload-audio veya /upload-image ile dosya yükleyin."
            ),
        )

    record = MultimodalAnalysis(
        consultation_id=consultation_id,
        audio_files_count=analysis_data["audio_files_count"],
        image_files_count=analysis_data["image_files_count"],
        audio_findings=analysis_data["audio_findings"],
        image_findings=analysis_data["image_findings"],
        clinical_summary=analysis_data["clinical_summary"],
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)

    return MultimodalAnalyzeResponse(
        analysis_id=record.id,
        consultation_id=record.consultation_id,
        audio_files_count=record.audio_files_count,
        image_files_count=record.image_files_count,
        audio_findings=record.audio_findings,
        image_findings=record.image_findings,
        clinical_summary=record.clinical_summary or "",
        created_at=record.created_at,
    )


@router.get(
    "/analysis/{consultation_id}",
    response_model=MultimodalAnalyzeResponse,
    summary="Konsültasyonun En Son Çok Modlu Analiz Sonucunu Getir",
)
async def get_latest_multimodal_analysis(
    consultation_id: int,
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(MultimodalAnalysis)
        .where(MultimodalAnalysis.consultation_id == consultation_id)
        .order_by(MultimodalAnalysis.created_at.desc())
        .limit(1)
    )
    record = res.scalar_one_or_none()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Konsültasyon ID {consultation_id} için kaydedilmiş çok modlu analiz bulunamadı.",
        )

    return MultimodalAnalyzeResponse(
        analysis_id=record.id,
        consultation_id=record.consultation_id,
        audio_files_count=record.audio_files_count,
        image_files_count=record.image_files_count,
        audio_findings=record.audio_findings,
        image_findings=record.image_findings,
        clinical_summary=record.clinical_summary or "",
        created_at=record.created_at,
    )