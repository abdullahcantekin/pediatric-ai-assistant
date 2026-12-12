import logging
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from app.core.config import settings
from app.core.database import engine, Base
from app.api.v1.router import api_router
from app.db.neo4j_client import neo4j_client
from app.services.ontology_service import ontology_service
from app.services.rag_service import rag_service

# Modellerin Base metadata'sına kaydolması için import ediyoruz
import app.models.patient
import app.models.consultation
import app.models.multimodal_analysis
import app.models.cds_report
import app.models.patient_portal

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. PostgreSQL eksik tablolarını ve yeni kolonları idempotent olarak oluştur
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.execute(
            text("ALTER TABLE home_care_logs ADD COLUMN IF NOT EXISTS dose_slot VARCHAR(30)")
        )
        await conn.execute(
            text("ALTER TABLE home_care_logs ADD COLUMN IF NOT EXISTS is_urgent_flag BOOLEAN NOT NULL DEFAULT FALSE")
        )

    # 2. ChromaDB pediatrik kılavuzlarını boşsa otomatik yükle (idempotent)
    try:
        await rag_service.seed_guidelines_if_empty()
    except Exception as exc:
        logger.warning("ChromaDB başlangıç seed işlemi başarısız: %s", exc)

    # 3. Neo4j bağlantısını aç ve ontoloji boşsa otomatik yükle (idempotent)
    try:
        await neo4j_client.connect()
        await ontology_service.seed_ontology_if_empty()
    except Exception as exc:
        logger.warning("Neo4j başlangıç bağlantısı/seed işlemi başarısız: %s", exc)

    yield

    await neo4j_client.close()


app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_STR)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/frontend", StaticFiles(directory=str(FRONTEND_DIR)), name="frontend")


@app.get("/", include_in_schema=False)
async def root():
    index_file = FRONTEND_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {
        "status": "online",
        "service": settings.PROJECT_NAME,
        "docs": f"{settings.API_V1_STR}/docs"
    }