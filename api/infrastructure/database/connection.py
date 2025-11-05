import asyncpg
from api.core.config import settings

_pool = None

async def get_db_pool():
    global _pool
    if _pool is None:
        print("Criando novo pool de conexões...")
        try:
            _pool = await asyncpg.create_pool(settings.DATABASE_URL)
        except Exception as e:
            print(f"Erro ao criar pool de conexão: {e}")
            raise
    return _pool

# (A função 'fetch_data' sairá daqui, pois ela pertence ao repositório)