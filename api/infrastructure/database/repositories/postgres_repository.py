import asyncpg
from typing import List, Dict, Any
from datetime import date
from api.application.repositories.abstract_repositories import IMarketDataRepository
from api.infrastructure.database.connection import get_db_pool

class PostgresMarketDataRepository(IMarketDataRepository):
    """Implementação PostgreSQL do repositório de dados."""
    
    def __init__(self, pool: asyncpg.Pool):
        self.pool = pool

    async def fetch_market_data(self, symbol: str, start_date: date, end_date: date) -> List[Dict[str, Any]]:
        query = """
            SELECT timestamp, open, high, low, close, volume
            FROM market_data
            WHERE symbol = $1 
              AND timestamp::date >= $2
              AND timestamp::date <= $3
            ORDER BY timestamp ASC
        """
        async with self.pool.acquire() as connection:
            # asyncpg.Record é similar a Dict, mas convertemos para garantir
            registros = await connection.fetch(query, symbol, start_date, end_date)
            return [dict(reg) for reg in registros] # Converte para Dict

# --- Função de "Injeção de Dependência" ---
# O FastAPI usará isso para criar o repositório
async def get_repository() -> PostgresMarketDataRepository:
    pool = await get_db_pool()
    return PostgresMarketDataRepository(pool)