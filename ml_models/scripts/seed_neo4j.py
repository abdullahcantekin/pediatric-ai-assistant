import asyncio
import os
import sys

# Kök dizini ekle
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../backend")))

from app.db.neo4j_client import neo4j_client

SEED_CYPHER = """
// Mevcut verileri temizle
MATCH (n) DETACH DELETE n;

// Hastalıklar
CREATE (d1:Disease {id: "bronchiolitis", name: "Akut Bronşiyolit", urgency: "Medium", age_group: "0-2 Yaş"})
CREATE (d2:Disease {id: "croup", name: "Krup (Laringotrakeit)", urgency: "Medium-High", age_group: "6 Ay - 3 Yaş"})
CREATE (d3:Disease {id: "febrile_seizure", name: "Febril Konvülsiyon", urgency: "High", age_group: "6 Ay - 5 Yaş"})

// Semptomlar
CREATE (s1:Symptom {name: "Hışıltı (Wheezing)"})
CREATE (s2:Symptom {name: "Takipne (Hızlı Solunum)"})
CREATE (s3:Symptom {name: "Havlar Tarzda Öksürük"})
CREATE (s4:Symptom {name: "Stridor"})
CREATE (s5:Symptom {name: "Yüksek Ateş"})
CREATE (s6:Symptom {name: "Bilinç Bulanıklığı"})

// İlişkiler
CREATE (d1)-[:HAS_SYMPTOM {weight: 0.9}]->(s1)
CREATE (d1)-[:HAS_SYMPTOM {weight: 0.8}]->(s2)
CREATE (d1)-[:HAS_SYMPTOM {weight: 0.6}]->(s5)

CREATE (d2)-[:HAS_SYMPTOM {weight: 0.95}]->(s3)
CREATE (d2)-[:HAS_SYMPTOM {weight: 0.85}]->(s4)
CREATE (d2)-[:HAS_SYMPTOM {weight: 0.7}]->(s5)

CREATE (d3)-[:HAS_SYMPTOM {weight: 0.99}]->(s5)
CREATE (d3)-[:HAS_SYMPTOM {weight: 0.85}]->(s6);
"""

async def seed_graph():
    print("Neo4j graf veritabanına bağlanılıyor ve ontoloji yükleniyor...")
    await neo4j_client.connect()
    try:
        # Sorguları tek blok halinde çalıştır
        for statement in SEED_CYPHER.strip().split(";\n\n"):
            if statement.strip():
                await neo4j_client.execute_query(statement.strip())
        print("Neo4j test ontolojisi ve graf verisi başarıyla yüklendi!")
    finally:
        await neo4j_client.close()

if __name__ == "__main__":
    asyncio.run(seed_graph())