from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # O Pydantic vai ler automaticamente as variáveis do .env
    DATABASE_URL: str
    
    # '.env' na pasta raiz (../)
    model_config = SettingsConfigDict(env_file=".env")

# Instância única que será usada em todo o app
settings = Settings()