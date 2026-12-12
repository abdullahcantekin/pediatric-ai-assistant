from fastapi import APIRouter, HTTPException, status

from app.schemas.knowledge_schema import (
    DrugDosageRequest,
    DrugDosageResponse,
    GuidelineSearchRequest,
    GuidelineSearchResponse,
)
from app.services.ontology_service import ontology_service
from app.services.rag_service import rag_service

router = APIRouter()


@router.post(
    "/search-guidelines",
    response_model=GuidelineSearchResponse,
    summary="ChromaDB Pediatrik Klinik Kılavuz Araması (RAG)",
)
async def search_guidelines(payload: GuidelineSearchRequest):
    results = await rag_service.search_guidelines(
        query=payload.query,
        top_k=payload.top_k,
        disease_id=payload.disease_id,
        section=payload.section,
    )
    return GuidelineSearchResponse(
        query=payload.query,
        total_results=len(results),
        results=results,
    )


@router.post(
    "/drug-dosage",
    response_model=DrugDosageResponse,
    summary="Neo4j Pediatrik Kilo/Yaş Bazlı Güvenli İlaç Dozajı ve Kontrendikasyon Hesabı",
)
async def calculate_drug_dosage(payload: DrugDosageRequest):
    try:
        result = await ontology_service.calculate_safe_dosage(
            disease=payload.disease,
            weight_kg=payload.weight_kg,
            age_months=payload.age_months,
            known_allergies=payload.known_allergies,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Neo4j graf veritabanı sorgulanamadı: {exc}",
        ) from exc

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"'{payload.disease}' için Neo4j pediatrik ontolojisinde eşleşen hastalık bulunamadı. "
                "Desteklenen örnek ID'ler: bronchiolitis, croup, pneumonia, febrile_seizure, "
                "dehydration, pharyngitis, otitis_media."
            ),
        )

    return DrugDosageResponse(**result)
