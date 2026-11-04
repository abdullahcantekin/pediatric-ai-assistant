import asyncio
import os
import sys

# Kök dizini Python modül yoluna ekler
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from app.core.database import Base, engine
import app.models  # Modellerin metadata'ya kaydedilmesi için


async def init_tables():
    print("PostgreSQL bağlantısı kuruluyor ve tablolar oluşturuluyor...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Tüm PostgreSQL tabloları başarıyla oluşturuldu!")


if __name__ == "__main__":
    asyncio.run(init_tables())