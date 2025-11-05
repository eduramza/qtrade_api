from pydantic import BaseModel, Field
from datetime import date, time
from typing import Dict, Any, List, Optional  # <-- 1. IMPORTAMOS 'Optional'

class StrategyParamsSchema(BaseModel):
    """
    Parâmetros validados para a estratégia de Fechamento Anterior.
    Os defaults são baseados na sua descrição (300 queda, 180 alvo, 5000 stop).
    """
    alvo_pontos: int = Field(default=180, description="Pontos de Take Profit")
    stop_loss_pontos: int = Field(default=5000, description="Pontos de Stop Loss")
    offset_entrada_pontos: int = Field(default=-300, description="Pontos abaixo/acima do fechamento anterior")
    horario_inicial_trade: time = Field(default="12:00:00", description="Horário de início para 'armar' o trade")
    horario_final_analise: time = Field(default="18:15:00", description="Horário limite para fechar o trade (time stop)")
    tipo_operacao: str = Field(default="compra", description="'compra' ou 'venda'")

class BacktestRequestSchema(BaseModel):
    """Schema de entrada para o request da API"""
    symbol: str
    start_date: date
    end_date: date
    # Agora 'parameters' é um modelo tipado e validado
    parameters: StrategyParamsSchema
    
class TradeResultSchema(BaseModel):
    """Schema de saída para um trade individual."""
    data_sinal: str
    tipo: str
    preco_entrada_sugerido: float
    preco_alvo: float
    preco_stop: float
    status: str
    data_execucao_entrada: Optional[str]   # <-- 2. CORRIGIDO (era str | None)
    data_saida: Optional[str]              # <-- 3. CORRIGIDO (era str | None)
    preco_saida: Optional[float]           # <-- 4. CORRIGIDO (era float | None)
    resultado: str
    resultado_pontos: float

class BacktestResponseSchema(BaseModel):
    """Schema de resposta final do backtest."""
    status: str
    parametros_usados: BacktestRequestSchema
    resumo_backtest: Dict[str, Any]
    trades_individuais: List[TradeResultSchema]