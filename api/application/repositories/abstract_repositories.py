from abc import ABC, abstractmethod
from typing import List, Dict, Any
from datetime import date

class IMarketDataRepository(ABC):
    """Define o contrato para busca de dados de mercado."""
    
    @abstractmethod
    async def fetch_market_data(self, symbol: str, start_date: date, end_date: date) -> List[Dict[str, Any]]:
        """Busca os dados OHLCV do banco."""
        pass