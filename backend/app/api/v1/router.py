from fastapi import APIRouter
from app.api.v1.endpoints import patients, consultations, multimodal, triage, knowledge, decision_support, demo, patient_portal, auth, fhir, growth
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
api_router.include_router(knowledge.router, prefix="/knowledge", tags=["Bilgi Tabanı (RAG & Ontoloji)"])
api_router.include_router(decision_support.router, prefix="/cds", tags=["Klinik Karar Destek (CDS)"])
api_router.include_router(demo.router, prefix="/demo", tags=["Demo & Örnek Vakalar"])
api_router.include_router(patient_portal.router, prefix="/patient-portal", tags=["Hasta / Ebeveyn Portalı"])
api_router.include_router(auth.router, prefix="/auth", tags=["Kimlik Doğrulama (RBAC Auth)"])
api_router.include_router(fhir.router, prefix="/fhir", tags=["HL7 FHIR R4 (HBYS Entegrasyonu)"])
api_router.include_router(growth.router, prefix="/growth", tags=["Büyüme Eğrisi & Aşı Takvimi"])