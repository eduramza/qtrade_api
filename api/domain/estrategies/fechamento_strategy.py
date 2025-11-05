import pandas as pd
from ...infrastructure.web.schemas import StrategyParamsSchema
from ..models import TradeSignal
from typing import List

class FechamentoAnteriorStrategy:
    """
    Estratégia que baseia o preço de entrada no fechamento do dia anterior.
    (Adaptado do seu 'FechamentoStrategy')
    """
    def __init__(self, params: StrategyParamsSchema):
        self.params = params

    def find_trades(self, data: pd.DataFrame) -> List[TradeSignal]:
        print("Iniciando busca por trades (Lógica de Domínio)...")
        trades = []
        
        # Agrupar por data (dia)
        daily_groups = data.groupby(data.index.date)
        unique_days = sorted(pd.unique(data.index.date))
        
        if len(unique_days) < 2:
            print("Dados insuficientes (menos de 2 dias).")
            return []

        # Iterar a partir do segundo dia
        for i in range(1, len(unique_days)):
            today_date = unique_days[i]
            prev_date = unique_days[i-1]
            
            try:
                prev_data = daily_groups.get_group(prev_date)
                # Pegar o último candle do dia anterior
                fechamento_anterior = prev_data.iloc[-1]['close']
                
                # O sinal é gerado para o dia atual, no horário inicial
                trade_signal_time = pd.to_datetime(f'{today_date} {self.params.horario_inicial_trade}').tz_localize('UTC')
                
                trade = self._create_trade_signal(fechamento_anterior, trade_signal_time)
                trades.append(trade)

            except (KeyError, IndexError):
                # Ignora dias sem dados do dia anterior (ex: primeiro dia do dataset)
                continue
        
        print(f"Foram encontrados {len(trades)} trades potenciais.")
        return trades

    def _create_trade_signal(self, fechamento_base: float, timestamp: pd.Timestamp) -> TradeSignal:
        tipo = self.params.tipo_operacao
        offset = self.params.offset_entrada_pontos
        alvo = self.params.alvo_pontos
        stop = self.params.stop_loss_pontos
        
        preco_entrada = float(fechamento_base + offset)

        if tipo == 'venda':
            preco_alvo = preco_entrada - alvo
            preco_stop = preco_entrada + stop
        else: # 'compra'
            preco_alvo = preco_entrada + alvo
            preco_stop = preco_entrada - stop

        return TradeSignal(
            timestamp_entrada_sinal=timestamp,
            preco_entrada=preco_entrada,
            preco_alvo=preco_alvo,
            preco_stop=preco_stop,
            tipo=tipo,
            horario_limite=timestamp.replace(
                hour=self.params.horario_final_analise.hour, 
                minute=self.params.horario_final_analise.minute,
                second=0
            )
        )