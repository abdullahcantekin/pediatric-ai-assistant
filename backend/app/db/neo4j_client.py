from neo4j import AsyncGraphDatabase
from app.core.config import settings

class Neo4jClient:
    def __init__(self):
        self._driver = None

    async def connect(self):
        if not self._driver:
            self._driver = AsyncGraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )

    async def close(self):
        if self._driver:
            await self._driver.close()

    async def execute_query(self, query: str, parameters: dict = None):
        if not self._driver:
            await self.connect()
        async with self._driver.session() as session:
            result = await session.run(query, parameters or {})
            return [record.data() async for record in result]

neo4j_client = Neo4jClient()