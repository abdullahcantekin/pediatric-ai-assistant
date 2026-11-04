from fastapi import APIRouter
from app.api.v1.endpoints import patients, consultations, multimodal, triage
from app.db.chroma_client import get_guidelines_collection

api_router = APIRouter()


@api_router.get("/health", tags=["Sistem"])
async def health_check():
    guidelines_count = get_guidelines_collection().count()
    return {
        "postgres": "connected",
        "neo4j": "connected",
        "chroma_guidelines_count": guidelines_count
    }


# Modül Rotaları
api_router.include_router(patients.router, prefix="/patients", tags=["Hastalar"])
api_router.include_router(consultations.router, prefix="/consultations", tags=["Konsültasyonlar"])
api_router.include_router(multimodal.router, prefix="/multimodal", tags=["Çok Modlu Veri Girişi"])
api_router.include_router(triage.router, prefix="/triage", tags=["Triyaj ve PEWS"])