import os
import sys

# Backend kök dizinini Python modül yoluna ekle
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import chromadb
from app.core.config import settings

os.makedirs(settings.CHROMA_PERSIST_DIR, exist_ok=True)

chroma_client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)

COLLECTION_NAME = "pediatric_guidelines"


def get_guidelines_collection(name: str = COLLECTION_NAME):
    return chroma_client.get_or_create_collection(
        name=name,
        metadata={"hnsw:space": "cosine"}
    )

def init_chroma():
    collection = get_guidelines_collection()
    # Test verisi ekleme
    sample_docs = [
        "Akut bronşiyolitte 2 yaş altı çocuklarda hırıltı ve taşipne belirgindir. Rutin antibiyotik kullanımı önerilmez.",
        "Krup sendromunda havlar tarzda öksürük ve stridor durumunda tek doz oral deksametazon veya nebülize budesonid tercih edilir.",
        "6 ay - 5 yaş arası çocuklarda yüksek ateşle tetiklenen basit febril konvülsiyonlarda antipiretikler ve hava yolu güvenliği esastır."
    ]
    sample_ids = ["guide_bronch_01", "guide_croup_01", "guide_febrile_01"]
    sample_metadatas = [
        {"topic": "bronchiolitis", "source": "AAP 2024"},
        {"topic": "croup", "source": "NICE Guidelines"},
        {"topic": "febrile_seizure", "source": "TurkPediatri 2023"}
    ]

    collection.upsert(
        documents=sample_docs,
        ids=sample_ids,
        metadatas=sample_metadatas
    )
    print("ChromaDB örnek klinik rehber metinleri başarıyla indekslendi!")

if __name__ == "__main__":
    init_chroma()