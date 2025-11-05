import pandas as pd
from sqlalchemy import create_engine
from dotenv import load_dotenv
import os
import time

def importar_csv_para_supabase():
    """
    Script para ler um arquivo CSV, transformar os dados
    e carregar na tabela 'market_data' do Supabase.
    """
    
    ### --- CONFIGURAR AQUI (LEIA AS INSTRUÇÕES) --- ###
    
    # 1. Ajuste o caminho para o seu arquivo CSV
    # IMPORTANTE: Você rodará este script DUAS VEZES.
    # 1ª VEZ: Coloque o caminho para o seu arquivo do MINI ÍNDICE
    # 2ª VEZ: Coloque o caminho para o seu arquivo do MINI DÓLAR
    
    # Ex: "dados/meu_indice.csv" ou "WINFUT_M1_2021_2023.csv"
    ARQUIVO_CSV_PATH = "dados/WDO_FUT_M1.csv" # <-- MUDE AQUI (1)
    
    # 2. Defina o símbolo (ativo) deste arquivo
    # 1ª VEZ: 'WIN'
    # 2ª VEZ: 'WDO'
    SIMBOLO_ATIVO = "WDO" # <-- MUDE AQUI (2)

    # 3. Mapeamento das colunas do SEU CSV para as colunas do BANCO DE DADOS
    # (Isto já está correto com base no seu exemplo)
    MAPA_COLUNAS = {
        "datetime": "timestamp",
        "Open": "open",
        "High": "high",
        "Low": "low",
        "Close": "close",
        "Volume": "volume"
    }
    
    # 4. Nome da coluna de data/hora no SEU CSV
    # (Isto já está correto com base no seu exemplo)
    COLUNA_TIMESTAMP_CSV = "datetime"
    
    ### --- FIM DA CONFIGURAÇÃO --- ###


    print(f"--- Iniciando importação para o símbolo: {SIMBOLO_ATIVO} ---")

    # Carregar variáveis de ambiente (arquivo .env)
    load_dotenv()
    db_url = os.getenv("DATABASE_URL")

    if not db_url:
        print("Erro: DATABASE_URL não encontrada no arquivo .env")
        return

    try:
        # 1. EXTRAIR (Extract): Ler o CSV com Pandas
        print(f"Lendo o arquivo: {ARQUIVO_CSV_PATH}...")
        df = pd.read_csv(ARQUIVO_CSV_PATH)

        if df.empty:
            print("Erro: O arquivo CSV está vazio.")
            return

        # 2. TRANSFORMAR (Transform): Limpar e ajustar os dados
        print("Transformando dados...")
        
        # ETAPA 2.1: Converter a coluna de data/hora PRIMEIRO
        # O formato YYYY-MM-DD HH:MM:SS é lido automaticamente pelo pandas.
        print(f"Convertendo coluna de timestamp: '{COLUNA_TIMESTAMP_CSV}'...")
        df[COLUNA_TIMESTAMP_CSV] = pd.to_datetime(df[COLUNA_TIMESTAMP_CSV]) 
        
        # ETAPA 2.2: Adicionar o símbolo
        df['symbol'] = SIMBOLO_ATIVO
        
        # ETAPA 2.3: Renomear colunas para bater com o banco
        df = df.rename(columns=MAPA_COLUNAS)
        
        # ETAPA 2.4: Garantir a ordem e as colunas corretas
        colunas_do_banco = ["symbol", "timestamp", "open", "high", "low", "close", "volume"]
        df_final = df[colunas_do_banco]
        
        print("Amostra dos dados a serem importados:")
        print(df_final.head(3))

        # 3. CARREGAR (Load): Enviar para o Supabase (PostgreSQL)
        print("\nConectando ao banco de dados...")
        engine = create_engine(db_url)
        
        t_inicio = time.time()
        print(f"Iniciando a carga de {len(df_final)} registros para a tabela 'market_data'...")
        
        # Usamos chunksize para carregar em lotes (bom para arquivos grandes)
        df_final.to_sql(
            name='market_data',
            con=engine,
            if_exists='append',
            index=False, 
            chunksize=10000 
        )
        
        t_fim = time.time()
        print("\n--- SUCESSO! ---")
        print(f"Símbolo {SIMBOLO_ATIVO} importado com sucesso.")
        print(f"{len(df_final)} registros adicionados em {t_fim - t_inicio:.2f} segundos.")
        print("--------------------------------------------------\n")

    except FileNotFoundError:
        print(f"Erro: Arquivo CSV não encontrado em '{ARQUIVO_CSV_PATH}'")
        print("Verifique se o nome e o caminho do arquivo estão corretos.")
    except KeyError as e:
        print(f"Erro: Coluna não encontrada. Verifique se o cabeçalho do CSV bate com 'MAPA_COLUNAS'. Detalhe: {e}")
    except Exception as e:
        print(f"Ocorreu um erro inesperado: {e}")
        print("Verifique suas credenciais no .env e se a internet está conectada.")

# --- Ponto de entrada do script ---
if __name__ == "__main__":
    importar_csv_para_supabase()