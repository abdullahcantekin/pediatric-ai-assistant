import os
import shutil
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status
from pydantic import BaseModel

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


@router.post("/upload-image", response_model=UploadSuccessResponse, summary="Döküntü/Boğaz Klinik Görseli Yükle")
async def upload_image(
    consultation_id: int = Form(..., description="Bağlı olduğu muayene ID'si"),
    file: UploadFile = File(..., description="Klinik fotoğraf (JPEG, PNG, WEBP)")
):
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Desteklenmeyen görsel formatı: {file.content_type}. Sadece JPEG, PNG veya WEBP kabul edilir."
        )

    safe_filename = f"consultation_{consultation_id}_{file.filename}"
    file_path = IMAGE_DIR / safe_filename

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return UploadSuccessResponse(
        filename=safe_filename,
        file_path=str(file_path),
        content_type=file.content_type,
        consultation_id=consultation_id,
        modality="image"
    )