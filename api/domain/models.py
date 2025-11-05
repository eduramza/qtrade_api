from pydantic import BaseModel
from datetime import datetime

class TradeSignal(BaseModel):
    """
    Modelo de domínio 'limpo' para um sinal de trade.
    Usado para comunicação interna entre camadas.
    """
    timestamp_entrada_sinal: datetime
    preco_entrada: float
    preco_alvo: float
    preco_stop: float
    tipo: str
    horario_limite: datetime