import pandas as pd
import numpy as np
from ..repositories.abstract_repositories import IMarketDataRepository
from ...infrastructure.web.schemas import BacktestRequestSchema
from api.infrastructure.web.schemas import StrategyParamsSchema
from ...domain.models import TradeSignal
from typing import Dict, Any
from api.domain.estrategies.fechamento_strategy import FechamentoAnteriorStrategy

class BacktestService:
    """
    Orquestra a execução do backtest (Use Case).
    Agora incorpora a lógica do seu 'Backtester'.
    """
    
    def __init__(self, repository: IMarketDataRepository):
        self.repository = repository
        print(f"BacktestService iniciado com o repositório: {type(repository)}")

    async def run_backtest(self, request: BacktestRequestSchema) -> Dict[str, Any]:
        """
        Executa o fluxo completo de backtest:
        1. Busca dados
        2. Gera Sinais (Strategy)
        3. Executa Trades (Backtester)
        4. Gera Relatório
        """
        
        print(f"Serviço executando para: {request.symbol}")
        
        # 1. BUSCAR DADOS (Camada de Infraestrutura)
        registros_raw = await self.repository.fetch_market_data(
            request.symbol,
            request.start_date,
            request.end_date
        )

        if not registros_raw:
            return {"status": "vazio", "mensagem": "Nenhum dado encontrado."}

        # Converter para DataFrame com Timezone (IMPORTANTE)
        df = pd.DataFrame(registros_raw)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.set_index('timestamp')

        # Converter colunas de Decimal para float para cálculos no pandas
        cols_to_convert = ['open', 'high', 'low', 'close', 'volume']
        for col in cols_to_convert:
            df[col] = pd.to_numeric(df[col], errors='coerce')

        # 2. GERAR SINAIS (Camada de Domínio)
        strategy = FechamentoAnteriorStrategy(params=request.parameters)
        trade_signals = strategy.find_trades(df)

        if not trade_signals:
            return {"status": "sem_sinais", "mensagem": "Dados encontrados, mas nenhum sinal de trade gerado."}
        
        # 3. EXECUTAR TRADES (Lógica da Aplicação, adaptada do seu 'Backtester.run')
        results = []
        for trade in trade_signals:
            # Filtra o DataFrame apenas para o período de análise do trade
            periodo_analise = df[
                (df.index >= trade.timestamp_entrada_sinal) & 
                (df.index <= trade.horario_limite)
            ]
            
            if periodo_analise.empty:
                continue
            
            # Chama o executor de trade (lógica do seu '_check_trade_outcome_v2')
            resultado_trade = self._check_trade_outcome(trade, periodo_analise)
            results.append(resultado_trade)
        
        if not results:
            return {"status": "sem_execucao", "mensagem": "Sinais gerados, mas nenhum foi executado (verifique os parâmetros)."}

        # 4. GERAR RELATÓRIO
        results_df = pd.DataFrame(results)
        report_summary, results_df_calculado = self._generate_report(results_df)

        # 5. RETORNAR RESPOSTA COMPLETA
        return {
            "status": "sucesso",
            "parametros_usados": request.dict(),
            "resumo_backtest": report_summary,
            "trades_individuais": results_df_calculado.to_dict('records')
        }

    def _check_trade_outcome(self, trade: TradeSignal, candles: pd.DataFrame) -> dict:
        """
        Lógica de execução do trade (baseada no seu '_check_trade_outcome_v2')
        Itera candle a candle para simular a execução da ordem LIMIT.
        """
        outcome = {
            'data_sinal': trade.timestamp_entrada_sinal.strftime('%Y-%m-%d %H:%M'),
            'tipo': trade.tipo,
            'preco_entrada_sugerido': trade.preco_entrada,
            'preco_alvo': trade.preco_alvo,
            'preco_stop': trade.preco_stop,
            'status': 'Não Executado',
            'data_execucao_entrada': None,
            'data_saida': None,
            'preco_saida': None,
            'resultado': 'Expirado'
        }

        trade_ativo = False
        trade_armado = False # Lógica de "armar" a ordem LIMIT
        
        market_open_price = candles.iloc[0]['open']
        
        # --- LÓGICA DE ARMAMENTO INICIAL (Sua lógica) ---
        if trade.tipo == 'compra':
            if trade.preco_entrada < market_open_price:
                trade_armado = True # Ordem armada
            # else: Gap de abertura, precisa esperar o preço "voltar"
        elif trade.tipo == 'venda':
            if trade.preco_entrada > market_open_price:
                trade_armado = True # Ordem armada
            # else: Gap de abertura, precisa esperar o preço "voltar"
        
        # --- ITERAÇÃO CANDLE A CANDLE ---
        for timestamp, candle in candles.iterrows():
            
            # 1. LÓGICA PARA "ARMAR" O TRADE (se ainda não estiver)
            if not trade_armado:
                if trade.tipo == 'compra' and candle['high'] > trade.preco_entrada:
                    trade_armado = True
                elif trade.tipo == 'venda' and candle['low'] < trade.preco_entrada:
                    trade_armado = True

            # 2. LÓGICA DE EXECUÇÃO DE ENTRADA
            if not trade_ativo and trade_armado:
                entrada_executada = False
                
                if trade.tipo == 'compra' and candle['low'] <= trade.preco_entrada:
                    entrada_executada = True
                elif trade.tipo == 'venda' and candle['high'] >= trade.preco_entrada:
                    entrada_executada = True
                
                if entrada_executada:
                    trade_ativo = True
                    outcome['status'] = 'Executado'
                    outcome['data_execucao_entrada'] = timestamp.strftime('%Y-%m-%d %H:%M')
                    # Assumimos que a entrada foi no preço exato da ordem LIMIT
                    outcome['preco_entrada_executado'] = trade.preco_entrada 

            # 3. LÓGICA DE SAÍDA (GAIN/LOSS)
            if trade_ativo:
                atingiu_alvo = False
                atingiu_stop = False

                if trade.tipo == 'venda':
                    if candle['low'] <= trade.preco_alvo: atingiu_alvo = True
                    if candle['high'] >= trade.preco_stop: atingiu_stop = True
                elif trade.tipo == 'compra':
                    if candle['high'] >= trade.preco_alvo: atingiu_alvo = True
                    if candle['low'] <= trade.preco_stop: atingiu_stop = True

                # Ordem de checagem (Stop primeiro, depois Alvo)
                if atingiu_stop:
                    outcome.update({'resultado': 'Stop Loss', 'data_saida': timestamp.strftime('%Y-%m-%d %H:%M'), 'preco_saida': trade.preco_stop})
                    return outcome
                if atingiu_alvo:
                    outcome.update({'resultado': 'Gain', 'data_saida': timestamp.strftime('%Y-%m-%d %H:%M'), 'preco_saida': trade.preco_alvo})
                    return outcome
        
        # 4. LÓGICA DE SAÍDA POR TEMPO (Fim do dia)
        if trade_ativo and outcome['resultado'] == 'Expirado':
            # Se o trade ainda está ativo no final, fecha no 'close' do último candle
            preco_fechamento_final = candles.iloc[-1]['close']
            outcome.update({
                'resultado': 'Fechamento por Tempo',
                'preco_saida': preco_fechamento_final,
                'data_saida': candles.index[-1].strftime('%Y-%m-%d %H:%M')
            })
        
        return outcome

    def _generate_report(self, results_df: pd.DataFrame) -> (Dict[str, Any], pd.DataFrame):
        """
        Calcula as métricas de resumo do backtest.
        (Adaptado do seu 'generate_report')
        """
        if results_df.empty:
            return {"erro": "Nenhum resultado para gerar relatório."}, pd.DataFrame()

        results_df['preco_saida'] = results_df['preco_saida'].fillna(0)
        # Usamos o 'preco_entrada_executado' real, se existir, senão o sugerido
        results_df['preco_entrada_final'] = results_df.get('preco_entrada_executado', results_df['preco_entrada_sugerido'])
        
        results_df['resultado_pontos'] = 0.0
        
        # Calcular resultado em pontos para trades executados
        executados_mask = results_df['status'] == 'Executado'
        
        compra_mask = (executados_mask) & (results_df['tipo'] == 'compra')
        results_df.loc[compra_mask, 'resultado_pontos'] = results_df['preco_saida'] - results_df['preco_entrada_final']
        
        venda_mask = (executados_mask) & (results_df['tipo'] == 'venda')
        results_df.loc[venda_mask, 'resultado_pontos'] = results_df['preco_entrada_final'] - results_df['preco_saida']
        
        # --- Métricas de Resumo ---
        trades_executados = results_df[executados_mask]
        total_trades = len(trades_executados)
        
        if total_trades == 0:
            return {"mensagem": "Nenhum trade foi executado."}, results_df

        lucro_total_pontos = trades_executados['resultado_pontos'].sum()
        
        trades_vencedores = trades_executados[trades_executados['resultado_pontos'] > 0]
        trades_perdedores = trades_executados[trades_executados['resultado_pontos'] < 0]
        
        total_vencedores = len(trades_vencedores)
        total_perdedores = len(trades_perdedores)
        
        taxa_acerto = (total_vencedores / total_trades) * 100 if total_trades > 0 else 0
        
        media_lucro = trades_vencedores['resultado_pontos'].mean()
        media_prejuizo = trades_perdedores['resultado_pontos'].mean()
        
        payoff = abs(media_lucro / media_prejuizo) if media_prejuizo != 0 else float('inf')

        summary = {
            "total_dias_analisados": len(pd.unique(results_df['data_sinal'].str.split(' ').str[0])),
            "total_sinais_gerados": len(results_df),
            "total_trades_executados": int(total_trades),
            "lucro_total_em_pontos": round(lucro_total_pontos, 2),
            "taxa_acerto_percentual": round(taxa_acerto, 2),
            "total_trades_vencedores": int(total_vencedores),
            "total_trades_perdedores": int(total_perdedores),
            "media_lucro_pontos": round(media_lucro, 2),
            "media_prejuizo_pontos": round(media_prejuizo, 2),
            "payoff_ratio": round(payoff, 2)
        }
        
        # Limpar NaNs para o JSON
        results_df = results_df.replace([np.inf, -np.inf], None).fillna(value=0)
        
        return summary, results_df