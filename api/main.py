from fastapi import FastAPI
from .infrastructure.web.routes import router as web_router
from .core.config import settings

app = FastAPI(
    title="Micro-SaaS Quant API (Clean Arch)",
    description="Motor de backtesting para estratégias quantitativas.",
    version="0.2.0"
)

app.include_router(web_router)

@app.get("/", tags=["Health"])
def read_root():
    print(f"DB URL lida: {settings.DATABASE_URL[:25]}...")
    return {"status": "API online", "versao": "0.2.0"}